"""Reproducible, entirely synthetic input for panel review. No accounts or sockets."""
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, uuid5

from cloud.main import Ledger
from telemetry import AUTH, LOGIN, PROXY, SOURCES, validate

END = datetime(2026, 12, 20, 17, tzinfo=timezone.utc)


def uid(name):
    return str(uuid5(NAMESPACE_URL, "ai-guard/panel-example/" + name))


def decisions(end=END):
    records = []

    def add(at, peer, target, kind):
        i = len(records)
        records.append(dict(schema_version=2, event_id=uid(f"event/{i}"),
                            request_id=uid(f"request/{i}"), source_id=AUTH,
                            source_type=SOURCES[AUTH], event_type=kind, occurred_at=at.isoformat(),
                            subject_id=uid("target/" + target),
                            attributes=dict(result_code=LOGIN[kind], peer_id=uid("peer/" + peer))))
    for slot, count in enumerate([8, 11, 6, 3, 2, 4, 9, 17, 26, 19, 14, 12]):
        for n in range(count):
            at = end - timedelta(hours=24-2*slot) + timedelta(minutes=3+n*4)
            add(at, str(slot*100+n), str(n), "login_failure" if n == 4 else "login_success")
    for group, minute, number in (("spread", 95, 5), ("repeated", 14, 5), ("volume", 43, 10)):
        for n in range(number):
            add(end - timedelta(minutes=minute, seconds=number-n), group,
                str(n) if group == "spread" else group,
                "login_throttled" if group == "volume" else "login_failure")
    event = records[-1]
    records.append(dict(schema_version=1, event_id=uid("proxy"), request_id=event["request_id"],
                        source_id=PROXY, source_type=SOURCES[PROXY], event_type="http_request",
                        occurred_at=event["occurred_at"], subject_id=None,
                        attributes=dict(method="POST", route="/login", status=429)))
    return sorted(records, key=lambda e: e["occurred_at"])


def populate(path, end=END):
    if path.exists():
        raise FileExistsError("Use a fresh disposable database")
    ledger = Ledger(path)
    for event in decisions(end):
        at = validate(event, event["source_id"])
        ledger.save([(event, at)], at+timedelta(seconds=1))
    return ledger
