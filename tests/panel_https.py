"""Disposable CI lab. Real Cloud data, fresh synthetic administrator and strict TLS."""
import re
import secrets
import ssl
import sys
import time
from pathlib import Path

import httpx

from cloud.panel import HOST, PORT, PanelStore


def main(lab):
    origin = f"https://{HOST}:{PORT}"
    ctx = ssl.create_default_context(cafile=lab/"certs/panel-cert.pem")
    store = PanelStore(lab/"runtime/panel/identity.sqlite3")
    password = secrets.token_urlsafe(24)
    store.create_user("test-panel", password, "admin")
    with httpx.Client(base_url=origin, headers={"Origin": origin}, verify=ctx, trust_env=False) as c:
        proof = re.search('name="csrf" value="([^"]+)"', c.get("/login").text).group(1)
        result = c.post("/login", data=dict(username="test-panel", password=password, csrf=proof))
        assert result.status_code == 303
        for _ in range(40):
            page = c.get("/")
            assert page.status_code == 200
            if "Nietypowe okna" in page.text:
                break
            time.sleep(.5)
        assert "Nietypowe okna" in page.text and "Seria błędów" in page.text
        logout, export = re.findall('name="csrf" value="([^"]+)"', page.text)
        report = c.post("/report", data={"csrf": export})
        assert report.status_code == 200 and report.json()["by_rule"]["repeated"] >= 1
        assert c.post("/logout", data={"csrf": logout}).status_code == 303
        assert c.get("/").status_code == 303
        print("PASS: verified dedicated Cloud panel TLS, admin, ML, report and logout")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
