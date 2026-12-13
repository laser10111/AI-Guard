"""Minimal HTTP access log for the demo gateway and sanitized Nginx JSON lines."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers

from telemetry import METHODS, PROXY, ROUTES, canonical, require, unique, validate


class ProxyQueue:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.dropped = 0
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pending(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS cursor(offset INTEGER NOT NULL);
                INSERT INTO cursor SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM cursor);
            """)
        self.path.chmod(0o600)

    def connect(self):
        return sqlite3.connect(self.path, timeout=1)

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

    def import_log(self, path):
        """One append-only lab log. Advance the byte offset atomically with the batch."""
        with path.open("rb") as stream, closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            offset = db.execute("SELECT offset FROM cursor").fetchone()[0]
            require(stream.seek(0, 2) >= offset)
            stream.seek(offset)
            capacity = 10000 - db.execute("SELECT count(*) FROM pending").fetchone()[0]
            require(capacity > 0)
            for _ in range(min(100, capacity)):
                line = stream.readline(2049)
                require(len(line) <= 2048)
                if not line.endswith(b"\n"):
                    break
                record = json.loads(line.decode(), object_pairs_hook=unique)
                require(isinstance(record, dict) and record.keys() == {
                    "request_id", "time", "method", "route", "status"})
                require(isinstance(record["time"], str))
                stamp = datetime.fromisoformat(record["time"])
                require(stamp.tzinfo is not None)
                self.insert(db, record["request_id"], stamp.astimezone(timezone.utc).isoformat(),
                            record["method"], record["route"], record["status"])
                offset = stream.tell()
            db.execute("UPDATE cursor SET offset=?", (offset,))

    def events(self):
        with closing(self.connect()) as db:
            return [json.loads(row[0], object_pairs_hook=unique) for row in
                    db.execute("SELECT payload FROM pending ORDER BY rowid LIMIT 100")]

    def acknowledge(self, events):
        with closing(self.connect()) as db, db:
            db.executemany("DELETE FROM pending WHERE id=?",
                           [(event["event_id"],) for event in events])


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
                    self.queue.dropped += 1
            await send(message)

        await self.app(scope, receive, log_response)
