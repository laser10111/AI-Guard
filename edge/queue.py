"""Atomic outbox completion and private, durable quarantine."""
import hashlib
import json
from contextlib import closing
from datetime import datetime, timezone

import storage
from telemetry import AUTH, MAX_BATCH, canonical, require, unique, validate

SCHEMA = """
CREATE TABLE IF NOT EXISTS dead_letter (
    id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, reason TEXT NOT NULL,
    fingerprint TEXT NOT NULL, record TEXT, position INTEGER
);
CREATE TABLE IF NOT EXISTS diagnostics (
    name TEXT PRIMARY KEY, count INTEGER NOT NULL
);
"""


def count(db, name):
    db.execute("""INSERT INTO diagnostics VALUES (?,1)
                  ON CONFLICT(name) DO UPDATE SET count=count+1""", (name,))


def quarantine(db, reason, raw, *, position=None, retain=True):
    # Never copy untrusted raw access-log lines, even to local diagnostics.
    db.execute("INSERT INTO dead_letter VALUES (NULL,?,?,?,?,?)",
               (datetime.now(timezone.utc).isoformat(), reason, hashlib.sha256(raw).hexdigest(),
                raw.decode() if retain else None, position))
    count(db, reason)


def decode_queue_text(raw):
    # Preserve malformed TEXT as bytes so validation can isolate just that row.
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw


class Outbox:
    def _open(self):
        return storage.connect(self.path)

    def record_error(self, reason):
        with closing(self._open()) as db, db:
            count(db, reason)

    def dead_count(self):
        with closing(self._open()) as db:
            return db.execute("SELECT count(*) FROM dead_letter").fetchone()[0]

    def _event(self, row):
        if self.source == AUTH:
            eid, stamp, kind, subject, rid, result, peer, version = row
            attrs = {"result_code": result}
            if peer is not None:
                attrs["peer_id"] = peer
            event = {"event_id": eid, "schema_version": version, "source_id": AUTH,
                     "source_type": "edge_auth", "occurred_at": stamp, "event_type": kind,
                     "subject_id": subject, "request_id": rid, "attributes": attrs}
        else:
            eid, raw = row
            require(isinstance(raw, str) and len(raw) <= 2048)
            event = json.loads(raw, object_pairs_hook=unique)
            require(isinstance(event, dict) and event.get("event_id") == eid)
        validate(event, self.source)
        return event

    def events(self, limit=MAX_BATCH, *, isolate=False):
        require(type(limit) is int and 1 <= limit <= MAX_BATCH)
        events = []
        with closing(self._open()) as db, db:
            if isolate:
                db.execute("BEGIN IMMEDIATE")
            db.text_factory = decode_queue_text
            rows = db.execute(self.select_batch, (limit,)).fetchall()
            for rowid, *row in rows:
                try:
                    events.append(self._event(row))
                except (ValueError, RecursionError, OverflowError):
                    if not isolate:
                        raise
                    quarantine(db, "invalid_record", repr(row).encode())
                    db.execute(self.remove_row, (rowid,))
        return events

    def acknowledge(self, events, reason=None):
        with closing(self._open()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for event in events:
                row = db.execute(self.select_one, (event["event_id"],)).fetchone()
                if row is None:
                    continue  # Another exporter already completed this record.
                require(canonical(self._event(row[1:])) == canonical(event))
                if reason:
                    quarantine(db, reason, canonical(event).encode())
                db.execute(self.remove_row, (row[0],))

    def pending_count(self):
        with closing(self._open()) as db:
            return db.execute(self.size_sql).fetchone()[0]
