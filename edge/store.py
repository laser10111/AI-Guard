"""SQLite identity, session, rate-limit and telemetry storage."""
import hashlib
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from argon2.low_level import Type

SESSION_SECONDS = 1800
RATE_SECONDS = 300
QUEUE_LIMIT = 10000
USERNAME = re.compile(r"[a-z0-9][a-z0-9_.-]{2,31}", re.ASCII)
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}", re.ASCII)
HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=1,
                        hash_len=32, salt_len=16, type=Type.ID)


class QueueFull(Exception):
    """Telemetry is full; reject new authentication rather than silently dropping it."""


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_username(value):
    value = value.lower()
    if not USERNAME.fullmatch(value):
        raise ValueError("Invalid username")
    return value


def valid_token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL, role TEXT NOT NULL
                        CHECK (role IN ('user', 'admin'))
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL
                        REFERENCES users(id) ON DELETE CASCADE,
                    expires_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS limits (
                    bucket INTEGER NOT NULL, scope TEXT NOT NULL, key_hash TEXT NOT NULL,
                    count INTEGER NOT NULL, PRIMARY KEY (bucket, scope, key_hash)
                );
                CREATE TABLE IF NOT EXISTS outbox (
                    event_id TEXT PRIMARY KEY, occurred_at TEXT NOT NULL,
                    event_type TEXT NOT NULL CHECK (event_type IN ('login_success','login_failure')),
                    subject_id TEXT, request_id TEXT NOT NULL,
                    result_code TEXT NOT NULL
                );
            """)
        self.path.chmod(0o600)
        # A missing username still costs one Argon2id verification.
        self.dummy_hash = HASHER.hash(secrets.token_urlsafe(32))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_user(self, username, password, role):
        username = normalize_username(username)
        if role not in {"user", "admin"}:
            raise ValueError("Invalid role")
        if not 12 <= len(password) <= 128 or len(password.encode("utf-8")) > 512:
            raise ValueError("Password must contain 12–128 characters (max 512 bytes)")
        user_id = str(uuid.uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO users VALUES (?, ?, ?, ?)",
                       (user_id, username, HASHER.hash(password), role))
        return user_id

    def reserve_attempt(self, username, peer, now):
        bucket = now // RATE_SECONDS
        # The global budget bounds the number of per-account/per-peer entries.
        keys = (("global", digest("edge"), 60),
                ("peer", digest(peer), 10),
                ("account", digest(username), 5))
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM limits WHERE bucket < ?", (bucket,))
            for scope, key, limit in keys:
                row = db.execute(
                    "SELECT count FROM limits WHERE bucket=? AND scope=? AND key_hash=?",
                    (bucket, scope, key)).fetchone()
                if row and row["count"] >= limit:
                    return False
            for scope, key, _ in keys:
                db.execute("""
                    INSERT INTO limits VALUES (?, ?, ?, 1)
                    ON CONFLICT(bucket, scope, key_hash) DO UPDATE SET count=count+1
                """, (bucket, scope, key))
        return True

    def authenticate(self, username, password, peer, request_id, previous=None):
        now = int(time.time())
        if not self.reserve_attempt(username, peer, now):
            return 429, None
        with self.connect() as db:
            user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        stored_hash = user["password_hash"] if user else self.dummy_hash
        try:
            verified = HASHER.verify(stored_hash, password)
        except VerificationError:
            verified = False
        success = bool(user and verified)
        token = secrets.token_urlsafe(32) if success else None
        event_id = str(uuid.uuid4())
        timestamp = datetime.fromtimestamp(now, timezone.utc).isoformat()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM outbox").fetchone()[0] >= QUEUE_LIMIT:
                raise QueueFull()
            db.execute("INSERT INTO outbox VALUES (?, ?, ?, ?, ?, ?)",
                       (event_id, timestamp, "login_success" if success else "login_failure",
                        user["id"] if user else None, request_id,
                        "success" if success else "invalid_credentials"))
            if success:
                db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
                if valid_token(previous):
                    db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(previous),))
                db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                           (digest(token), user["id"], now + SESSION_SECONDS))
        return (303, token) if success else (401, None)

    def session_user(self, token):
        if not valid_token(token):
            return None
        with self.connect() as db:
            user = db.execute("""
                SELECT users.id, users.username, users.role FROM sessions
                JOIN users ON sessions.user_id=users.id
                WHERE token_hash=? AND expires_at>?
            """, (digest(token), int(time.time()))).fetchone()
        return dict(user) if user else None

    def revoke(self, token):
        if valid_token(token):
            with self.connect() as db:
                db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(token),))

    def events(self, limit=100):
        """Read-only bounded outbox; stage 3 will add authenticated delivery and ACK."""
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid batch size")
        with self.connect() as db:
            rows = db.execute("SELECT * FROM outbox ORDER BY occurred_at,event_id LIMIT ?",
                              (limit,)).fetchall()
        return [{
            "schema_version": 1, "event_id": row["event_id"],
            "source_id": "edge-auth-local", "source_type": "edge_auth",
            "occurred_at": row["occurred_at"], "event_type": row["event_type"],
            "subject_id": row["subject_id"], "request_id": row["request_id"],
            "attributes": {"result_code": row["result_code"]},
        } for row in rows]
