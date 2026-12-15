"""Online rules for accepted F05 v2 decisions. All timestamps are canonical UTC."""
from collections import OrderedDict, defaultdict, deque
from datetime import datetime, timedelta
from uuid import uuid4

from telemetry import AUTH, LOGIN, canonical

VERSION = "rules-1"
WINDOW = timedelta(minutes=5)
# Threshold and ordinal review priority, never a probability or a blocking decision.
RULES = {"repeated": (5, 3), "spread": (5, 3), "night": (3, 2), "volume": (10, 1)}

SCHEMA = """
CREATE TABLE IF NOT EXISTS login_signals (
    id TEXT PRIMARY KEY, peer TEXT NOT NULL, target TEXT NOT NULL,
    stamp TEXT NOT NULL, kind TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS by_peer_time ON login_signals(peer,stamp,id);
CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY, version TEXT NOT NULL, rule TEXT NOT NULL,
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 3),
    peer TEXT NOT NULL, target TEXT NOT NULL,
    first_at TEXT NOT NULL, last_at TEXT NOT NULL, detected_at TEXT NOT NULL,
    evidence TEXT NOT NULL CHECK(length(evidence)<=512)
);
CREATE UNIQUE INDEX IF NOT EXISTS by_alert_scope ON alerts(version,rule,peer,target,last_at);
CREATE INDEX IF NOT EXISTS by_detection_time ON alerts(detected_at);
"""


def save_signals(db, inserted, received):
    """Only newly accepted decisions participate. Never infer identity from HTTP."""
    changes = defaultdict(list)
    for event, instant in inserted:
        if (event["source_id"] != AUTH or event["schema_version"] != 2 or
                event["event_type"] not in LOGIN):
            continue
        peer = event["attributes"]["peer_id"]
        eid, target = event["event_id"], event["subject_id"]
        db.execute("INSERT INTO login_signals VALUES (?,?,?,?,?)",
                   (eid, peer, target, instant.isoformat(), event["event_type"]))
        changes[peer].append((instant, eid, target))

    for peer, additions in changes.items():
        # Coalesce overlapping neighbourhoods, not the gaps between unrelated times.
        group = []
        for instant, eid, target in sorted(additions):
            if group and instant - group[-1][0] >= 2 * WINDOW:
                scan(db, peer, group, received)
                group = []
            group.append((instant, eid, target))
        scan(db, peer, group, received)


def scan(db, peer, group, received):
    """A late arrival can complete a window ending on an already stored event."""
    new = {item[1] for item in group}
    targets = {item[2] for item in group}
    rows = db.execute("""SELECT stamp,id,target,kind FROM login_signals
                         WHERE peer=? AND stamp>? AND stamp<? ORDER BY stamp,id""",
                      (peer, (group[0][0]-WINDOW).isoformat(),
                       (group[-1][0]+WINDOW).isoformat()))
    attempts = deque(maxlen=RULES["volume"][0])
    night = deque(maxlen=RULES["night"][0])
    failed = defaultdict(lambda: deque(maxlen=RULES["repeated"][0]))
    distinct = OrderedDict()
    emitted = {}

    def check(rule, witnesses, target=""):
        threshold, priority = RULES[rule]
        if len(witnesses) < threshold:
            return
        scope = rule, target
        if scope in emitted and stamp < emitted[scope]+WINDOW:
            return
        evidence = list(witnesses)
        first = evidence[0][0]
        if stamp-first >= WINDOW or not any(eid in new for _, eid in evidence):
            return
        # Suppress repeats on either side of the trigger, including delayed batches.
        previous = db.execute("""SELECT 1 FROM alerts WHERE version=? AND rule=?
                                 AND peer=? AND target=? AND last_at>? AND last_at<? LIMIT 1""",
                              (VERSION, rule, peer, target, (stamp-WINDOW).isoformat(),
                               (stamp+WINDOW).isoformat())).fetchone()
        if previous:
            return
        db.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (str(uuid4()), VERSION, rule, priority, peer, target,
                    first.isoformat(), stamp.isoformat(), received.isoformat(),
                    canonical([eid for _, eid in evidence])))
        emitted[scope] = stamp

    for raw, eid, target, kind in rows:
        stamp = datetime.fromisoformat(raw)
        item = stamp, eid
        attempts.append(item)
        check("volume", attempts)
        if kind != "login_failure":
            continue
        if target in targets:
            failed[target].append(item)
            check("repeated", failed[target], target)
        distinct[target] = item
        distinct.move_to_end(target)
        if len(distinct) > RULES["spread"][0]:
            distinct.popitem(last=False)
        check("spread", distinct.values())
        if stamp.hour < 6:
            night.append(item)
            check("night", night)
