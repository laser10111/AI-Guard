"""F05 wire contract shared by the exporter and the collector."""
import json
import re
import uuid
from datetime import datetime, timezone

AUTH = "edge-auth-local"
PROXY = "edge-proxy-local"
SOURCES = {AUTH: "edge_auth", PROXY: "edge_proxy"}
FIELDS = {"schema_version", "event_id", "source_id", "source_type", "occurred_at",
          "event_type", "subject_id", "request_id", "attributes"}
RESULTS = {"login_success": "success", "login_failure": "invalid_credentials"}
RECOVERY = {"backup_code_issued": "issued", "backup_code_denied": "denied",
            "password_reset_success": "changed", "password_reset_failure": "invalid",
            "password_reset_throttled": "limited"}
LOGIN = {**RESULTS, "login_throttled": "limited"}
ROUTES = {"/login", "/logout", "/admin", "/", "other"}
METHODS = {"GET", "POST", "OTHER"}
MAX_BODY = 65536
MAX_EVENT = 2048
MAX_BATCH = 100
SPACE = re.compile(r"[ \t\r\n]*")


def require(ok):
    if not ok:
        raise ValueError("Invalid telemetry")


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result))
    return result


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate(event, source):
    require(isinstance(event, dict) and event.keys() == FIELDS)
    require(type(event["schema_version"]) is int and event["schema_version"] in (1, 2))
    require(event["source_id"] == source and event["source_type"] == SOURCES[source])
    for key in ("event_id", "request_id"):
        value = event[key]
        require(isinstance(value, str) and str(uuid.UUID(value)) == value)
    subject = event["subject_id"]
    kind = event["event_type"]
    attrs = event["attributes"]
    require(isinstance(attrs, dict) and isinstance(kind, str))
    if source == AUTH:
        if event["schema_version"] == 1:
            require(kind in RESULTS and attrs == {"result_code": RESULTS[kind]})
            if subject is not None or kind == "login_success":
                require(isinstance(subject, str) and str(uuid.UUID(subject)) == subject)
        else:
            require(isinstance(subject, str) and str(uuid.UUID(subject)) == subject)
            if kind in LOGIN:
                peer = attrs.get("peer_id")
                require(isinstance(peer, str) and str(uuid.UUID(peer)) == peer)
                require(attrs == {"result_code": LOGIN[kind], "peer_id": peer})
            else:
                require(kind in RECOVERY and attrs == {"result_code": RECOVERY[kind]})
    else:
        require(event["schema_version"] == 1)
        require(kind == "http_request" and subject is None)
        require(attrs.keys() == {"method", "route", "status"})
        require(isinstance(attrs["method"], str) and attrs["method"] in METHODS)
        require(isinstance(attrs["route"], str) and attrs["route"] in ROUTES)
        require(type(attrs["status"]) is int and 100 <= attrs["status"] <= 599)
    stamp = event["occurred_at"]
    require(isinstance(stamp, str))
    instant = datetime.fromisoformat(stamp)
    require(instant.tzinfo == timezone.utc and instant.isoformat() == stamp)
    require(len(canonical(event)) <= MAX_EVENT)
    return instant


def decode_batch(body, source):
    """Measure each original JSON element, including whitespace inside objects."""
    require(0 < len(body) <= MAX_BODY)
    text = body.decode("utf-8").strip(" \t\r\n")
    require(text.startswith("[") and text.endswith("]"))
    decoder = json.JSONDecoder(object_pairs_hook=unique)
    pos, events = 1, []
    while True:
        require(len(events) < MAX_BATCH)
        start = SPACE.match(text, pos).end()
        event, end = decoder.raw_decode(text, start)
        require(len(text[start:end].encode()) <= MAX_EVENT)
        instant = validate(event, source)
        events.append((event, instant))
        pos = SPACE.match(text, end).end()
        if pos == len(text)-1:
            return events
        require(text[pos:pos+1] == ",")
        pos += 1
