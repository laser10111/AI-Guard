"""Single-use backup codes for the isolated, temporary Edge desktop database."""
import secrets
import time

from argon2.exceptions import VerificationError

from edge.store import HASHER, RATE_SECONDS, SESSION_SECONDS, digest, normalize_username, valid_token

ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


class Recovery:
    def __init__(self, store):
        self.store = store
        with store.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS backup_codes (
                    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    code_hash TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS invalidate_backup_code
                AFTER UPDATE OF username, password_hash, role ON users
                BEGIN
                    DELETE FROM backup_codes WHERE user_id = OLD.id;
                END;
                CREATE TABLE IF NOT EXISTS recovery_attempts (at_ns INTEGER NOT NULL);
            """)

    def issue(self, token):
        if not valid_token(token):
            return None
        code = "".join(secrets.choice(ALPHABET) for _ in range(16))
        hashed = HASHER.hash(code)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # Only a recently authenticated session may replace its own code.
            session = db.execute(
                "SELECT user_id FROM sessions WHERE token_hash=? AND expires_at>?",
                (digest(token), int(time.time()) + SESSION_SECONDS - 300)
            ).fetchone()
            if session is None:
                return None
            db.execute("INSERT OR REPLACE INTO backup_codes VALUES (?, ?)",
                       (session["user_id"], hashed))
        return "-".join(code[i:i+4] for i in range(0, 16, 4))

    def reset(self, username, code, new_password):
        if not 12 <= len(new_password) <= 128 or len(new_password.encode()) > 512:
            return 400
        try:
            name = normalize_username(username)
        except ValueError:
            name = ""
        clean = code.replace("-", "").replace(" ", "").upper() if (
            code.isascii() and len(code) <= 32) else ""
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # One desktop instance, with its own budget independent of login attempts.
            now = time.time_ns()
            db.execute("DELETE FROM recovery_attempts WHERE at_ns <= ?",
                       (now - RATE_SECONDS * 1_000_000_000,))
            if db.execute("SELECT COUNT(*) FROM recovery_attempts").fetchone()[0] >= 5:
                return 429
            db.execute("INSERT INTO recovery_attempts VALUES (?)", (now,))
            row = db.execute("""
                SELECT user_id, code_hash FROM backup_codes JOIN users ON users.id=user_id
                WHERE username=?
            """, (name,)).fetchone()
        try:
            HASHER.verify(row["code_hash"] if row else self.store.dummy_hash, clean)
        except VerificationError:
            return 401
        if row is None:
            return 401
        hashed = HASHER.hash(new_password)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # Another reset or rotation during hashing must invalidate this attempt.
            used = db.execute("DELETE FROM backup_codes WHERE user_id=? AND code_hash=?",
                              (row["user_id"], row["code_hash"]))
            if used.rowcount != 1:
                return 401
            # The existing identity trigger revokes every active session atomically.
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (hashed, row["user_id"]))
        return 200
