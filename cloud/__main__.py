"""Commands for a private, disposable loopback laboratory."""
import argparse
import asyncio
import json
import os
import secrets
import sqlite3
from pathlib import Path

import uvicorn

from cloud.main import create_collector
from edge.export import flush, https_client
from edge.proxy import ProxyQueue
from edge.store import Store
from telemetry import SOURCES


def provision(lab):
    folder = lab / "secrets"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(folder / "sources.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as output:
        json.dump({name: secrets.token_hex(32) for name in SOURCES}, output)


async def export(lab, tokens):
    database = lab / "runtime/edge/edge.sqlite3"
    if not database.is_file():
        raise SystemExit("Missing Edge database")
    store = Store(database)
    proxy = ProxyQueue(lab / "runtime/proxy.sqlite3")
    log = lab / "runtime/access.log"
    bad_log = False
    if log.exists():
        try:
            proxy.import_log(log)
        except (ValueError, RecursionError, OSError, sqlite3.Error, OverflowError):
            bad_log = True
    async with https_client(lab / "certs/cloud-cert.pem") as client:
        counts = await flush(client, store, proxy, tokens)
    print("Confirmed events:", counts)
    if bad_log:
        raise SystemExit("Proxy log import failed. Inspect the local file and checkpoint.")
    if None in counts.values():
        raise SystemExit("Unconfirmed events retained. Check TLS, source and batch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    parser.add_argument("command", choices=["init", "serve", "export"])
    args = parser.parse_args()
    lab = args.lab
    if args.command == "init":
        provision(lab)
        return
    tokens = json.loads((lab / "secrets/sources.json").read_text(encoding="ascii"))
    if args.command == "export":
        asyncio.run(export(lab, tokens))
        return
    app = create_collector(lab / "runtime/cloud/events.sqlite3", tokens)
    uvicorn.run(app, host="127.0.0.1", port=9443, proxy_headers=False, access_log=False,
                ssl_certfile=str(lab / "certs/cloud-cert.pem"),
                ssl_keyfile=str(lab / "certs/cloud-key.pem"),
                limit_concurrency=20, timeout_keep_alive=5, workers=1)


if __name__ == "__main__":
    main()
