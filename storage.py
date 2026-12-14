"""Local-only lab files. Never widen permissions on existing storage."""
import os
import sqlite3
from pathlib import Path


def private_dir(path):
    path = Path(path)
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.is_symlink() or (os.name == "posix" and
                             (path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077)):
        raise PermissionError("Use a private laboratory directory")


def private_file(path, *, existing=False):
    private_dir(path.parent)
    if path.is_symlink():
        raise PermissionError("Unexpected symbolic link")
    flags = os.O_RDONLY if existing else os.O_CREAT | os.O_RDWR
    fd = os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        info = os.fstat(fd)
        if info.st_nlink != 1 or (os.name == "posix" and
                                  (info.st_uid != os.getuid() or info.st_mode & 0o077)):
            raise PermissionError("Use a private laboratory file")
    finally:
        os.close(fd)


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA foreign_keys=ON")
    return db
