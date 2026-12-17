"""Real loopback TLS and Nginx verification. Run only on a fresh lab."""
import asyncio
import json
from contextlib import closing
from datetime import datetime, timedelta
import re
import secrets
import ssl
import sys
import uuid
from pathlib import Path

import httpx

from cloud.__main__ import export
from cloud.main import Ledger
from cloud.shadow import closed_end, evaluate, load_model
from edge.store import Store


def main(lab):
    origin = "https://127.0.0.1:8444"
    ca = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ca.load_verify_locations(cafile=str(lab / "certs/web-cert.pem"))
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
    assert totals == {"login_success": 1, "login_failure": 1, "http_request": 5}
    assert [row[2] for row in rows] == [303, 401]
    data = ledger.path.read_bytes() + (lab / "runtime/access.log").read_bytes()
    for marker in (credential, "lab-cloud", "private-marker", csrf, *client.cookies.values()):
        assert marker.encode() not in data
    # Both upstreams must refuse direct clients without the dedicated gateway identity.
    for service, port in (("edge", 8443), ("collector", 9445)):
        direct = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        direct.load_verify_locations(cafile=str(lab / f"certs/{service}-cert.pem"))
        try:
            httpx.get(f"https://127.0.0.1:{port}/login", verify=direct, trust_env=False)
        except httpx.TransportError:
            pass
        else:
            raise AssertionError("Unexpected direct upstream response")
    with httpx.Client(base_url=origin, verify=ca, trust_env=False) as c:
        assert c.get("/login", headers={"Host": "invalid.example"}).status_code == 400
        assert c.post("/login", content=b"x"*4097).status_code == 413
        # Nginx overwrites an untrusted client header and enforces a separate form budget.
        for _ in range(12):
            denied = c.post("/login", headers={"X-Real-IP": "192.0.2.42"})
        assert denied.status_code == 429
    for address in ("127.0.0.2", "127.0.0.3"):
        transport = httpx.HTTPTransport(verify=ca, local_address=address, trust_env=False)
        with httpx.Client(transport=transport, base_url=origin, trust_env=False,
                          headers={"Host": "localhost:8444", "Origin": "https://localhost:8444",
                                   "X-Real-IP": "192.0.2.42"}) as c:
            form = c.get("/login")
            csrf = re.search(r'name="csrf" value="([^"]+)"', form.text).group(1)
            assert c.post("/login", data={"username": "lab-cloud", "password": credential,
                                          "csrf": csrf}).status_code == 303
    asyncio.run(export(lab, tokens))
    with closing(ledger.connect()) as db:
        events = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events")]
    assert len({e["attributes"]["peer_id"] for e in events
                if e["event_type"] == "login_success"}) == 3
    assert {400, 413, 429} <= {e["attributes"]["status"] for e in events
                               if e["event_type"] == "http_request"}
    # Only synthetic audit decisions, no extra credential requests.
    target = str(uuid.uuid4())
    with store.connect() as db:
        for _ in range(5):
            store.emit(db, "login_failure", target, peer="synthetic-local")
    asyncio.run(export(lab, tokens))
    assert [r for r, _ in ledger.recent_alerts()].count("repeated") == 1
    print("PASS: five synthetic F05 decisions over HTTPS generated one repeated-target alert")
    print("PASS: verified peer isolation, Host, mTLS, proxy rejection telemetry")
    print("PASS: verified TLS, Nginx, two sources, correlation, re-export, minimization")

    # Simulate the end of each slot for a snapshot of decisions sent over actual TLS.
    expected = {}
    with closing(ledger.connect()) as db:
        for peer, stamp, received in db.execute("""
            SELECT s.peer, s.stamp, e.received_at FROM login_signals s
            JOIN events e ON e.event_id=s.id AND e.source_id='edge-auth-local'
        """):
            instant = datetime.fromisoformat(stamp)
            end = closed_end(instant) + timedelta(minutes=5)
            if instant <= datetime.fromisoformat(received) < end:
                expected.setdefault(end, set()).add(peer)
    model = load_model()
    assert expected
    for end, peers in expected.items():
        summary = evaluate(ledger.path, model, end)
        assert summary["status"] == "ok" and summary["clients"] == len(peers)
    print("PASS: shadow evaluation matched visible clients after HTTPS export")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
