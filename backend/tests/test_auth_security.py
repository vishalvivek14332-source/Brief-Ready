import pytest

from app import create_app
from tests.conftest import CsrfTestClient


def _make_rate_limited_app(
    tmp_path,
    login_limit="2 per minute",
    signup_limit="2 per minute",
    password_limit="2 per minute",
):
    return create_app(
        ratelimit_enabled=True,
        auth_login_rate_limit=login_limit,
        auth_signup_rate_limit=signup_limit,
        auth_password_rate_limit=password_limit,
        ratelimit_storage_uri="memory://",
        auth_required=True,
        auth_db_path=str(tmp_path / "sec_test.db"),
        flask_env="development",
        secret_key="dev-test-secret-key-for-isolated-tests",
    )


def test_login_rate_limit_enforced_and_normal_requests_succeed(tmp_path):
    app = _make_rate_limited_app(tmp_path, login_limit="2 per minute")
    client = app.test_client()

    # Create a valid user first (signup has its own limit)
    signup_resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Rate Test User",
            "email": "ratelimit@example.com",
            "password": "StrongPass123!",
            "accept_terms": True,
        },
    )
    assert signup_resp.status_code == 201
    client.post("/api/auth/logout")

    # 1st failed attempt -> 401 (below limit)
    r1 = client.post(
        "/api/auth/login",
        json={"email": "ratelimit@example.com", "password": "WrongPassword1!"},
    )
    assert r1.status_code == 401

    # 2nd attempt (valid login) -> 200 (still within 2 per minute)
    r2 = client.post(
        "/api/auth/login",
        json={
            "email": "ratelimit@example.com",
            "password": "StrongPass123!",
            "remember_me": True,
        },
    )
    assert r2.status_code == 200

    # 3rd attempt -> 429 Too Many Attempts
    r3 = client.post(
        "/api/auth/login",
        json={"email": "ratelimit@example.com", "password": "WrongPassword1!"},
    )
    assert r3.status_code == 429
    data = r3.get_json()
    assert data["error"] == "Too many attempts"
    assert "authentication attempts" in data["message"].lower()


def test_signup_rate_limit_enforced(tmp_path):
    app = _make_rate_limited_app(tmp_path, signup_limit="2 per minute")
    client = app.test_client()

    for idx in range(2):
        resp = client.post(
            "/api/auth/signup",
            json={
                "full_name": f"User {idx}",
                "email": f"signup_{idx}@example.com",
                "password": "StrongPass123!",
                "accept_terms": True,
            },
        )
        assert resp.status_code == 201

    # 3rd signup -> 429
    resp3 = client.post(
        "/api/auth/signup",
        json={
            "full_name": "User 2",
            "email": "signup_2@example.com",
            "password": "StrongPass123!",
            "accept_terms": True,
        },
    )
    assert resp3.status_code == 429
    assert resp3.get_json()["error"] == "Too many attempts"


def test_change_password_rate_limit_enforced(tmp_path):
    app = _make_rate_limited_app(tmp_path, password_limit="2 per minute")
    client = CsrfTestClient(app)

    client.post(
        "/api/auth/signup",
        json={
            "full_name": "PW Limit User",
            "email": "pwlimit@example.com",
            "password": "StrongPass123!",
            "accept_terms": True,
        },
    )

    # 1st attempt (wrong current password) -> 401
    r1 = client.post(
        "/api/auth/password",
        json={"current_password": "WrongPass1!", "new_password": "NewStrongPass1!"},
    )
    assert r1.status_code == 401

    # 2nd attempt (valid change) -> 200
    r2 = client.post(
        "/api/auth/password",
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass1!"},
    )
    assert r2.status_code == 200

    # 3rd attempt -> 429
    r3 = client.post(
        "/api/auth/password",
        json={"current_password": "NewStrongPass1!", "new_password": "AnotherPass1!"},
    )
    assert r3.status_code == 429
    assert r3.get_json()["error"] == "Too many attempts"


def test_production_rejects_missing_or_weak_secret(tmp_path):
    db_file = str(tmp_path / "prod_fail.db")

    for bad_secret in [
        "",
        "briefready-local-dev-secret-change-in-prod",
        "change-this-to-a-long-random-secret-key",
        "too-short-secret",
    ]:
        with pytest.raises(RuntimeError, match="FLASK_SECRET_KEY"):
            create_app(
                ratelimit_enabled=False,
                auth_db_path=db_file,
                flask_env="production",
                secret_key=bad_secret,
            )


def test_production_accepts_strong_secret_and_enables_secure_cookie(tmp_path):
    db_file = str(tmp_path / "prod_ok.db")
    strong_secret = "a9f8d7c6b5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6"
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=db_file,
        flask_env="production",
        secret_key=strong_secret,
    )
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_development_works_with_empty_secret_and_non_secure_cookie(tmp_path):
    db_file = str(tmp_path / "dev_ok.db")
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=db_file,
        flask_env="development",
        secret_key="",
    )
    assert app.config["SESSION_COOKIE_SECURE"] is False
    assert isinstance(app.secret_key, str) and len(app.secret_key) >= 32

    client = app.test_client()
    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Dev User",
            "email": "devuser@example.com",
            "password": "StrongPass123!",
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
