"""Local-only command line for provisioning synthetic accounts and serving TLS."""
import argparse
import getpass
import sqlite3
import ssl
from pathlib import Path

import uvicorn

from edge.main import create_app
from edge.store import Store

def main():
    parser = argparse.ArgumentParser(description="AI Guard Edge laboratory")
    parser.add_argument("--lab", type=Path, default=Path("."),
                        help="Private root for runtime and certs directories")
    sub = parser.add_subparsers(dest="command", required=True)
    user = sub.add_parser("create-user")
    user.add_argument("username")
    user.add_argument("--role", choices=("user", "admin"), required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--cert", type=Path)
    serve.add_argument("--proxy-ca", type=Path, help="Require a dedicated Nginx client certificate")
    serve.add_argument("--key", type=Path)
    args = parser.parse_args()
    database = args.lab / "runtime/edge/edge.sqlite3"
    if args.command == "create-user":
        password = getpass.getpass("Test password: ")
        if password != getpass.getpass("Repeat password: "):
            parser.error("Passwords do not match")
        try:
            Store(database).create_user(args.username, password, args.role)
        except (ValueError, sqlite3.IntegrityError):
            parser.error("Invalid synthetic account or account already exists")
        print("Synthetic account created.")
        return
    cert = args.cert or args.lab / "certs/edge-cert.pem"
    key = args.key or args.lab / "certs/edge-key.pem"
    if not cert.is_file() or not key.is_file():
        parser.error("Local TLS certificate and key are required; see README")
    trust = {}
    if args.proxy_ca:
        trust = {"ssl_ca_certs": str(args.proxy_ca), "ssl_cert_reqs": ssl.CERT_REQUIRED}
    uvicorn.run(create_app(database, behind_proxy=bool(trust)), **trust, host="127.0.0.1", port=8443,
                ssl_certfile=str(cert), ssl_keyfile=str(key),
                proxy_headers=False, access_log=False, workers=1,
                limit_concurrency=20, timeout_keep_alive=5)


if __name__ == "__main__":
    main()
