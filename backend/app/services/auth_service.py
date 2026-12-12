from datetime import UTC, datetime
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from app.services.db import DatabaseBackend, DatabaseIntegrityError


class DuplicateEmailError(Exception):
    """Raised when registering an email address that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when email or password verification fails."""


class AuthService:
    """SQLite/PostgreSQL-backed user registration and authentication service."""

    def __init__(
        self,
        db_path: str | None = None,
        database_url: str | None = None,
    ) -> None:
        self.db = DatabaseBackend(db_path=db_path, database_url=database_url)
        self.db_path = self.db.db_path
        self.dialect = self.db.dialect
        self._init_db()

    def _init_db(self) -> None:
        pk_def = (
            "SERIAL PRIMARY KEY"
            if self.dialect == "postgresql"
            else "INTEGER PRIMARY KEY AUTOINCREMENT"
        )
        with self.db.connect() as conn:
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS users (
                    id {pk_def},
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _to_public_user(row: Any) -> dict:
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
        created_at = datetime.now(UTC).isoformat()

        try:
            with self.db.connect() as conn:
                row = conn.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    RETURNING id, full_name, email, created_at
                    """,
                    (full_name.strip(), normalized_email, password_hash, created_at),
                ).fetchone()
                conn.commit()
                return self._to_public_user(row)
        except DatabaseIntegrityError as exc:
            raise DuplicateEmailError(
                "An account with this email address already exists."
            ) from exc

    def authenticate_user(self, email: str, password: str) -> dict:
        """Verify email and password and return public user data."""
        normalized_email = email.strip().lower()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, password_hash, created_at FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()

        if row is None or not check_password_hash(row["password_hash"], password):
            raise InvalidCredentialsError("Invalid email or password.")

        return self._to_public_user(row)

    def get_user_by_id(self, user_id: int) -> dict | None:
        """Return safe public user data for an authenticated session."""
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return self._to_public_user(row) if row is not None else None

    def get_user_by_email(self, email: str) -> dict | None:
        """Return safe public user data for a given email address, if registered."""
        normalized_email = email.strip().lower()
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()
        return self._to_public_user(row) if row is not None else None

    def update_profile(self, user_id: int, full_name: str, email: str) -> dict:
        """Update user's full name and email address."""
        normalized_email = email.strip().lower()
        try:
            with self.db.connect() as conn:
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
        except DatabaseIntegrityError as exc:
            raise DuplicateEmailError(
                "An account with this email address already exists."
            ) from exc

    def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> None:
        """Verify current password and update password hash."""
        with self.db.connect() as conn:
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
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if row is None or not check_password_hash(row["password_hash"], password):
                raise InvalidCredentialsError("Password is incorrect.")

            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
