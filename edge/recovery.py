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
                CREATE TABLE IF NOT EXISTS recovery_budget (
                    at_ns INTEGER NOT NULL, target TEXT NOT NULL
                );
            """)

    @staticmethod
    def recent(db, token):
        if not valid_token(token):
            return None
        row = db.execute("SELECT user_id FROM sessions WHERE token_hash=? AND expires_at>?",
                         (digest(token), int(time.time()) + SESSION_SECONDS - 300)).fetchone()
        return row[0] if row else None

    def issue(self, token):
        with self.store.connect() as db:
            self.store.check_capacity(db)
            user_id = self.recent(db, token)
            if not user_id:
                self.store.emit(db, "backup_code_denied", self.store.pseudonym("recovery", "none"))
                return None
        code = "".join(secrets.choice(ALPHABET) for _ in range(16))
        hashed = HASHER.hash(code)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if self.recent(db, token) != user_id:
                self.store.emit(db, "backup_code_denied", user_id)
                return None
            db.execute("INSERT OR REPLACE INTO backup_codes VALUES (?, ?)", (user_id, hashed))
            self.store.emit(db, "backup_code_issued", user_id)
        return "-".join(code[i:i+4] for i in range(0, 16, 4))

    def reset(self, username, code, new_password):
        try:
            name = normalize_username(username)
        except ValueError:
            name = ""
        clean = code.replace("-", "").replace(" ", "").upper() if (
            code.isascii() and len(code) <= 32) else ""
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.store.check_capacity(db)
            row = db.execute("""SELECT users.id, code_hash FROM users
                                LEFT JOIN backup_codes ON users.id=user_id
                                WHERE username=?""", (name,)).fetchone()
            subject = row["id"] if row else self.store.pseudonym("unknown", name)
            if not 12 <= len(new_password) <= 128 or len(new_password.encode()) > 512:
                self.store.emit(db, "password_reset_failure", subject)
                return 400
            now = time.time_ns()
            db.execute("DELETE FROM recovery_budget WHERE at_ns <= ?",
                       (now - RATE_SECONDS * 1_000_000_000,))
            count, total = db.execute("""SELECT count(*) FILTER (WHERE target=?), count(*)
                                         FROM recovery_budget""", (subject,)).fetchone()
            if count >= 5 or total >= 30:
                self.store.emit(db, "password_reset_throttled", subject)
                return 429
            db.execute("INSERT INTO recovery_budget VALUES (?, ?)", (now, subject))
        stored = row["code_hash"] if row else None
        try:
            verified = HASHER.verify(stored or self.store.dummy_hash, clean)
        except VerificationError:
            verified = False
        hashed = HASHER.hash(new_password) if verified and stored else None
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not hashed or not db.execute(
                "DELETE FROM backup_codes WHERE user_id=? AND code_hash=?", (subject, stored)
            ).rowcount:
                self.store.emit(db, "password_reset_failure", subject)
                return 401
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (hashed, subject))
            self.store.emit(db, "password_reset_success", subject)
        return 200
