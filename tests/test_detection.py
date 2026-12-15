"""Stage 4. Synthetic F05 input only. Fixed UTC clock for exact threshold tests."""
import asyncio
import hashlib
import json
import secrets
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

from cloud.detection import RULES, VERSION
from cloud.main import Conflict, Ledger, create_collector
from telemetry import AUTH, LOGIN, PROXY, SOURCES, canonical, validate

DAY = datetime(2026, 12, 15, 12, 4, 58, tzinfo=timezone.utc)
NIGHT = DAY.replace(hour=1)
PEER = str(uuid4())
ACCOUNT = str(uuid4())


def signal(at=DAY, kind="login_failure", account=ACCOUNT, peer=PEER):
    event = {"event_id": str(uuid4()), "request_id": str(uuid4()),
             "schema_version": 2, "source_id": AUTH, "source_type": "edge_auth",
             "occurred_at": at.isoformat(), "event_type": kind, "subject_id": account,
             "attributes": {"result_code": LOGIN[kind], "peer_id": peer}}
    return event, validate(event, AUTH)


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path/"events.sqlite3")


def snapshot(ledger):
    with closing(ledger.connect()) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM alerts ORDER BY rowid")]


@pytest.mark.parametrize("rule,size", [("repeated", 5), ("spread", 5), ("night", 3), ("volume", 10)])
def test_threshold_and_evidence(ledger, rule, size):
    start = NIGHT if rule == "night" else DAY
    batch = [signal(start+timedelta(seconds=i),
                    kind="login_throttled" if rule == "volume" else "login_failure",
                    account=str(uuid4()) if rule == "spread" else ACCOUNT) for i in range(size)]
    received = start + timedelta(seconds=30)
    ledger.save(batch[:-1], received)
    assert snapshot(ledger) == []
    ledger.save(batch[-1:], received)
    alert, = snapshot(ledger)
    assert (alert["version"], alert["rule"], alert["priority"]) == (VERSION, rule, RULES[rule][1])
    assert alert["peer"] == PEER and alert["target"] == (ACCOUNT if rule == "repeated" else "")
    assert json.loads(alert["evidence"]) == [row["event_id"] for row, _ in batch]
    assert alert["first_at"] == start.isoformat()
    assert alert["last_at"] == batch[-1][1].isoformat()
    assert alert["detected_at"] == received.isoformat()
    ledger = Ledger(ledger.path)
    ledger.save(batch, received)
    assert snapshot(ledger) == [alert]


@pytest.mark.parametrize("gap,expected", [(299999999, 1), (300000000, 0), (300000001, 0)])
def test_rolling_time_with_late_middle_record(ledger, gap, expected):
    end = DAY+timedelta(microseconds=gap)
    ledger.save([signal(end), signal(DAY), signal(DAY), signal(end)], end)
    ledger.save([signal(DAY+timedelta(seconds=2))], end+timedelta(seconds=5))
    assert len(snapshot(ledger)) == expected


def test_separate_peers_and_targets(ledger):
    other = str(uuid4())
    ledger.save([signal() for _ in range(4)] + [signal(peer=other) for _ in range(4)]
                + [signal(account=other)], DAY)
    assert snapshot(ledger) == []
    ledger.save([signal(), signal(peer=other)], DAY)
    assert {row["peer"] for row in snapshot(ledger)} == {PEER, other}


def test_night_is_context_and_six_is_excluded(ledger):
    six = NIGHT.replace(hour=6, minute=0, second=0)
    ledger.save([signal(six-timedelta(seconds=1)) for _ in range(2)]
                + [signal(six), signal(NIGHT, "login_success")], six)
    assert not snapshot(ledger)
    midnight = NIGHT.replace(hour=0, minute=0, second=0)
    ledger.save([signal(midnight) for _ in range(3)], six)
    assert ledger.recent_alerts() == [("night", midnight.isoformat())]


def test_throttling_is_not_failed_verification(ledger):
    ledger.save([signal(NIGHT, "login_throttled", account=str(uuid4())) for _ in range(8)]
                + [signal(NIGHT), signal(NIGHT, "login_success")], NIGHT)
    assert ledger.recent_alerts() == [("volume", NIGHT.isoformat())]


def test_cross_batch_cooldown_and_new_incident(ledger):
    for seconds in (0, 1, 299, 300):
        at = DAY+timedelta(seconds=seconds)
        ledger.save([signal(at) for _ in range(5)], at)
    hits = [a for a in snapshot(ledger) if a["rule"] == "repeated"]
    assert [a["last_at"] for a in hits] == [DAY.isoformat(), (DAY+timedelta(seconds=300)).isoformat()]


def test_multiple_periods_and_unordered_batches(ledger):
    later = DAY+timedelta(hours=1)
    ledger.save([signal(later) for _ in range(5)]+[signal() for _ in range(5)], later)
    assert len(snapshot(ledger)) == 2
    ledger.save([signal(DAY-timedelta(seconds=2)) for _ in range(5)], later)
    assert len([r for r in snapshot(ledger) if r["rule"] == "repeated"]) == 2


