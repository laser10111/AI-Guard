"""Run against the loopback server in an empty, disposable CI workspace."""
import re
import secrets
import ssl
import sys
from pathlib import Path

import httpx

from edge.store import Store

ORIGIN = "https://127.0.0.1:8443"


def csrf(page):
    page.raise_for_status()
    return re.search(r'name="csrf" value="([^"]+)"', page.text).group(1)


def main():
    lab = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    context = ssl.create_default_context(cafile=lab / "certs/edge-cert.pem")
    store = Store(lab / "runtime/edge/edge.sqlite3")
    for role, expected in (("user", 403), ("admin", 200)):
        username = "lab-" + role
        credential = secrets.token_urlsafe(24)
        store.create_user(username, credential, role)
        with httpx.Client(base_url=ORIGIN, verify=context, trust_env=False,
                          headers={"Origin": ORIGIN}) as client:
            assert client.get("/admin").status_code == 401
            form = {"username": username, "password": credential,
                    "csrf": csrf(client.get("/login"))}
            assert client.post("/login", data=form).status_code == 303
            assert client.get("/admin").status_code == expected
            logout = {"csrf": csrf(client.get("/"))}
            assert client.post("/logout", data=logout).status_code == 303
            assert client.get("/admin").status_code == 401
            print(f"TLS {role}: login 303, admin {expected}, logout 303, anonymous 401")
    assert len(store.events()) == 2


if __name__ == "__main__":
    main()
