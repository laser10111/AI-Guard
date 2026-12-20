"""Read-only, bounded presentation of confirmed Cloud records."""
import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cloud.detection import RULES, VERSION
from telemetry import AUTH, LOGIN, canonical

KINDS = {"all": "Wszystkie", "login_success": "Sukces", "login_failure": "Odmowa",
         "login_throttled": "Ograniczenie"}
TITLES = {"repeated": "Seria błędów na jednym koncie", "spread": "Próby na wielu kontach",
          "night": "Nocna seria błędów", "volume": "Wzmożony ruch"}
LIMIT = 5000
PAGE = 8
EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/stage-05/results.json"
EXPECTED = "a0703d4c450b76016cd8fc244c767563e9abf1c4e62811e53ca0f9e46ee5fabb"


def benchmark():
    result = json.loads(EVIDENCE.read_text("utf8"))
    if hashlib.sha256(canonical(result).encode()).hexdigest() != EXPECTED:
        raise ValueError("Unexpected benchmark")
    metrics = result["metrics"]["all"]
    return [(label, f"{100 * metrics[key]['recall']:.2f}".replace(".", ","), metrics[key]["fp"])
            for key, label in (("stage4", "Reguły aktywne"), ("rules", "Po kalibracji"),
                               ("iforest", "Isolation Forest"))]


def parse_filters(query):
    if len(query.multi_items()) != len(query) or set(query) - {"hours", "kind", "page", "alerts"}:
        raise ValueError
    hours, kind = query.get("hours", "24"), query.get("kind", "all")
    if hours not in ("1", "24", "168") or kind not in KINDS:
        raise ValueError
    pages = []
    for key in ("page", "alerts"):
        raw = query.get(key, "1")
        if not (raw.isascii() and raw.isdecimal() and 1 <= len(raw) <= 3 and
                1 <= int(raw) <= LIMIT // PAGE):
            raise ValueError
        pages.append(int(raw))
    return int(hours), kind, *pages


def instant(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo != timezone.utc or stamp.isoformat() != value:
        raise ValueError
    return stamp


def page(items, number):
    offset = (number - 1) * PAGE
    return dict(rows=items[offset:offset+PAGE], page=number, total=len(items),
                pages=max(1, (len(items)+PAGE-1)//PAGE))


class Reader:
    def __init__(self, path):
        self.path = Path(path)

    def snapshot(self, now, hours, kind, events_page, alerts_page):
        start = now - timedelta(hours=hours)
        bounds = start.isoformat(), now.isoformat()
        uri = self.path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=.5)) as db:
            db.execute("BEGIN")
            events = db.execute("""
                SELECT occurred_at,event_type FROM events INDEXED BY by_kind
                WHERE event_type IN (?,?,?) AND occurred_at>=? AND occurred_at<?
                  AND source_id=? LIMIT ?
            """, (*LOGIN, *bounds, AUTH, LIMIT+1)).fetchall()
            alerts = db.execute("""
                SELECT detected_at,rule FROM alerts INDEXED BY by_detection_time
                WHERE detected_at>=? AND detected_at<? AND version=?
                ORDER BY detected_at DESC,priority DESC,last_at DESC,id LIMIT ?
            """, (*bounds, VERSION, LIMIT+1)).fetchall()
        if max(len(events), len(alerts)) > LIMIT:
            raise OverflowError
        totals = Counter()
        buckets = [0]*12
        selected = []
        for raw, code in sorted(events, reverse=True):
            at = instant(raw)
            totals[code] += 1
            buckets[(at-start)//(timedelta(hours=hours)/12)] += 1
            if kind in ("all", code):
                selected.append((at.strftime("%d.%m · %H:%M:%S"), code))
        notices = []
        for raw, rule in alerts:
            if rule not in RULES:
                raise ValueError
            notices.append((instant(raw).strftime("%d.%m · %H:%M:%S"), TITLES[rule], RULES[rule][1]))
        chart = [(start + i*timedelta(hours=hours)/12, n, round(100*n/max(1, *buckets)))
                 for i, n in enumerate(buckets)]
        report = {"from_utc": bounds[0], "to_utc_exclusive": bounds[1],
                  "logins": {k: totals[k] for k in LOGIN}, "alerts": len(alerts),
                  "by_rule": {k: sum(rule == k for _, rule in alerts) for k in RULES},
                  "event_filter": kind, "matching_events": len(selected)}
        return dict(report=report, hours=hours, kind=kind, chart=chart, count=len(events),
                    events=page(selected, events_page), alerts=page(notices, alerts_page),
                    now=now.strftime("%d.%m.%Y · %H:%M"), benchmark=benchmark())
