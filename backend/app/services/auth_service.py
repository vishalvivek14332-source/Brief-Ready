import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash


class DuplicateEmailError(Exception):
    """Raised when registering an email address that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when email or password verification fails."""


class AuthService:
    """SQLite-backed user registration and authentication service."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _to_public_user(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "created_at": row["created_at"],
        }

    def register_user(self, full_name: str, email: str, password: str) -> dict:
        """Create a new user with a securely hashed password."""
        normalized_email = email.strip().lower()
        password_hash = generate_password_hash(password)
        created_at = datetime.now(timezone.utc).isoformat()

        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (full_name.strip(), normalized_email, password_hash, created_at),
                )
                conn.commit()
                user_id = cursor.lastrowid
                row = conn.execute(
                    "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
                    (user_id,),
                ).fetchone()
                return self._to_public_user(row)
        except sqlite3.IntegrityError as exc:
            raise DuplicateEmailError(
                "An account with this email address already exists."
            ) from exc

    def authenticate_user(self, email: str, password: str) -> dict:
        """Verify email and password and return public user data."""
        normalized_email = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, password_hash, created_at FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()

        if row is None or not check_password_hash(row["password_hash"], password):
            raise InvalidCredentialsError("Invalid email or password.")

        return self._to_public_user(row)

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        """Return safe public user data for an authenticated session."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return self._to_public_user(row) if row is not None else None

    def update_profile(self, user_id: int, full_name: str, email: str) -> dict:
        """Update user's full name and email address."""
        normalized_email = email.strip().lower()
        try:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
                    (full_name.strip(), normalized_email, user_id),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
                    (user_id,),
                ).fetchone()
                if row is None:
                    raise InvalidCredentialsError("User account not found.")
                return self._to_public_user(row)
        except sqlite3.IntegrityError as exc:
            raise DuplicateEmailError(
                "An account with this email address already exists."
            ) from exc

    def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> None:
        """Verify current password and update password hash."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if row is None or not check_password_hash(
                row["password_hash"], current_password
            ):
                raise InvalidCredentialsError("Current password is incorrect.")

            new_hash = generate_password_hash(new_password)
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (new_hash, user_id),
            )
            conn.commit()

    def delete_account(self, user_id: int, password: str) -> None:
        """Verify password and permanently delete the user account."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if row is None or not check_password_hash(row["password_hash"], password):
                raise InvalidCredentialsError("Password is incorrect.")

            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
