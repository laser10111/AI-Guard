"""Focused v0.2.1 regressions, synthetic identities and private temporary SQLite."""
import asyncio
import hashlib
import json
import os
import secrets
import sqlite3
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import pytest

from cloud.__main__ import export
from cloud.main import Ledger, create_collector
from edge.export import flush
from edge.main import create_app
from edge.proxy import ProxyQueue
from edge.recovery import Recovery
from edge.store import HASHER, QueueFull, Store
from scripts.check_foundation import PATTERNS
from telemetry import AUTH, PROXY, SOURCES, validate


def uid():
    return str(uuid.uuid4())


@pytest.fixture
def lab(tmp_path):
    keys = {k: secrets.token_hex(32) for k in SOURCES}
    return (Store(tmp_path/"auth.db"), ProxyQueue(tmp_path/"proxy.db"),
            create_collector(tmp_path/"cloud.db", keys), keys)


def run_flush(lab, transport=None, **options):
    store, proxy, app, keys = lab

    async def scenario():
        async with httpx.AsyncClient(
                transport=transport or httpx.ASGITransport(app=app), trust_env=False) as c:
            return await flush(c, store, proxy, keys, **options)
    return asyncio.run(scenario())


def test_success_does_not_spend_budget(lab):
    store, *_ = lab
    credential = secrets.token_hex(16)
    store.create_user("member", credential, "user")
    for _ in range(6):
        assert store.authenticate("member", credential, "source-a", uid())[0] == 303
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM attempts").fetchone()[0] == 0
    with patch.object(type(HASHER), "verify", return_value=False):
        for _ in range(5):
            assert store.authenticate("member", "bad", "source-a", uid())[0] == 401
    assert store.authenticate("member", credential, "source-a", uid())[0] == 429
    assert store.authenticate("member", credential, "source-b", uid())[0] == 303
    assert store.events()[-2]["subject_id"] == store.events()[-1]["subject_id"]


def test_signal_under_limits(lab):
    store, _, app, _ = lab
    # Controlled budget exercise with stubbed decisions. No network or real passwords.
    with patch.object(type(HASHER), "verify", return_value=False):
        for i in range(12):
            store.authenticate("unknown-one", "bad", "peer-a", uid())
            store.authenticate(f"unknown-{i}", "bad", "peer-b", uid())
    assert run_flush(lab)[AUTH] == 24
    ledger = app.state.ledger
    with closing(ledger.connect()) as db:
        rows = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events ORDER BY rowid")]
    for group, checked, blocked, targets in ((rows[::2], 5, 7, 1), (rows[1::2], 10, 2, 12)):
        assert sum(e["event_type"] == "login_failure" for e in group) == checked
        assert sum(e["event_type"] == "login_throttled" for e in group) == blocked
        assert len({e["subject_id"] for e in group}) == targets
        assert len({e["attributes"]["peer_id"] for e in group}) == 1
    assert "unknown-" not in str(rows) and "peer-a" not in str(rows)
    assert rows[0]["subject_id"] == Store(store.path).pseudonym("unknown", "unknown-one")
    assert rows[0]["attributes"]["peer_id"] != rows[1]["attributes"]["peer_id"]
    for change in ({"peer_id": "untrusted"}, {"extra": "value"}):
        with pytest.raises(ValueError):
            validate(rows[0] | {"attributes": rows[0]["attributes"] | change}, AUTH)


