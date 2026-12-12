"""Local-only command line for provisioning synthetic accounts and serving TLS."""
import argparse
import getpass
import sqlite3
from pathlib import Path

import uvicorn

from edge.main import create_app
from edge.store import Store

DB = Path("runtime/edge/edge.sqlite3")


def main():
    parser = argparse.ArgumentParser(description="AI Guard Edge laboratory")
    sub = parser.add_subparsers(dest="command", required=True)
    user = sub.add_parser("create-user")
    user.add_argument("username")
    user.add_argument("--role", choices=("user", "admin"), required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--cert", type=Path, default=Path("certs/edge-cert.pem"))
    serve.add_argument("--key", type=Path, default=Path("certs/edge-key.pem"))
    args = parser.parse_args()
    if args.command == "create-user":
        password = getpass.getpass("Test password: ")
        if password != getpass.getpass("Repeat password: "):
            parser.error("Passwords do not match")
        try:
            Store(DB).create_user(args.username, password, args.role)
        except (ValueError, sqlite3.IntegrityError):
            parser.error("Invalid synthetic account or account already exists")
        print("Synthetic account created.")
        return
    if not args.cert.is_file() or not args.key.is_file():
        parser.error("Local TLS certificate and key are required; see README")
    uvicorn.run(create_app(DB), host="127.0.0.1", port=8443,
                ssl_certfile=str(args.cert), ssl_keyfile=str(args.key),
                proxy_headers=False, access_log=False, workers=1,
                limit_concurrency=20, timeout_keep_alive=5)


if __name__ == "__main__":
    main()
