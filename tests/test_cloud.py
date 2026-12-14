"""Stage 3: isolated contract, delivery, correlation and transaction checks."""
import asyncio
import json
import re
import secrets
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from cloud.__main__ import provision
from cloud.main import create_collector
from edge.export import ENDPOINT, flush, https_client
from edge.main import create_app
from edge.proxy import DemoGateway, ProxyQueue
from telemetry import AUTH, PROXY, SOURCES, canonical


def event(seconds=0):
    return {"event_id": str(uuid.uuid4()), "request_id": str(uuid.uuid4()), "schema_version": 1,
            "subject_id": None, "source_id": AUTH, "source_type": "edge_auth",
            "event_type": "login_failure", "attributes": {"result_code": "invalid_credentials"},
            "occurred_at": (datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat()}


@pytest.fixture
def lab(tmp_path):
    keys = {source: secrets.token_hex(32) for source in SOURCES}
    collector = create_collector(tmp_path / "cloud.sqlite3", keys)
    return collector, keys, collector.state.ledger


def client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), trust_env=False)


async def post(c, key, data, url=ENDPOINT):
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    return (await c.post(url, headers=headers,
                         content=data if isinstance(data, bytes) else canonical(data))).status_code


def test_source_and_transport(lab):
    app, keys, ledger = lab

    async def scenario():
        async with client(app) as c:
            assert (await c.post(ENDPOINT)).status_code == 401
            assert await post(c, secrets.token_hex(32), [event()]) == 401
            assert await post(c, keys[PROXY], [event()]) == 400
            assert await post(c, keys[AUTH], [event()], ENDPOINT.replace("https:", "http:")) == 400
            assert (await c.post(ENDPOINT, headers=[("Authorization", "Bearer "+keys[AUTH])]*2)
                    ).status_code == 401
            assert (await c.get(ENDPOINT)).status_code == 405
            assert (await c.post(ENDPOINT, headers={"Authorization": "Bearer "+keys[AUTH]})
                    ).status_code == 415
        assert ledger.summary() == ({}, [])
    asyncio.run(scenario())


@pytest.mark.parametrize("change", [
    {"password": "forbidden"}, {"attributes": {"result_code": "invalid_credentials", "ip": "x"}},
    {"schema_version": True}, {"schema_version": 1.0}, {"request_id": "id\r\n"},
    {"event_type": "login_success", "attributes": {"result_code": "success"}},
    {"source_type": "edge_proxy"}, {"occurred_at": "2026-01-01T10:00:00"},
    {"event_type": []}, {"subject_id": 3}, {"event_id": None},
])
def test_bad_row_rolls_back_whole_batch(lab, change):
    app, keys, ledger = lab

    async def scenario():
        async with client(app) as c:
            assert await post(c, keys[AUTH], [event(), event() | change]) == 400
        assert ledger.summary() == ({}, [])
    asyncio.run(scenario())


def test_size_encoding_and_age(lab):
    app, keys, ledger = lab

    async def scenario():
        async with client(app) as c:
            key = keys[AUTH]
            for bad in (b"[]", b"{}", b"[", b"[1]", b"\xff", b"["*1400+b"]"*1400,
                        canonical([event()]).replace("{", '{"schema_version":1,', 1).encode(),
                        canonical([event()]).replace("{", "{"+" "*2048, 1).encode()):
                assert await post(c, key, bad) == 400
            assert await post(c, key, b" "*65537) == 413
            assert await post(c, key, [event() for _ in range(101)]) == 400
            for age in (-86410, 90):
                assert await post(c, key, [event(), event(age)]) == 422
            assert app.state.expired == 2 and ledger.summary() == ({}, [])
            batch = canonical([event() for _ in range(100)]).encode()
            assert await post(c, key, batch.ljust(65536)) == 204
            assert ledger.summary()[0]["login_failure"] == 100
    asyncio.run(scenario())


def test_replay_conflict_and_restart(lab):
    app, keys, ledger = lab

    async def scenario():
        item = event()
        async with client(app) as c:
            codes = await asyncio.gather(*(post(c, keys[AUTH], [item]) for _ in range(6)))
            assert codes == [204]*6
            with closing(ledger.connect()) as db:
                received, = db.execute("SELECT received_at FROM events").fetchone()
            assert await post(c, keys[AUTH], [event(), item | {"subject_id": str(uuid.uuid4())}]) == 409
        async with client(create_collector(ledger.path, keys)) as c:
            assert await post(c, keys[AUTH], [item]) == 204
        with closing(ledger.connect()) as db:
            assert db.execute("SELECT received_at FROM events").fetchall() == [(received,)]
    asyncio.run(scenario())


def test_single_decision_per_request(lab):
    app, keys, ledger = lab

    async def scenario():
        item = event()
        async with client(app) as c:
            assert await post(c, keys[AUTH], [item]) == 204
            assert await post(c, keys[AUTH], [item | {"event_id": str(uuid.uuid4())}]) == 409
        assert ledger.summary()[0] == {"login_failure": 1}
    asyncio.run(scenario())


