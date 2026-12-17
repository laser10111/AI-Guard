"""Offline synthetic decisions and the F05 v2 observation boundary. No credentials."""
import hashlib
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import cos, sin, tau
from uuid import UUID

import numpy as np

from telemetry import AUTH, LOGIN, canonical, validate

SPLITS = {
    "train": ("2025-01-01", 42, 381527),
    "calibration": ("2025-04-01", 28, 520139),
    "test": ("2025-08-01", 56, 917633),
}
COLUMNS = ("success", "failure", "blocked", "targets", "failed_targets",
           "peak_failures", "hour_sin", "hour_cos")
INTERVAL = timedelta(minutes=5)


@dataclass(frozen=True)
class Window:
    features: tuple
    scenario: str
    nat: bool
    hour: int
    day: int
    incident_visible: bool
    intended: int
    proxy_only: int
    late: int
    quarantine: int
    fingerprint: str


def uid(key):
    return str(UUID(bytes=hashlib.sha256(key.encode()).digest()[:16], version=4))


def decisions(rng, scenario, nat):
    """Produce anonymous target indexes and synthetic success flags, never logins."""
    if scenario == "repeated":
        n = int(rng.integers(4, 16))
        return [(0, False)] * (n-1) + [(0, rng.random() < .08)]
    if scenario == "spread":
        return [(target, rng.random() < .025)
                for target in range(int(rng.integers(4, 13)))
                for _ in range(1 + int(rng.random() < .25))]
    if scenario == "subtle":
        n = int(rng.integers(2, 5))
        return [(int(rng.integers(0, 3)), rng.random() < .18) for _ in range(n)]
    if scenario != "normal":
        raise ValueError("Unknown population")
    if rng.random() < .038:
        # Ordinary recovery after typing mistakes, sometimes abandoned.
        return [(0, False)] * int(rng.integers(2, 7)) + [(0, rng.random() < .85)]
    count = int(rng.integers(3, 13)) if nat else 1 + int(rng.random() < .14)
    attempts = []
    for target in range(count):
        errors = min(3, int(rng.geometric(.86))-1)
        attempts.extend([(target, False)] * errors)
        attempts.append((target, rng.random() < .97))
    return attempts


def edge_outcomes(attempts):
    """One sequential client per interval. Edge refunds successes."""
    failures = Counter()
    total = 0
    for target, ok in attempts:
        if failures[target] >= 5 or total >= 10:
            kind = "login_throttled"
        elif ok:
            kind = "login_success"
        else:
            failures[target] += 1
            total += 1
            kind = "login_failure"
        yield target, kind


def features(start, deliveries):
    """Aggregate only decisions that were observable at the end of one UTC slot."""
    if (start.tzinfo != timezone.utc or start.minute % 5 or start.second or start.microsecond):
        raise ValueError("Expected aligned UTC slot")
    end = start + INTERVAL
    seen, requests, counts = {}, set(), Counter()
    peers, targets, failed = set(), set(), Counter()
    for event, received in deliveries:
        instant = validate(event, event["source_id"])
        if (event["source_id"] != AUTH or event["schema_version"] != 2 or
                event["event_type"] not in LOGIN or not start <= instant < end or received >= end):
            continue
        if not received >= instant:
            raise ValueError("Synthetic delivery precedes occurrence")
        key = event["event_id"]
        if key in seen:
            if seen[key] != event:
                raise ValueError("Inconsistent replay")
            continue
        if event["request_id"] in requests:
            raise ValueError("Conflicting decision")
        requests.add(event["request_id"])
        seen[key] = event
        peers.add(event["attributes"]["peer_id"])
        target = event["subject_id"]
        targets.add(target)
        kind = event["event_type"]
        counts[kind] += 1
        if kind == "login_failure":
            failed[target] += 1
    if len(peers) > 1:
        raise ValueError("Mixed peers")
    angle = tau * start.hour / 24
    return (counts["login_success"], counts["login_failure"], counts["login_throttled"],
            len(targets), len(failed), max(failed.values(), default=0),
            round(sin(angle), 10), round(cos(angle), 10))


def sample(split, index, rng, *, audit=None):
    date, days, seed = SPLITS[split]
    if not 0 <= index < days * 288:
        raise ValueError("Slot outside split")
    start = datetime.fromisoformat(date).replace(tzinfo=timezone.utc) + index * INTERVAL
    prefix = f"{seed}/{index}"
    peer = uid(prefix)
    work = start.weekday() < 5 and 7 <= start.hour < 19
    nat = rng.random() < (.22 if work else .055)
    scenario = "normal"
    if split != "train" and rng.random() < .05:
        scenario = str(rng.choice(["repeated", "spread", "subtle"], p=[.4, .35, .25]))
    attempts = decisions(rng, scenario, nat)
    if nat and scenario != "normal":
        attempts += [(100+i, True) for i in range(int(rng.integers(1, 5)))]
        rng.shuffle(attempts)
    # Loss and delay are independent of labels. Proxy-only events lack a target.
    unavailable = rng.random() < .012
    delivered, kept = [], []
    for target, ok in attempts:
        if rng.random() >= .025:
            kept.append((target, ok))
    late = quarantine = 0
    incident_visible = False
    offsets = sorted(rng.integers(0, 300, size=len(kept)).tolist())
    for i, (target, kind) in enumerate(edge_outcomes(kept)):
        at = start + timedelta(seconds=offsets[i])
        if rng.random() < .003:
            quarantine += 1
            continue
        delay = 301 if unavailable else int(rng.choice([2, 12, 150], p=[.94, .05, .01]))
        arrival = at + timedelta(seconds=delay)
        late += int(arrival >= start + INTERVAL)
        incident_visible |= bool(target < 100 and arrival < start + INTERVAL)
        event = {"source_id": AUTH, "source_type": "edge_auth", "schema_version": 2,
                 "event_id": uid(f"{prefix}/e{i}"), "request_id": uid(f"{prefix}/r{i}"),
                 "subject_id": uid(f"{prefix}/a{target}"), "occurred_at": at.isoformat(),
                 "event_type": kind, "attributes": {"peer_id": peer, "result_code": LOGIN[kind]}}
        delivered.append((event, arrival))
        if rng.random() < .015:
            delivered.append((event, arrival))
    if audit is not None:
        audit(start, delivered)
    values = features(start, delivered)
    if sum(values[:3]) != len(kept)-late-quarantine:
        raise ValueError("Observation mismatch")
    trace = [(e["event_id"], e["subject_id"], e["event_type"], e["occurred_at"], t.isoformat())
             for e, t in delivered]
    return Window(values, scenario, bool(nat), start.hour, index//288, incident_visible, len(attempts),
                  len(attempts)-len(kept), late, quarantine,
                  hashlib.sha256(canonical([prefix, trace]).encode()).hexdigest())


def generate(split):
    _, days, seed = SPLITS[split]
    rng = np.random.default_rng(seed)
    return [sample(split, i, rng) for i in range(days*288)]
