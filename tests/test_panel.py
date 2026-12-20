"""T-UI, synthetic F05 records, isolated identities and actual permission checks."""
import asyncio
import json
import re
import secrets
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from cloud import overview, panel
from cloud.main import Ledger
from cloud.panel import HOST, PORT, SESSION, create_panel
from edge.store import Store
from scripts.panel_fixture import END, decisions, populate

ORIGIN = f"https://{HOST}:{PORT}"
EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/stage-06"


def tokens(page):
    return re.findall(r'name="csrf" value="([^"]+)"', page.text)


def client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=ORIGIN,
                             headers={"Origin": ORIGIN}, trust_env=False)


async def signin(c, password, username="operator"):
    proof, = tokens(await c.get("/login"))
    result = await c.post("/login", data=dict(username=username, password=password, csrf=proof))
    assert result.status_code == 303
    assert "secure" in result.headers["set-cookie"].lower()


@pytest.fixture
def lab(tmp_path):
    ledger = populate(tmp_path / "events.db")
    app = create_panel(tmp_path / "identity.db", ledger.path)
    password = secrets.token_urlsafe(24)
    app.state.store.create_user("operator", password, "admin")
    with patch("cloud.panel.datetime") as clock:
        clock.now.return_value = END
        yield app, password, ledger


def test_reproducible_input_and_totals(lab):
    app, _, ledger = lab
    expected = json.loads((EVIDENCE / "expected.json").read_text())
    assert decisions() == json.loads((EVIDENCE / "events.json").read_text())
    data = app.state.ledger.snapshot(END, 24, "all", 1, 1)
    assert data["report"] == expected and sum(x[1] for x in data["chart"]) == 151
    assert len(data["alerts"]["rows"]) == 3 and data["events"]["pages"] == 19
    assert ledger.summary()[0]["http_request"] == 1
    assert app.state.ledger.snapshot(END, 1, "login_failure", 1, 1)["events"]["total"] == 5


def test_session_separation_and_denials(lab, tmp_path):
    app, password, _ = lab
    store = app.state.store
    store.create_user("student", password, "user")
    edge = Store(tmp_path / "edge.db")
    edge.create_user("operator", password, "admin")
    _, other = edge.authenticate("operator", password, "127.0.0.1", decisions()[0]["request_id"])

    async def run():
        async with client(app) as c:
            assert (await c.get("/")).status_code == 303
            assert (await c.post("/report")).status_code == 401
            assert (await c.get("/", headers={"Cookie": f"{SESSION}={other}"})).status_code == 303
            assert (await c.get("/", headers={"Host": "localhost:9446"})).status_code == 400
            assert (await c.get(ORIGIN.replace("https:", "http:")+"/")).status_code == 400
            await signin(c, password, "student")
            with patch.object(app.state.ledger, "snapshot", side_effect=AssertionError):
                for response in (await c.get("/"), await c.post("/report")):
                    assert response.status_code == 403
                    assert "Isolation Forest" not in response.text
    asyncio.run(run())
    with store.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM panel_audit WHERE status=403").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 0


def test_paging_export_and_logout(lab):
    app, password, _ = lab

    async def run():
        async with client(app) as c:
            await signin(c, password)
            result = await c.get("/?kind=login_failure&page=2")
            assert result.status_code == 200 and result.text.count('class="dot login_failure"') == 8
            assert "66,58%" in result.text and "2 / 3" in result.text
            assert "no-store" in result.headers["cache-control"]
            assert "default-src 'none'" in result.headers["content-security-policy"]
            assert "unsafe-inline" not in result.headers["content-security-policy"]
            assert (await c.get("/panel.css")).status_code == 200
            logout, export = tokens(result)
            assert logout != export
            for origin, proof in (("https://example.invalid", export), (ORIGIN, logout)):
                r = await c.post("/report", data={"csrf": proof}, headers={"Origin": origin})
                assert r.status_code == 403
            assert (await c.get("/report")).status_code == 405
            report = await c.post("/report", data={"csrf": export})
            assert report.json() == json.loads((EVIDENCE / "expected.json").read_text())
            assert "attachment" in report.headers["content-disposition"]
            assert "peer" not in report.text and "subject" not in report.text
            assert (await c.post("/logout", data={"csrf": logout})).status_code == 303
            assert (await c.get("/")).status_code == 303
            assert (await c.post("/report", data={"csrf": export})).status_code == 401
    asyncio.run(run())
    with app.state.store.connect() as db:
        records = [tuple(row) for row in db.execute("SELECT action,status FROM panel_audit")]
        assert ("export", 200) in records and ("logout", 303) in records
        assert not db.execute("SELECT 1 FROM sessions").fetchone()