def test_storage_failure_is_not_an_ack(lab, monkeypatch):
    app, keys, ledger = lab

    def unavailable(*_):
        raise sqlite3.OperationalError("private diagnostic")

    monkeypatch.setattr(ledger, "save", unavailable)

    async def scenario():
        async with client(app) as c:
            assert await post(c, keys[AUTH], [event()]) == 503
        assert ledger.summary() == ({}, [])
    asyncio.run(scenario())


def test_delivery_correlation_and_privacy(lab, tmp_path):
    cloud, keys, ledger = lab
    app = create_app(tmp_path / "edge.sqlite3")
    store = app.state.store
    proxy = ProxyQueue(tmp_path / "proxy.sqlite3")
    credential = secrets.token_urlsafe(24)
    store.create_user("test-user", credential, "user")
    origin = "https://127.0.0.1:8443"

    async def scenario():
        marker = str(uuid.uuid4())
        async with client(DemoGateway(app, proxy)) as c:
            for password, expected in [(credential+"x", 401), (credential, 303)]:
                page = await c.get(origin+"/login?data=hidden-marker")
                csrf = re.search(r'name="csrf" value="([^"]+)"', page.text).group(1)
                result = await c.post(origin+"/login", headers={"Origin": origin,
                                      "X-Request-ID": marker},
                                      data={"username": "test-user", "password": password,
                                            "csrf": csrf})
                assert result.status_code == expected
            assert (await c.get(origin+"/admin")).status_code == 403
            assert (await c.get(origin+"/hidden-marker")).status_code == 404
        async with client(cloud) as dest:
            assert await flush(dest, store, proxy, keys) == {AUTH: 2, PROXY: 6}
            assert await flush(dest, store, proxy, keys) == {AUTH: 0, PROXY: 0}
        totals, rows = ledger.summary()
        assert totals == {"login_failure": 1, "login_success": 1, "http_request": 6}
        assert [row[2] for row in rows] == [303, 401]
        for value in (credential, marker, csrf, "hidden-marker", "test-user", *c.cookies.values(),
                      *keys.values()):
            assert value.encode() not in ledger.path.read_bytes() + proxy.path.read_bytes()
    asyncio.run(scenario())


def test_missing_ack_retry_and_source_isolation(lab, tmp_path):
    cloud, keys, ledger = lab
    store = create_app(tmp_path / "edge.sqlite3").state.store
    proxy = ProxyQueue(tmp_path / "proxy.sqlite3")
    rid = str(uuid.uuid4())
    store.authenticate("user", secrets.token_hex(), "test", rid)
    proxy.record(rid, "POST", "/login", 401)

    async def scenario():
        async with client(cloud) as dest:
            async def missing_ack(request):
                await dest.send(request)
                return httpx.Response(204, headers={"X-Batch-SHA256": "wrong"})
            async with httpx.AsyncClient(transport=httpx.MockTransport(missing_ack)) as lost:
                assert await flush(lost, store, proxy, keys) == {AUTH: None, PROXY: None}
            assert len(store.events()) == len(proxy.events()) == 1
            invalid = keys | {AUTH: keys[PROXY]}
            assert await flush(dest, store, proxy, invalid) == {AUTH: None, PROXY: 1}
            assert await flush(dest, store, proxy, keys) == {AUTH: 1, PROXY: 0}
        assert ledger.summary()[0] == {"login_failure": 1, "http_request": 1}
    asyncio.run(scenario())


def test_proxy_log_checkpoint_and_validation(tmp_path):
    queue = ProxyQueue(tmp_path / "proxy.sqlite3")
    log = tmp_path / "access.log"
    record = {"request_id": str(uuid.uuid4()), "route": "/login", "method": "POST",
              "status": 429, "time": "2026-10-12T12:30:01+02:00"}
    log.write_bytes(canonical(record).encode())
    queue.import_log(log)
    assert not queue.events()
    with log.open("ab") as stream:
        stream.write(b"\n")
    queue.import_log(log)
    queue.import_log(log)
    row, = queue.events()
    assert row["occurred_at"] == "2026-10-12T10:30:01+00:00"
    with log.open("ab") as stream:
        stream.write(canonical(record | {"route": "/login?secret"}).encode()+b"\n")
    queue.import_log(log)
    assert queue.dead_count() == 1
    assert queue.events() == [row]


def test_keys_and_trust(tmp_path):
    tmp_path = tmp_path / "private"
    provision(tmp_path)
    with pytest.raises(FileExistsError):
        provision(tmp_path)
    keys = json.loads((tmp_path / "secrets/sources.json").read_text())
    with pytest.raises(ValueError):
        create_collector(tmp_path / "db", keys | {AUTH: keys[PROXY]})
    with pytest.raises(FileNotFoundError):
        https_client(tmp_path / "missing-ca.pem")


def test_limited_per_source(lab):
    app, keys, _ = lab

    async def scenario():
        async with client(app) as c:
            for _ in range(120):
                assert await post(c, keys[AUTH], []) == 400
            assert await post(c, keys[AUTH], []) == 429
            assert await post(c, keys[PROXY], []) == 400
    asyncio.run(scenario())
