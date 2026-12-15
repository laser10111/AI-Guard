"""Minimal HTTP access log for the demo gateway and sanitized Nginx JSON lines."""
import hashlib
import json
import os
import uuid
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers

import storage
from edge.queue import Outbox, SCHEMA, count, quarantine
from telemetry import METHODS, PROXY, ROUTES, canonical, require, unique, validate


class ProxyQueue(Outbox):
    source = PROXY
    select_batch = "SELECT rowid,* FROM pending ORDER BY rowid LIMIT ?"
    select_one = "SELECT rowid,* FROM pending WHERE id=?"
    remove_row = "DELETE FROM pending WHERE rowid=?"
    size_sql = "SELECT count(*) FROM pending"

    def __init__(self, path):
        self.path = Path(path)
        storage.private_file(self.path)
        self.unrecorded = 0
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)
            db.executescript("""
                CREATE TABLE IF NOT EXISTS log_state(file_id TEXT, anchor BLOB, skipping INTEGER);
                CREATE TABLE IF NOT EXISTS pending(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS cursor(offset INTEGER NOT NULL);
                INSERT INTO cursor SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM cursor);
            """)

    def connect(self):
        return self._open()

    @property
    def dropped(self):
        with closing(self.connect()) as db:
            row = db.execute("SELECT count FROM diagnostics WHERE name='dropped'").fetchone()
        return (row[0] if row else 0) + self.unrecorded

    def dropped_one(self):
        try:
            with closing(self.connect()) as db, db:
                count(db, "dropped")
        except sqlite3.Error:
            self.unrecorded += 1

    @staticmethod
    def insert(db, request_id, stamp, method, route, status):
        event = {"schema_version": 1, "source_id": PROXY, "source_type": "edge_proxy",
                 "request_id": request_id, "event_id": request_id,
                 "event_type": "http_request", "subject_id": None,
                 "occurred_at": stamp, "attributes": {"method": method, "route": route,
                                                       "status": status}}
        validate(event, PROXY)
        db.execute("INSERT INTO pending VALUES (?,?)", (request_id, canonical(event)))

    def record(self, request_id, method, path, status):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM pending").fetchone()[0] >= 10000:
                raise ValueError("Proxy queue full")
            self.insert(db, request_id, datetime.now(timezone.utc).isoformat(),
                        method if method in METHODS else "OTHER",
                        path if path in ROUTES else "other", status)

    def _parse(self, db, line):
        record = json.loads(line.decode(), object_pairs_hook=unique)
        require(isinstance(record, dict) and record.keys() == {
            "request_id", "time", "method", "route", "status"})
        require(isinstance(record["time"], str))
        stamp = datetime.fromisoformat(record["time"])
        require(stamp.tzinfo is not None)
        rid = record["request_id"]
        if isinstance(rid, str) and len(rid) == 32:
            rid = str(uuid.UUID(rid))
        self.insert(db, rid, stamp.astimezone(timezone.utc).isoformat(),
                    record["method"], record["route"], record["status"])

    @staticmethod
    def _identity(stream):
        info = os.fstat(stream.fileno())
        return f"{info.st_dev}:{info.st_ino}"

    @staticmethod
    def _anchor(stream, offset):
        length = min(offset, 128)
        stream.seek(offset-length)
        return hashlib.sha256(stream.read(length)).digest()

    def import_log(self, path):
        """Bound each transaction. Drain a renamed .1 generation before the new file."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            offset = db.execute("SELECT offset FROM cursor").fetchone()[0]
            state = db.execute("SELECT * FROM log_state").fetchone()
            file_id, anchor, skipping = state or (None, None, False)
            rotated = path.with_name(path.name+".1")
            with path.open("rb") as current:
                changed = file_id and self._identity(current) != file_id
                if changed and rotated.is_file() and not rotated.is_symlink():
                    with rotated.open("rb") as previous:
                        if self._identity(previous) == file_id:
                            if self._read(db, previous, offset, anchor, skipping, retired=True):
                                return True
                            offset, anchor, skipping = 0, None, False
                            changed = False
                            count(db, "rotation")
                if changed:
                    quarantine(db, "rotation_gap", file_id.encode(), position=offset, retain=False)
                    offset, anchor, skipping = 0, None, False
                return self._read(db, current, offset, anchor, skipping)

    def _read(self, db, stream, offset, anchor, skipping, retired=False):
        if (stream.seek(0, 2) < offset or
                (anchor and self._anchor(stream, offset) != anchor)):
            quarantine(db, "truncated", anchor or b"", position=offset, retain=False)
            offset, skipping = 0, False
        stream.seek(offset)
        capacity = 10000 - db.execute(self.size_sql).fetchone()[0]
        for _ in range(min(100, capacity)):
            line = stream.readline(2049)
            if not line:
                break
            complete = line.endswith(b"\n")
            if skipping or len(line) > 2048:
                if not skipping:
                    quarantine(db, "oversize_log", line, position=offset, retain=False)
                skipping = not complete
            elif not complete:
                if not retired:
                    break
                quarantine(db, "partial_log", line, position=offset, retain=False)
            else:
                try:
                    self._parse(db, line)
                except (ValueError, OverflowError, RecursionError, sqlite3.IntegrityError):
                    quarantine(db, "invalid_log", line, position=offset, retain=False)
            offset = stream.tell()
        more = stream.tell() == offset and stream.seek(0, 2) > offset
        db.execute("UPDATE cursor SET offset=?", (offset,))
        db.execute("DELETE FROM log_state")
        db.execute("INSERT INTO log_state VALUES (?,?,?)",
                   (self._identity(stream), self._anchor(stream, offset), skipping))
        return more


class DemoGateway:
    """Observe the HTTP response independently of the password decision, without sockets."""
    def __init__(self, app, queue):
        self.app, self.queue = app, queue

    async def __call__(self, scope, receive, send):
        async def log_response(message):
            if message["type"] == "http.response.start":
                rid = Headers(raw=message["headers"]).get("x-request-id")
                try:
                    await run_in_threadpool(self.queue.record, rid, scope["method"],
                                            scope["path"], message["status"])
                except (ValueError, sqlite3.Error):
                    await run_in_threadpool(self.queue.dropped_one)
            await send(message)

        await self.app(scope, receive, log_response)
