"""Real loopback TLS and Nginx verification. Run only on a fresh lab."""
import asyncio
import json
import re
import secrets
import ssl
import sys
from pathlib import Path

import httpx

from cloud.__main__ import export
from cloud.main import Ledger
from edge.store import Store


def main(lab):
    origin = "https://127.0.0.1:8444"
    ca = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ca.load_verify_locations(cafile=str(lab / "certs/edge-cert.pem"))
    store = Store(lab / "runtime/edge/edge.sqlite3")
    credential = secrets.token_urlsafe(24)
    store.create_user("lab-cloud", credential, "user")
    with httpx.Client(base_url=origin, verify=ca, trust_env=False,
                      headers={"Origin": origin}) as client:
        for password, status in [(credential + "x", 401), (credential, 303)]:
            page = client.get("/login?ignored=private-marker")
            page.raise_for_status()
            csrf = re.search(r'name="csrf" value="([^"]+)"', page.text).group(1)
            assert client.post("/login", data={"username": "lab-cloud", "password": password,
                                               "csrf": csrf}).status_code == status
    tokens = json.loads((lab / "secrets/sources.json").read_text())
    for _ in range(2):
        asyncio.run(export(lab, tokens))
    assert not store.events()
    ledger = Ledger(lab / "runtime/cloud/events.sqlite3")
    totals, rows = ledger.summary()
    assert totals == {"login_success": 1, "login_failure": 1, "http_request": 4}
    assert [row[2] for row in rows] == [303, 401]
    data = ledger.path.read_bytes() + (lab / "runtime/access.log").read_bytes()
    for marker in (credential, "lab-cloud", "private-marker", csrf, *client.cookies.values()):
        assert marker.encode() not in data
    print("PASS: verified TLS, Nginx, two sources, correlation, re-export, minimization")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