def test_expiry_and_concurrent_revocation(lab):
    app, password, _ = lab

    async def run():
        async with client(app) as c:
            await signin(c, password)
            with app.state.store.connect() as db:
                db.execute("UPDATE sessions SET expires_at=0")
            assert (await c.get("/")).status_code == 303
            await signin(c, password)
            before = app.state.ledger.snapshot

            def change_role(*args):
                data = before(*args)
                with app.state.store.connect() as db:
                    db.execute("UPDATE users SET role='user'")
                return data

            with patch.object(app.state.ledger, "snapshot", change_role):
                response = await c.get("/")
                assert response.status_code == 401 and not response.content
    asyncio.run(run())


def test_illegal_filters_and_limits(lab, monkeypatch):
    app, password, _ = lab

    async def run():
        async with client(app) as c:
            await signin(c, password)
            for query in ("hours=0", "kind=unknown", "page=0", "alerts=-1", "hours=1&hours=1",
                          "user=operator", "id=1", "page=1.5", "kind="+"a"*257):
                assert (await c.get("/?"+query)).status_code == 400
            assert (await c.get("/events/1")).status_code == 404
            monkeypatch.setattr(overview, "LIMIT", 100)
            assert (await c.get("/")).status_code == 422
            for _ in range(120):
                last = await c.get("/panel.css")
            assert last.status_code == 429
    asyncio.run(run())


def test_persisted_text_audit_failure_and_empty(lab, tmp_path):
    app, password, ledger = lab
    empty = Ledger(tmp_path / "empty.db")
    assert overview.Reader(empty.path).snapshot(END, 168, "all", 1, 1)["count"] == 0
    with closing(ledger.connect()) as db, db:
        db.execute("UPDATE events SET payload=?", ("<b>audit-marker</b>",))

    async def run():
        async with client(app) as c:
            await signin(c, password)
            result = await c.get("/")
            assert result.status_code == 200 and "audit-marker" not in result.text
            with closing(ledger.connect()) as db, db:
                db.execute("UPDATE alerts SET rule=?", ("<b>audit-marker</b>",))
            result = await c.get("/")
            assert result.status_code == 503 and "audit-marker" not in result.text
            app.state.ledger = overview.Reader(empty.path)
            assert (await c.get("/?hours=1")).status_code == 200
            with app.state.store.connect() as db:
                db.execute("DROP TABLE panel_audit")
            result = await c.get("/?hours=1")
            assert result.status_code == 503 and "Isolation Forest" not in result.text
    asyncio.run(run())


def test_frozen_evidence_and_database_separation(tmp_path, monkeypatch):
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{}")
    monkeypatch.setattr(overview, "EVIDENCE", invalid)
    with pytest.raises(ValueError):
        overview.benchmark()
    with pytest.raises(ValueError):
        panel.create_panel(invalid, invalid)
    with pytest.raises(ValueError):
        overview.instant((END-timedelta(hours=1)).replace(tzinfo=None).isoformat())


def test_invalid_page_and_malformed_export_audit(lab):
    app, password, _ = lab

    async def run():
        async with client(app) as c:
            await signin(c, password)
            result = await c.post("/report", data={"extra": "ignored"})
            assert result.status_code == 400
            with app.state.store.connect() as db:
                assert db.execute("SELECT COUNT(*) FROM panel_audit WHERE action='export' "
                                  "AND status=400").fetchone()[0] == 1
            assert (await c.get("/?page=23")).status_code == 400
    asyncio.run(run())