def test_recovery_atomic_and_private(lab):
    store, _, app, _ = lab
    recovery = Recovery(store)
    old, new = secrets.token_hex(16), secrets.token_hex(16)
    store.create_user("holder", old, "user")
    _, token = store.authenticate("holder", old, "peer", uid())
    code = recovery.issue(token)
    assert recovery.reset("holder", "bad", new) == 401
    with store.connect() as db:
        db.execute("""CREATE TRIGGER broken BEFORE INSERT ON outbox
                      BEGIN SELECT RAISE(ABORT,'test failure'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        recovery.reset("holder", code, new)
    assert store.session_user(token)
    with store.connect() as db:
        db.execute("DROP TRIGGER broken")
    assert recovery.reset("holder", code, new) == 200
    assert not store.session_user(token)
    assert run_flush(lab)[AUTH] == 4
    assert app.state.ledger.summary()[0] == {
        "login_success": 1, "password_reset_failure": 1,
        "backup_code_issued": 1, "password_reset_success": 1}
    for secret in (code, code.replace("-", ""), old, new, "holder", token):
        assert secret.encode() not in app.state.ledger.path.read_bytes()


def test_no_early_argon(lab, monkeypatch):
    store, *_ = lab
    with patch.object(type(HASHER), "hash", side_effect=AssertionError):
        Store(store.path, exporter=True)
        assert Recovery(store).issue(secrets.token_urlsafe(32)) is None
    monkeypatch.setattr("edge.store.QUEUE_LIMIT", 1)
    with patch.object(type(HASHER), "verify", side_effect=AssertionError), pytest.raises(QueueFull):
        store.authenticate("holder", "bad", "peer", uid())
    with store.connect() as db:
        assert not db.execute("SELECT 1 FROM attempts").fetchall()


def test_precheck_headers(tmp_path):
    app = create_app(tmp_path/"auth.db")
    origin = "https://127.0.0.1:8443"

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url=origin, headers={"Origin": origin}) as c:
            with patch("edge.main.read_form", side_effect=AssertionError):
                assert (await c.post("/login")).status_code == 403
            assert (await c.get("/login")).text == (await c.get("/login")).text
            h = ("Content-Type", "application/x-www-form-urlencoded")
            for headers in ([h, h], [h, ("Content-Encoding", "gzip")]):
                assert (await c.post("/login", headers=headers)).status_code == 400
            assert (await c.post("/logout")).status_code == 401
    asyncio.run(scenario())


def test_gateway_validates_metadata(tmp_path):
    app = create_app(tmp_path/"auth.db", behind_proxy=True)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://localhost:8444") as c:
            header = ("X-Real-IP", "127.0.0.2")
            for headers in ([], [header]*2, [("X-Real-IP", "bad")], [header, ("Host", "bad")]):
                assert (await c.get("/login", headers=headers)).status_code == 400
            assert (await c.get("/login", headers=[header])).status_code == 200
    asyncio.run(scenario())


def test_quarantine_mixed_and_restart(lab):
    store, proxy, app, _ = lab
    with store.connect() as db:
        for _ in range(4):
            store.emit(db, "login_failure", uid(), uid(), "peer")
        expired = (datetime.now(timezone.utc)-timedelta(hours=25)).isoformat()
        db.execute("UPDATE outbox SET occurred_at=? WHERE rowid=1", (expired,))
        db.execute("UPDATE outbox SET result_code='broken' WHERE rowid=3")
    with closing(proxy.connect()) as db, db:
        db.execute("INSERT INTO pending VALUES ('bad','{')")
    proxy.record(uid(), "POST", "/login", 401)
    assert run_flush(lab) == {AUTH: 2, PROXY: 1}
    assert Store(store.path).dead_count() == 2 and ProxyQueue(proxy.path).dead_count() == 1
    assert not store.events() and not proxy.events()
    assert Ledger(app.state.ledger.path).error_counts()["outside_window"] >= 1
    assert run_flush(lab) == {AUTH: 0, PROXY: 0}


def test_conflict_isolated_and_ack_compare(lab):
    _, proxy, app, _ = lab
    rid = uid()
    proxy.record(rid, "POST", "/login", 401)
    assert run_flush(lab)[PROXY] == 1
    proxy.record(rid, "POST", "/login", 303)
    proxy.record(uid(), "GET", "/", 200)
    event = proxy.events()[0]
    with pytest.raises(ValueError):
        proxy.acknowledge([event | {"request_id": uid()}])
    assert proxy.pending_count() == 2
    assert run_flush(lab)[PROXY] == 1
    assert proxy.dead_count() == 1 and not proxy.events()
    assert app.state.ledger.summary()[0] == {"http_request": 2}


@pytest.mark.parametrize("code", [408, 429, 503, "transport"])
def test_backoff_success(lab, code):
    proxy = lab[1]
    proxy.record(uid(), "GET", "/", 200)
    bodies = []

    async def respond(request):
        bodies.append(request.content)
        if len(bodies) == 1:
            if code == "transport":
                raise httpx.ConnectError("unavailable")
            return httpx.Response(code)
        return httpx.Response(204, headers={"X-Batch-SHA256": hashlib.sha256(request.content).hexdigest()})

    with patch("edge.export.asyncio.sleep") as sleep:
        assert run_flush(lab, httpx.MockTransport(respond))[PROXY] == 1
        sleep.assert_awaited_once_with(.2)
    assert len(bodies) == 2 and bodies[0] == bodies[1]


@pytest.mark.parametrize("code,tries", [(401, 1), (400, 1), (503, 3)])
def test_stop_preserves_unconfirmed(lab, code, tries):
    proxy = lab[1]
    proxy.record(uid(), "GET", "/", 200)
    calls, details = [], {}

    def respond(request):
        calls.append(1)
        return httpx.Response(code)

    with patch("edge.export.asyncio.sleep"):
        assert run_flush(lab, httpx.MockTransport(respond), diagnostics=details)[PROXY] is None
    assert len(calls) == tries and details[PROXY]["error"] == f"http_{code}"
    assert proxy.pending_count() == 1 and not proxy.dead_count()
    with closing(ProxyQueue(proxy.path).connect()) as db:
        assert db.execute("SELECT count FROM diagnostics WHERE name=?", (f"http_{code}",)).fetchone() == (1,)


def log_line():
    return (json.dumps({"time": datetime.now(timezone.utc).isoformat(),
                        "request_id": uuid.uuid4().hex, "method": "POST",
                        "route": "/login", "status": 429})+"\n").encode()


def test_rotation_corruption_and_drain(lab, tmp_path):
    proxy = lab[1]
    log = tmp_path / "access.log"
    log.write_bytes(b"hidden-marker\n"+b"x"*4096+b"\n"+b"".join(log_line() for _ in range(250)))
    assert proxy.import_log(log)
    log.rename(tmp_path/"access.log.1")
    log.write_bytes(log_line())
    while proxy.import_log(log):
        pass
    assert proxy.dead_count() == 2 and proxy.pending_count() == 251
    assert b"hidden-marker" not in proxy.path.read_bytes()
    assert run_flush(lab, batches=1)[PROXY] == 100
    assert run_flush(lab)[PROXY] == 151
    log.write_bytes(log_line())
    proxy.import_log(log)
    assert proxy.pending_count() == 1 and proxy.dead_count() == 3


def test_concurrent_distinct_writes_and_chronology(lab):
    ledger = lab[2].state.ledger
    now = datetime.now(timezone.utc)

    def save(i):
        stamp = now-timedelta(seconds=i)
        events = [({"event_id": uid(), "source_id": AUTH, "event_type": "login_failure",
                    "occurred_at": stamp.isoformat(), "schema_version": 1,
                    "attributes": {"result_code": "invalid_credentials"},
                    "request_id": uid(), "subject_id": None}, stamp) for _ in range(50)]
        ledger.save(events, now)
        ledger.summary()

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(save, range(20)))
    totals, rows = ledger.summary()
    assert totals == {"login_failure": 1000}
    assert rows[0][0] == now.isoformat()


def test_write_failure_after_delivery(lab):
    _, proxy, app, _ = lab
    proxy.record(uid(), "POST", "/login", 429)
    with patch.object(proxy, "acknowledge", side_effect=sqlite3.OperationalError):
        assert run_flush(lab)[PROXY] is None
    assert proxy.pending_count() == 1
    assert run_flush(lab)[PROXY] == 1
    assert app.state.ledger.summary()[0] == {"http_request": 1}


def test_proxy_capacity_and_concurrent_ack(lab, tmp_path):
    proxy = lab[1]
    with closing(proxy.connect()) as db, db:
        db.executemany("INSERT INTO pending VALUES (?,?)", ((str(i), "{}") for i in range(10000)))
    with pytest.raises(ValueError):
        proxy.record(uid(), "GET", "/", 200)
    log = tmp_path/"access.log"
    log.write_bytes(log_line())
    assert proxy.import_log(log)
    with closing(proxy.connect()) as db, db:
        assert db.execute("SELECT offset FROM cursor").fetchone()[0] == 0
        db.execute("DELETE FROM pending")
    proxy.import_log(log)
    original = proxy.events()
    with ThreadPoolExecutor(max_workers=6) as pool:
        ack = pool.submit(proxy.acknowledge, original)
        list(pool.map(lambda _: proxy.record(uid(), "GET", "/", 200), range(30)))
        ack.result()
    assert proxy.pending_count() == 30 and proxy.dropped == 0


def test_cli_export_and_watch(tmp_path, lab):
    _, _, app, keys = lab
    with pytest.raises(SystemExit, match="Missing Edge"):
        asyncio.run(export(tmp_path, keys))
    (tmp_path/"runtime").mkdir(mode=0o700)
    auth = Store(tmp_path/"runtime/edge/edge.sqlite3")
    with auth.connect() as db:
        auth.emit(db, "login_failure", uid(), uid(), "lab")
    log = tmp_path/"runtime/access.log"
    log.write_bytes(b"".join(log_line() for _ in range(250)))

    def local_client(_cert):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), trust_env=False)

    with patch("cloud.__main__.https_client", local_client):
        asyncio.run(export(tmp_path, keys))
        assert app.state.ledger.summary()[0] == {"login_failure": 1, "http_request": 250}
        with patch("cloud.__main__.asyncio.sleep", side_effect=InterruptedError) as pause:
            with pytest.raises(InterruptedError):
                asyncio.run(export(tmp_path, keys, periodic=True))
            pause.assert_awaited_once_with(5)
        with auth.connect() as db:
            auth.emit(db, "login_failure", uid(), uid(), "lab")
        with patch.object(ProxyQueue, "import_log", side_effect=OSError), pytest.raises(SystemExit):
            asyncio.run(export(tmp_path, keys))
        assert not auth.events()
        with auth.connect() as db:
            auth.emit(db, "login_failure", uid(), uid(), "lab")
        with pytest.raises(SystemExit):
            asyncio.run(export(tmp_path, keys | {AUTH: secrets.token_hex(32)}))
        assert len(auth.events()) == 1


def test_cloud_header_and_timeout(lab, monkeypatch):
    _, _, app, keys = lab
    timeout = asyncio.timeout

    async def slow():
        await asyncio.sleep(.2)
        yield b"[]"

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://localhost") as c:
            headers = {"Content-Type": "application/json", "Authorization": "Bearer "+keys[AUTH]}
            assert (await c.post("/v1/events", headers=headers | {"Host": "invalid"})).status_code == 400
            assert (await c.post("/v1/events", headers=[(b"authorization", bytes([255]))])).status_code == 401
            result = await c.post("/v1/events", headers=headers | {"Content-Encoding": "gzip"})
            assert result.status_code == 415
            assert result.headers["X-Content-Type-Options"] == "nosniff"
            monkeypatch.setattr("cloud.main.asyncio.timeout", lambda _: timeout(.01))
            assert (await c.post("/v1/events", headers=headers, content=slow())).status_code == 408
    asyncio.run(scenario())


def test_legacy_migration_and_rename(tmp_path):
    path = tmp_path/"legacy.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE outbox(event_id,occurred_at,event_type,subject_id,request_id,result_code)")
        db.execute("INSERT INTO outbox VALUES (?,?,?,?,?,?)",
                   (uid(), datetime.now(timezone.utc).isoformat(), "login_failure", None, uid(),
                    "invalid_credentials"))
    path.chmod(0o600)
    store = Store(path)
    assert store.events()[0]["schema_version"] == 1
    pw = secrets.token_hex(16)
    store.create_user("test-old", pw, "user")
    _, token = store.authenticate("test-old", pw, "peer", uid())
    with store.connect() as db:
        db.execute("UPDATE users SET username='test-new'")
    assert store.session_user(token) is None


def test_scanner():
    sample = secrets.token_hex(32).encode()
    for prefix in (b"Bearer ", b'"edge-auth-local": "', b'"edge-proxy-local":"'):
        assert PATTERNS["service-token"].search(prefix+sample)
    assert not PATTERNS["service-token"].search(b"sha256: "+sample)


def test_private_modes(lab):
    if os.name == "posix":
        for path in (lab[0].path, lab[1].path, lab[2].state.ledger.path):
            assert path.stat().st_mode & 0o777 == 0o600
        folder = lab[0].path.parent / "wide"
        folder.mkdir()
        folder.chmod(0o755)
        with pytest.raises(PermissionError):
            Store(folder / "bad.db")
    else:
        from cloud.__main__ import check_lab
        private = lab[0].path.parent / "windows-acl"
        check_lab(private)
        Store(private / "edge.db")
        ProxyQueue(private / "proxy.db")
        Ledger(private / "cloud.db")
        check_lab(private)


def test_invalid_sqlite_text_isolated(lab):
    store, proxy, *_ = lab
    with store.connect() as db:
        for _ in range(2):
            store.emit(db, "login_failure", uid(), uid(), "peer")
        db.execute("UPDATE outbox SET event_type=CAST(x'ff' AS TEXT) WHERE rowid=1")
    with closing(proxy.connect()) as db, db:
        db.execute("INSERT INTO pending VALUES ('bad',CAST(x'ff' AS TEXT))")
    proxy.record(uid(), "POST", "/login", 401)
    assert run_flush(lab) == {AUTH: 1, PROXY: 1}
    for queue in (store, proxy):
        assert queue.dead_count() == 1 and queue.pending_count() == 0


def test_late_success_preserves_new_reservation(lab):
    store = lab[0]
    store.create_user("member", secrets.token_hex(16), "user")

    def late_result(*args):
        # Simulate the original reservation aging out during verification.
        with patch("edge.store.time.time_ns", return_value=302_000_000_000):
            assert store.reserve_attempt("another", "peer")
        return True

    with patch("edge.store.time.time_ns", return_value=1_000_000_000), patch.object(
            type(HASHER), "verify", side_effect=late_result):
        assert store.authenticate("member", "synthetic", "peer", uid())[0] == 303
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM attempts").fetchone()[0] == 1


def test_concurrent_batch_acknowledgements(lab):
    _, _, app, keys = lab
    ledger = app.state.ledger

    async def write(client):
        events = [
            {"event_id": uid(), "request_id": uid(), "schema_version": 2,
             "source_id": AUTH, "source_type": "edge_auth", "event_type": "login_failure",
             "subject_id": uid(), "occurred_at": datetime.now(timezone.utc).isoformat(),
             "attributes": {"result_code": "invalid_credentials", "peer_id": uid()}}
            for _ in range(50)
        ]
        response = await client.post("/v1/events", json=events,
                                     headers={"Authorization": "Bearer " + keys[AUTH]})
        assert response.status_code == 204
        assert response.headers["x-batch-sha256"] == hashlib.sha256(response.request.content).hexdigest()

    async def read():
        for _ in range(20):
            totals, _ = await asyncio.to_thread(ledger.summary)
            assert totals.get("login_failure", 0) % 50 == 0

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://127.0.0.1:9443", trust_env=False) as client:
            await asyncio.gather(read(), *(write(client) for _ in range(20)))

    asyncio.run(scenario())
    assert ledger.summary()[0] == {"login_failure": 1000}
