from unittest.mock import MagicMock

import pytest

from app import create_app
from app.services import db as db_mod
from app.services.analyses_service import AnalysesService
from app.services.auth_service import AuthService
from app.services.db import DatabaseBackend, normalize_database_url


def test_normalize_postgres_scheme():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/dbname")
        == "postgresql://user:pass@host:5432/dbname"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/dbname")
        == "postgresql://user:pass@host:5432/dbname"
    )


def test_postgresql_dialect_sql_adaptation_and_services(monkeypatch):
    executed_sql = []

    class FakeCursor:
        def __init__(self, row=None, rows=None, rowcount=1):
            self._row = row
            self._rows = rows or []
            self.rowcount = rowcount

        def fetchone(self):
            return self._row

        def fetchall(self):
            return self._rows

    class FakePgConn:
        def __init__(self):
            self.committed = 0
            self.rolled_back = 0
            self.closed = False

        def execute(self, sql, params=()):
            executed_sql.append((sql, params))
            if "RETURNING id" in sql:
                return FakeCursor(
                    row={
                        "id": 1,
                        "full_name": "PG User",
                        "email": "pg@example.com",
                        "created_at": "2026-12-06T00:00:00+00:00",
                    }
                )
            if "SELECT COUNT(*)" in sql:
                return FakeCursor(row={"cnt": 0})
            if "SELECT * FROM analyses WHERE id =" in sql:
                return FakeCursor(
                    row={
                        "id": "uuid-1",
                        "created_at": "2026-12-06T00:00:00+00:00",
                        "updated_at": "2026-12-06T00:00:00+00:00",
                        "analysis_type": "standard",
                        "source_text": "We need an online store.",
                        "analysis_json": '{"project_title": "Store"}',
                        "edited_brief_json": None,
                        "deliverables_json": "[]",
                        "question_states_json": "{}",
                    }
                )
            return FakeCursor()

        def commit(self):
            self.committed += 1

        def rollback(self):
            self.rolled_back += 1

        def close(self):
            self.closed = True

    fake_pg = MagicMock()
    fake_pg.IntegrityError = type("FakeIntegrityError", (Exception,), {})
    fake_pg.connect.return_value = FakePgConn()

    monkeypatch.setattr(db_mod, "psycopg", fake_pg)
    monkeypatch.setattr(db_mod, "dict_row", object())

    auth_svc = AuthService(database_url="postgres://u:p@db.internal:5432/briefready")
    assert auth_svc.dialect == "postgresql"
    assert any("SERIAL PRIMARY KEY" in sql for sql, _ in executed_sql)

    user = auth_svc.register_user("PG User", "pg@example.com", "StrongPass123!")
    assert user["id"] == 1
    assert any("%s" in sql and "?" not in sql for sql, _ in executed_sql if "INSERT INTO users" in sql)

    analyses_svc = AnalysesService(database_url="postgres://u:p@db.internal:5432/briefready")
    assert analyses_svc.dialect == "postgresql"
    rec = analyses_svc.create_for_user(1, {"sourceText": "We need an online store.", "analysis": {"project_title": "Store"}})
    assert rec["id"] == "uuid-1"
    assert any("REFERENCES users(id) ON DELETE CASCADE" in sql for sql, _ in executed_sql)


def test_production_cross_origin_cookie_and_security_headers(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "prod_headers.db"),
        flask_env="production",
        secret_key="a9f8d7c6b5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6",
        session_cookie_samesite="None",
    )
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "None"
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True

    client = app.test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["database_backend"] == "sqlite"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "max-age=31536000" in resp.headers.get("Strict-Transport-Security", "")


def test_production_refuses_ephemeral_sqlite_without_database_url():
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app(
            ratelimit_enabled=False,
            flask_env="production",
            database_url="",
            secret_key="a9f8d7c6b5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6",
        )