def test_parallel_and_duplicate_delivery(ledger):
    batches = [[signal()] for _ in range(5)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda b: ledger.save(b, DAY), batches*3))
    assert len(snapshot(ledger)) == 1
    assert ledger.summary()[0] == {"login_failure": 5}


def test_exclude_proxy_recovery_and_legacy(ledger):
    rows = []
    for _ in range(12):
        event, at = signal()
        proxy = event | {"source_id": PROXY, "source_type": "edge_proxy", "schema_version": 1,
                         "event_type": "http_request", "subject_id": None,
                         "attributes": {"method": "POST", "route": "/login", "status": 429}}
        legacy = event | {"schema_version": 1, "attributes": {"result_code": "invalid_credentials"}}
        reset = signal()[0] | {"event_type": "password_reset_failure",
                               "attributes": {"result_code": "invalid"}}
        for e in (proxy, legacy, reset):
            rows.append((e, validate(e, e["source_id"])))
    ledger.save(rows, at)
    assert snapshot(ledger) == []
    with closing(ledger.connect()) as db:
        assert db.execute("SELECT count(*) FROM login_signals").fetchone()[0] == 0


def test_conflict_does_not_count_partial_batch(ledger):
    event, stamp = signal()
    ledger.save([(event, stamp)], DAY)
    with pytest.raises(Conflict):
        ledger.save([signal() for _ in range(4)]+[(event | {"subject_id": str(uuid4())}, stamp)], DAY)
    assert not snapshot(ledger)
    assert ledger.summary()[0] == {"login_failure": 1}


def test_no_ack_when_alert_storage_fails_and_no_log_text(ledger):
    tokens = {name: secrets.token_hex(32) for name in SOURCES}
    app = create_collector(ledger.path, tokens)
    now = datetime.now(timezone.utc)
    batch = [signal(now)[0] for _ in range(5)]
    headers = {"Authorization": "Bearer " + tokens[AUTH], "Content-Type": "application/json"}
    body = canonical(batch).encode()

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://127.0.0.1:9443", trust_env=False) as c:
            for field in ("subject_id", "event_type", "event_id", "request_id"):
                bad = batch[:-1] + [batch[-1] | {field: "synthetic-marker\r\nline"}]
                response = await c.post("/v1/events", headers=headers, json=bad)
                assert response.status_code == 400
            assert not snapshot(ledger)
            with closing(ledger.connect()) as db:
                db.execute("""CREATE TRIGGER broken BEFORE INSERT ON alerts
                              BEGIN SELECT RAISE(FAIL,'lab alert write'); END""")
            result = await c.post("/v1/events", headers=headers, content=body)
            assert result.status_code == 503 and "x-batch-sha256" not in result.headers
            assert not ledger.summary()[0] and not snapshot(ledger)
            with closing(ledger.connect()) as db:
                db.execute("DROP TRIGGER broken")
            for _ in range(2):
                reply = await c.post("/v1/events", headers=headers, content=body)
                assert reply.status_code == 204
                assert reply.headers["x-batch-sha256"] == hashlib.sha256(body).hexdigest()
            assert [r["rule"] for r in snapshot(ledger)].count("repeated") == 1
            assert (await c.get("/alerts")).status_code == 404
    asyncio.run(scenario())
    assert b"synthetic-marker" not in ledger.path.read_bytes()


def test_many_decisions_bound_alerts_and_keep_priorities(ledger):
    for i in range(10):
        ledger.save([signal(NIGHT+timedelta(seconds=i)) for _ in range(100)], NIGHT+timedelta(minutes=1))
    hits = snapshot(ledger)
    assert sorted(a["rule"] for a in hits) == ["night", "repeated", "volume"]
    assert sum(len(json.loads(a["evidence"])) for a in hits) == 18
    assert ledger.summary()[0]["login_failure"] == 1000


def test_upgraded_database_does_not_invent_new_alerts(tmp_path):
    path = tmp_path/"events.sqlite3"
    batch = [signal() for _ in range(5)]
    # Schema of v0.2.1, with historical records already acknowledged.
    with closing(sqlite3.connect(path)) as db, db:
        path.chmod(0o600)
        db.execute("""CREATE TABLE events (
            source_id TEXT NOT NULL, event_id TEXT NOT NULL, request_id TEXT NOT NULL,
            event_type TEXT NOT NULL, occurred_at TEXT NOT NULL, received_at TEXT NOT NULL,
            payload TEXT NOT NULL, PRIMARY KEY (source_id,event_id))""")
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?)", [
            (AUTH, e["event_id"], e["request_id"], e["event_type"], e["occurred_at"],
             DAY.isoformat(), canonical(e)) for e, _ in batch])
    ledger = Ledger(path)
    ledger.save(batch, DAY)
    assert ledger.summary()[0] == {"login_failure": 5} and not snapshot(ledger)
    ledger.save([signal() for _ in range(5)], DAY)
    assert len(snapshot(ledger)) == 1
