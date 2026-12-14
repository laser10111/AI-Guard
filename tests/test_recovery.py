"""Recovery regressions for ephemeral desktop accounts."""
import secrets
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from edge.recovery import Recovery
from edge.store import Store, digest


def login(store, name, password):
    return store.authenticate(name, password, "127.0.0.1", str(uuid.uuid4()))


@pytest.fixture
def lab(tmp_path):
    store = Store(tmp_path / "edge.sqlite3")
    old = secrets.token_urlsafe(20)
    store.create_user("student", old, "user")
    store.create_user("admin", secrets.token_urlsafe(20), "admin")
    status, token = login(store, "student", old)
    assert status == 303
    return store, Recovery(store), old, token


def test_recovery_revokes_all_sessions_and_is_single_use(lab):
    store, recovery, old, token = lab
    other = login(store, "student", old)[1]
    code = recovery.issue(token)
    new = secrets.token_urlsafe(22)
    with store.connect() as db:
        hashed = db.execute("SELECT code_hash FROM backup_codes").fetchone()[0]
        assert hashed.startswith("$argon2id$") and code not in hashed
    assert recovery.reset("student", code, "short") == 400
    assert recovery.reset("admin", code, new) == 401
    assert recovery.reset("STUDENT", code.lower().replace("-", " "), new) == 200
    assert recovery.reset("student", code, old) == 401
    assert store.session_user(token) is None and store.session_user(other) is None
    assert login(store, "student", old)[0] == 401
    status, session = login(store, "student", new)
    assert status == 303 and store.session_user(session)["role"] == "user"
    assert code not in str(store.events()) and new not in str(store.events())


def test_issue_needs_recent_session_and_rotates(lab):
    store, recovery, _, token = lab
    assert recovery.issue(None) is None
    first = recovery.issue(token)
    second = recovery.issue(token)
    assert first != second
    with store.connect() as db:
        db.execute("UPDATE sessions SET expires_at=expires_at-301 WHERE token_hash=?",
                   (digest(token),))
    assert recovery.issue(token) is None
    store.revoke(token)
    assert recovery.issue(token) is None
    new = secrets.token_urlsafe(20)
    assert recovery.reset("student", first, new) == 401
    assert recovery.reset("student", second, new) == 200


def test_one_winner_for_simultaneous_resets(lab):
    store, recovery, _, token = lab
    code = recovery.issue(token)
    passwords = [secrets.token_urlsafe(20) for _ in range(2)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda p: recovery.reset("student", code, p), passwords))
    assert sorted(results) == [200, 401]
    assert login(store, "student", passwords[results.index(200)])[0] == 303


def test_recovery_budget_and_unknown_users(lab):
    store, recovery, old, token = lab
    code = recovery.issue(token)
    for name in ("student", "unknown", "admin", "student", "student", "student", "student"):
        assert recovery.reset(name, "invalid", secrets.token_urlsafe(18)) == 401
    assert recovery.reset("student", code, secrets.token_urlsafe(18)) == 429
    assert login(store, "student", old)[0] == 303


def test_privilege_change_invalidates_backup(lab):
    store, recovery, _, token = lab
    code = recovery.issue(token)
    with store.connect() as db:
        db.execute("UPDATE users SET role='admin' WHERE username='student'")
    assert recovery.reset("student", code, secrets.token_urlsafe(18)) == 401
