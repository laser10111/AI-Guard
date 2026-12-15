"""SQLite identity, session, rate-limit and telemetry storage."""
import hashlib
import hmac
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

import storage
from edge.queue import SCHEMA, Outbox
from telemetry import AUTH, LOGIN, RECOVERY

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
    if not value.isascii():
        raise ValueError("Invalid username")
    value = value.lower()
    if not USERNAME.fullmatch(value):
        raise ValueError("Invalid username")
    return value


def valid_token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


class Store(Outbox):
    def __init__(self, path, *, exporter=False):
        self.path = Path(path)
        storage.private_file(self.path)
        with self.connect() as db:
            db.executescript(SCHEMA)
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
                CREATE TRIGGER IF NOT EXISTS revoke_on_identity_change
                AFTER UPDATE OF password_hash, role ON users
                WHEN OLD.password_hash != NEW.password_hash OR OLD.role != NEW.role
                BEGIN
                    DELETE FROM sessions WHERE user_id = OLD.id;
                END;
                CREATE TABLE IF NOT EXISTS attempts (
                    attempted_at INTEGER NOT NULL, account_hash TEXT NOT NULL,
                    peer_hash TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS revoke_on_rename
                AFTER UPDATE OF username ON users
                BEGIN
                    DELETE FROM sessions WHERE user_id = OLD.id;
                END;
                CREATE TABLE IF NOT EXISTS local_keys (id INTEGER PRIMARY KEY, material BLOB NOT NULL);
            """)
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO local_keys VALUES (1,?)", (secrets.token_bytes(32),))
            self.key = db.execute("SELECT material FROM local_keys WHERE id=1").fetchone()[0]
            columns = {r[1] for r in db.execute("PRAGMA table_info(outbox)")}
            if columns and "peer_id" not in columns:
                db.execute("ALTER TABLE outbox RENAME TO old_outbox")
            db.execute("""CREATE TABLE IF NOT EXISTS outbox (
                event_id TEXT PRIMARY KEY NOT NULL, occurred_at TEXT NOT NULL,
                event_type TEXT NOT NULL, subject_id TEXT, request_id TEXT NOT NULL,
                result_code TEXT NOT NULL, peer_id TEXT, version INTEGER NOT NULL
            )""")
            if columns and "peer_id" not in columns:
                db.execute("INSERT INTO outbox SELECT *, NULL, 1 FROM old_outbox ORDER BY rowid")
                db.execute("DROP TABLE old_outbox")
        self.dummy_hash = None if exporter else HASHER.hash(secrets.token_urlsafe(32))

    def pseudonym(self, category, value):
        raw = hmac.digest(self.key, (category + ":" + value).encode(), "sha256")
        return str(uuid.UUID(bytes=raw[:16], version=4))

    @staticmethod
    def check_capacity(db):
        if db.execute("SELECT count(*) FROM outbox").fetchone()[0] >= QUEUE_LIMIT:
            raise QueueFull()

    def emit(self, db, kind, subject, request_id=None, peer=None):
        self.check_capacity(db)
        code = LOGIN[kind] if kind in LOGIN else RECOVERY[kind]
        stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        db.execute("INSERT INTO outbox VALUES (?, ?, ?, ?, ?, ?, ?, 2)",
                   (str(uuid.uuid4()), stamp, kind, subject, request_id or str(uuid.uuid4()),
                    code, self.pseudonym("peer", peer) if peer is not None else None))

    @contextmanager
    def connect(self):
        db = storage.connect(self.path)
        db.row_factory = sqlite3.Row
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

    def reserve_attempt(self, username, peer):
        account = digest(normalize_username(username))
        address = digest(peer)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.check_capacity(db)
            now = time.time_ns()
            # Count legacy buckets conservatively for one period after their end.
            previous = {}
            legacy = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='limits'"
            ).fetchone()
            if legacy:
                cutoff = now // (RATE_SECONDS * 1_000_000_000) - 1
                previous = dict(db.execute("""
                    SELECT scope, sum(count) FROM limits WHERE bucket >= ? AND
                    (scope='global' OR (scope='peer' AND key_hash=?)
                     OR (scope='account' AND key_hash=?)) GROUP BY scope
                """, (cutoff, address, account)))
            db.execute("DELETE FROM attempts WHERE attempted_at <= ?",
                       (now - RATE_SECONDS * 1_000_000_000,))
            counts = db.execute("""
                SELECT count(*), count(*) FILTER (WHERE peer_hash=?),
                       count(*) FILTER (WHERE account_hash=? AND peer_hash=?) FROM attempts
            """, (address, account, address)).fetchone()
            if (counts[0] + previous.get("global", 0) >= 60
                    or counts[1] + previous.get("peer", 0) >= 10
                    or counts[2] + previous.get("account", 0) >= 5):
                return False
            rowid = db.execute("INSERT INTO attempts VALUES (?, ?, ?)",
                               (now, account, address)).lastrowid
            return rowid, now, account, address

    def authenticate(self, username, password, peer, request_id, previous=None):
        username = normalize_username(username)
        request_id = str(uuid.UUID(request_id))
        reservation = self.reserve_attempt(username, peer)
        with self.connect() as db:
            if not reservation:
                db.execute("BEGIN IMMEDIATE")
            user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            subject = user["id"] if user else self.pseudonym("unknown", username)
            if not reservation:
                self.emit(db, "login_throttled", subject, request_id, peer)
                return 429, None
        stored_hash = user["password_hash"] if user else self.dummy_hash
        try:
            verified = HASHER.verify(stored_hash, password)
        except VerificationError:
            verified = False
        success = bool(user and verified)
        token = secrets.token_urlsafe(32) if success else None
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            now = int(time.time())
            if success:
                # A paused worker can outlive the window. SQLite may reuse a rowid.
                db.execute("""DELETE FROM attempts WHERE rowid=? AND attempted_at=?
                              AND account_hash=? AND peer_hash=?""", reservation)
                if not db.execute(
                    "SELECT 1 FROM users WHERE id=? AND password_hash=? AND role=? AND username=?",
                    (user["id"], stored_hash, user["role"], username)
                ).fetchone():
                    return 503, None
            self.emit(db, "login_success" if success else "login_failure",
                      subject, request_id, peer)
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

    source = AUTH
    select_batch = "SELECT rowid,* FROM outbox ORDER BY rowid LIMIT ?"
    select_one = "SELECT rowid,* FROM outbox WHERE event_id=?"
    remove_row = "DELETE FROM outbox WHERE rowid=?"
    size_sql = "SELECT count(*) FROM outbox"
