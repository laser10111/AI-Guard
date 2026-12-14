"""Small, transparent repository checks; not a replacement for a full secret scanner."""

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = shutil.which("git")
IGNORE_CASES = (
    ".env", ".env.local", "edge/.env.test", ".venv/pyvenv.cfg", "private.key",
    "cert.pem", "client.p12", "client.pfx", "edge/users.db", "edge/users.db-wal",
    "edge/users.db-shm", "edge/users.sqlite-journal", "edge/users.sqlite3-wal",
    "edge/users.sqlite3-shm", "edge/users.sqlite3-journal", "runtime/events.jsonl",
    "secrets/token.txt", "edge/server.log", "model.pkl", "model.joblib",
)
PUBLIC_CASES = (".env.example", "requirements.txt", "requirements-dev.txt",
                "docs/evidence/stage-01/metrics.json", "poc/isolation_forest.py")
PATTERNS = {
    "service-token": re.compile(
        rb"""(?i)(?:["']edge-(?:auth|proxy)-local["']\s*:\s*["']|\bBearer\s+)[a-f0-9]{64}\b"""
    ),
    "private-key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github-token": re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "aws-key-id": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "literal-credential": re.compile(
        rb'''(?i)\b(?:password|api_key|secret_key|access_token)\s*=\s*["'][^"'\r\n]{12,}["']'''
    ),
}


def git(*args):
    if GIT is None:
        raise RuntimeError("Git is required for repository checks")
    # Executable is resolved; arguments are fixed commands or repository object IDs.
    return subprocess.run([GIT, *args], cwd=ROOT, capture_output=True,
                          check=False)  # nosec B603


def main():
    failures = []
    for path in IGNORE_CASES:
        result = git("check-ignore", "--no-index", "--quiet", "--", path)
        if result.returncode != 0:
            failures.append(f"not ignored: {path}")
    for path in PUBLIC_CASES:
        result = git("check-ignore", "--no-index", "--quiet", "--", path)
        if result.returncode != 1:
            failures.append(f"public file ignored or git error: {path}")
    result = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    if result.returncode:
        raise RuntimeError("Could not enumerate repository files")
    files = sorted(set(result.stdout.decode("utf-8").split("\0")) - {""})
    for name in files:
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            failures.append(f"missing or symbolic-link candidate: {name}")
            continue
        data = path.read_bytes()
        if name.endswith((".md", ".py", ".yml", ".toml", ".txt")):
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                failures.append(f"invalid UTF-8: {name}")
        if Path(name).suffix.lower() in {".pdf", ".db", ".sqlite", ".sqlite3", ".pkl",
                                         ".joblib", ".pem", ".key"}:
            failures.append(f"unexpected binary or sensitive candidate: {name}")
        for rule, pattern in PATTERNS.items():
            if pattern.search(data):
                failures.append(f"possible credential ({rule}): {name}")
    # Inspect historical blobs too. Report locations only, never matched secret values.
    result = git("rev-list", "--objects", "--all")
    if result.returncode:
        raise RuntimeError("Could not enumerate history")
    scanned = 0
    for line in result.stdout.decode("utf-8").splitlines():
        oid, _, name = line.partition(" ")
        if not name or not re.fullmatch(r"[a-f0-9]{40}", oid):
            continue
        kind = git("cat-file", "-t", oid)
        if kind.returncode or kind.stdout.strip() != b"blob":
            continue
        content = git("cat-file", "blob", oid)
        if content.returncode:
            raise RuntimeError("Could not read historical blob")
        scanned += 1
        for rule, pattern in PATTERNS.items():
            if pattern.search(content.stdout):
                failures.append(f"possible historical credential ({rule}): {name} at {oid}")
    print(f"Checked {len(IGNORE_CASES)} private and {len(PUBLIC_CASES)} public paths, "
          f"{len(files)} candidate files and {scanned} historical blobs.")
    print("Credential patterns are limited; manual review is also required.")
    for failure in failures:
        print("FAIL:", failure)
    if failures:
        raise SystemExit(1)
    print("PASS: repository hygiene checks")


if __name__ == "__main__":
    main()
