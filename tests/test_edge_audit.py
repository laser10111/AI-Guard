"""Additional Stage 2 controls against temporary lab data only."""
import asyncio
import json
import secrets
import sqlite3
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest

from edge.main import read_form, InvalidForm, TEMPLATES
from edge.store import Store, digest, HASHER, RATE_SECONDS


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "audit.db")


def test_rolling_account_budget_across_boundary(store, monkeypatch):
    now = RATE_SECONDS * 10**9
    monkeypatch.setattr("edge.store.time.time_ns", lambda: now - 1)
    for i in range(5):
        assert store.reserve_attempt("Test-User", "same")
    monkeypatch.setattr("edge.store.time.time_ns", lambda: now)
    assert not store.reserve_attempt("test-user", "same")
    assert store.reserve_attempt("test-user", "another")
    now *= 2
    assert store.reserve_attempt("test-user", "same")


def test_existing_budget_survives_upgrade(store):
    with store.connect() as db:
        db.execute("CREATE TABLE limits (bucket INTEGER, scope TEXT, key_hash TEXT, count INTEGER)")
        db.execute("INSERT INTO limits VALUES (1,'account',?,5)", (digest("member"),))
    with patch("edge.store.time.time_ns", return_value=2 * RATE_SECONDS * 10**9):
        assert not store.reserve_attempt("member", "peer")
        assert store.reserve_attempt("other", "peer")


def test_concurrent_reservations_and_peer_and_global_limits(store):
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda i: bool(store.reserve_attempt("member", "same")), range(12)))
    assert sum(results) == 5
    for i in range(10):
        assert store.reserve_attempt(f"member-{i}", "shared")
    assert not store.reserve_attempt("unrelated", "shared")
    for i in range(45):
        assert store.reserve_attempt(f"unique-{i}", f"peer-{i}")
    assert not store.reserve_attempt("new-member", "new-peer")


def test_identity_change_revokes_session_and_rechecks_after_verification(store):
    password = secrets.token_urlsafe(24)
    store.create_user("test-user", password, "user")

    def login():
        return store.authenticate("test-user", password, "peer", str(uuid.uuid4()))

    status, token = login()
    assert status == 303
    with store.connect() as db:
        db.execute("UPDATE users SET role='admin'")
    assert store.session_user(token) is None
    status, other = login()
    assert status == 303

    def change_during_verification(encoded, supplied):
        result = original(encoded, supplied)
        with store.connect() as db:
            db.execute("UPDATE users SET password_hash=?", (HASHER.hash(secrets.token_urlsafe()),))
        return result

    original = HASHER.verify
    with patch.object(type(HASHER), "verify", side_effect=change_during_verification):
        assert login() == (503, None)
    assert store.session_user(other) is None
    assert len(store.events()) == 2


def test_atomic_rollback_and_contract(store):
    password = secrets.token_urlsafe(24)
    store.create_user("test-user", password, "user")
    with store.connect() as db:
        db.execute("""CREATE TRIGGER reject_insert BEFORE INSERT ON sessions
                      BEGIN SELECT RAISE(ABORT, 'lab failure'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        store.authenticate("test-user", password, "peer", str(uuid.uuid4()))
    assert not store.events()
    with store.connect() as db:
        db.execute("DROP TRIGGER reject_insert")
    status, _ = store.authenticate("test-user", password, "peer", str(uuid.uuid4()))
    assert status == 303
    event, = store.events()
    assert set(event) == {"schema_version", "event_id", "source_id", "source_type",
                          "occurred_at", "event_type", "subject_id", "request_id", "attributes"}
    assert event["attributes"]["result_code"] == "success"
    assert uuid.UUID(event["attributes"]["peer_id"])
    assert len(json.dumps(event).encode()) <= 2048
    for invalid in [0, 101, True]:
        with pytest.raises(ValueError):
            store.events(invalid)
    with store.connect() as db:
        db.execute("UPDATE outbox SET result_code=?", ("invalid\nrecord",))
    with pytest.raises(ValueError):
        store.events()


def test_templates_escape_untrusted_text():
    html = TEMPLATES.get_template("home.html").render(
        user={"username": "<b>marker</b>", "role": "user"}, csrf="test")
    assert "&lt;b&gt;marker&lt;/b&gt;" in html
    assert "<b>marker" not in html


def test_form_read_deadline(monkeypatch):
    class SlowForm:
        from starlette.datastructures import Headers
        headers = Headers({"content-type": "application/x-www-form-urlencoded"})

        async def stream(self):
            await asyncio.sleep(1)
            yield b"csrf=test"

    monkeypatch.setattr("edge.main.FORM_SECONDS", 0.01)
    with pytest.raises(InvalidForm):
        asyncio.run(read_form(SlowForm(), ("csrf",)))
