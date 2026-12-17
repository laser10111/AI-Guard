"""Commands for a private, disposable loopback laboratory."""
import argparse
import asyncio
import json
import os
import secrets
import sqlite3
import ssl
import subprocess
from pathlib import Path

import uvicorn

import storage
from cloud.main import create_collector
from edge.export import flush, https_client
from edge.proxy import ProxyQueue
from edge.store import Store
from telemetry import SOURCES


def check_lab(lab):
    storage.private_dir(lab)
    if os.name == "nt":
        # Read-only ACL check for the private CLI lab, no host policy changes.
        script = Path(__file__).resolve().parents[1] / "scripts/check-lab.ps1"
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-File", str(script),
                        str(lab.resolve())], check=True, timeout=15)  # nosec B603


def provision(lab):
    check_lab(lab)
    folder = lab / "secrets"
    storage.private_dir(folder)
    fd = os.open(folder / "sources.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as output:
        json.dump({name: secrets.token_hex(32) for name in SOURCES}, output)


async def export(lab, tokens, *, periodic=False):
    database = lab / "runtime/edge/edge.sqlite3"
    if not database.is_file():
        raise SystemExit("Missing Edge database")
    store = Store(database, exporter=True)
    proxy = ProxyQueue(lab / "runtime/proxy.sqlite3")
    log = lab / "runtime/access.log"
    async with https_client(lab / "certs/cloud-cert.pem") as client:
        while True:
            pending_log = False
            if log.exists():
                try:
                    for _ in range(10):
                        pending_log = proxy.import_log(log)
                        if not pending_log:
                            break
                except (ValueError, RecursionError, OSError, sqlite3.Error, OverflowError):
                    pending_log = True
                    print("Proxy log import failed. Check file and cursor.", flush=True)
            details = {}
            await flush(client, store, proxy, tokens, diagnostics=details)
            print("Export", details, "log pending:", pending_log, flush=True)
            if not periodic:
                if pending_log or any(r.get("error") or r.get("pending") for r in details.values()):
                    raise SystemExit("Unconfirmed records retained. Check diagnostics.")
                return
            await asyncio.sleep(30 if any("error" in r for r in details.values()) else 5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    parser.add_argument("command", choices=["init", "serve", "export", "watch"])
    parser.add_argument("--shadow", action="store_true", help="Observe closed login windows locally")
    args = parser.parse_args()
    if args.shadow and args.command != "serve":
        parser.error("--shadow requires serve")
    lab = args.lab
    if args.command == "init":
        provision(lab)
        return
    check_lab(lab)
    storage.private_dir(lab / "secrets")
    storage.private_dir(lab / "runtime")
    key_file = lab / "secrets/sources.json"
    storage.private_file(key_file, existing=True)
    tokens = json.loads(key_file.read_text(encoding="ascii"))
    if args.command in ("export", "watch"):
        asyncio.run(export(lab, tokens, periodic=args.command == "watch"))
        return
    app = create_collector(lab / "runtime/cloud/events.sqlite3", tokens, shadow=args.shadow)
    uvicorn.run(app, host="127.0.0.1", port=9445, proxy_headers=False, access_log=False,
                ssl_cert_reqs=ssl.CERT_REQUIRED, ssl_ca_certs=str(lab / "certs/gateway-cert.pem"),
                ssl_certfile=str(lab / "certs/collector-cert.pem"),
                ssl_keyfile=str(lab / "certs/collector-key.pem"),
                limit_concurrency=20, timeout_keep_alive=5, workers=1)


if __name__ == "__main__":
    main()
