import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - optional when psycopg is not installed
    psycopg = None
    dict_row = None


class DatabaseIntegrityError(Exception):
    """Unified integrity error across SQLite and PostgreSQL backends."""


def normalize_database_url(database_url: str) -> str:
    """Normalize Render-style postgres:// URLs to postgresql:// for psycopg."""
    cleaned = (database_url or "").strip()
    if cleaned.startswith("postgres://"):
        return "postgresql://" + cleaned[len("postgres://") :]
    return cleaned


class _DBSession:
    """Thin unified cursor/connection wrapper over sqlite3 and psycopg."""

    def __init__(self, conn: Any, dialect: str) -> None:
        self._conn = conn
        self.dialect = dialect

    def _adapt_sql(self, sql: str) -> str:
        if self.dialect == "postgresql":
            return sql.replace("?", "%s")
        return sql

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        adapted = self._adapt_sql(sql)
        try:
            return self._conn.execute(adapted, params)
        except sqlite3.IntegrityError as exc:
            raise DatabaseIntegrityError(str(exc)) from exc
        except Exception as exc:
            if psycopg is not None and isinstance(exc, psycopg.IntegrityError):
                raise DatabaseIntegrityError(str(exc)) from exc
            raise

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()


class DatabaseBackend:
    """Environment-driven database backend supporting SQLite and PostgreSQL."""

    def __init__(
        self,
        db_path: str | None = None,
        database_url: str | None = None,
    ) -> None:
        normalized_url = normalize_database_url(database_url or "")
        if normalized_url:
            if psycopg is None:
                raise RuntimeError(
                    "psycopg is required when DATABASE_URL is configured."
                )
            self.dialect = "postgresql"
            self.database_url = normalized_url
            self.db_path = None
        else:
            self.dialect = "sqlite"
            self.database_url = None
            self.db_path = db_path or "data/briefready.db"
            if self.db_path != ":memory:":
                Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[_DBSession]:
        if self.dialect == "postgresql":
            assert psycopg is not None and dict_row is not None
            conn = psycopg.connect(self.database_url, row_factory=dict_row)
            try:
                yield _DBSession(conn, "postgresql")
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            assert self.db_path is not None
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            try:
                yield _DBSession(conn, "sqlite")
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
