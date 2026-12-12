import json

from app import create_app

from tests.conftest import CsrfTestClient
from tests.test_api import MockGeminiClient
from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload


def _auth_app(tmp_path):
    db_file = str(tmp_path / "test_auth.db")
    return create_app(
        gemini_client=MockGeminiClient(response=json.dumps(_valid_payload())),
        ratelimit_enabled=False,
        auth_required=True,
        auth_db_path=db_file,
    )


def test_signup_valid_and_session_persists(tmp_path):
    app = _auth_app(tmp_path)
    client = CsrfTestClient(app)

    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Vishal Vivek",
            "email": "Vishal@Example.com",
            "password": "Password123",
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
    user = resp.get_json()["user"]
    assert user["full_name"] == "Vishal Vivek"
    assert user["email"] == "vishal@example.com"
    assert "password_hash" not in user

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.get_json()["authenticated"] is True


def test_signup_invalid_inputs_return_400(tmp_path):
    app = _auth_app(tmp_path)
    client = CsrfTestClient(app)

    bad_cases = [
        {"full_name": "A", "email": "ok@example.com", "password": "Password1", "accept_terms": True},
        {"full_name": "Valid User", "email": "not-an-email", "password": "Password1", "accept_terms": True},
        {"full_name": "Valid User", "email": "ok@example.com", "password": "short", "accept_terms": True},
        {"full_name": "Valid User", "email": "ok@example.com", "password": "onlyletters", "accept_terms": True},
        {"full_name": "Valid User", "email": "ok@example.com", "password": "Password1", "accept_terms": False},
    ]
    for payload in bad_cases:
        resp = client.post("/api/auth/signup", json=payload)
        assert resp.status_code == 400


def test_signup_duplicate_email_returns_409(tmp_path):
    app = _auth_app(tmp_path)
    client = CsrfTestClient(app)

    payload = {
        "full_name": "First User",
        "email": "dup@example.com",
        "password": "Password123",
        "accept_terms": True,
    }
    assert client.post("/api/auth/signup", json=payload).status_code == 201
    dup_resp = client.post("/api/auth/signup", json=payload)
    assert dup_resp.status_code == 409
    assert dup_resp.get_json()["error"] == "Email already registered"


def test_login_logout_and_protected_analyze_route(tmp_path):
    app = _auth_app(tmp_path)
    client = CsrfTestClient(app)

    # Unauthenticated /api/analyze must return 401
    unauth = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert unauth.status_code == 401

    # Register and then log out
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test User",
            "email": "user@example.com",
            "password": "Password123",
            "accept_terms": True,
        },
    )
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Wrong password -> 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword1"},
    )
    assert bad_login.status_code == 401

    # Correct password -> 200, and /api/analyze succeeds
    good_login = client.post(
        "/api/auth/login",
        json={
            "email": "user@example.com",
            "password": "Password123",
            "remember_me": True,
        },
    )
    assert good_login.status_code == 200
    assert good_login.get_json()["user"]["email"] == "user@example.com"

    protected_ok = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert protected_ok.status_code == 200


def test_profile_update_password_change_and_account_deletion(tmp_path):
    app = _auth_app(tmp_path)
    client = CsrfTestClient(app)

    # Register two users to test duplicate email on profile update
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Other User",
            "email": "other@example.com",
            "password": "Password123",
            "accept_terms": True,
        },
    )
    client.post("/api/auth/logout")

    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Primary User",
            "email": "primary@example.com",
            "password": "Password123",
            "accept_terms": True,
        },
    )

    # Duplicate email update -> 409
    dup_resp = client.patch(
        "/api/auth/profile",
        json={"full_name": "Primary User", "email": "other@example.com"},
    )
    assert dup_resp.status_code == 409

    # Valid profile update -> 200
    ok_resp = client.patch(
        "/api/auth/profile",
        json={"full_name": "Primary Updated", "email": "updated@example.com"},
    )
    assert ok_resp.status_code == 200
    assert ok_resp.get_json()["user"]["full_name"] == "Primary Updated"

    # Wrong current password -> 401
    bad_pw = client.post(
        "/api/auth/password",
        json={"current_password": "WrongPassword1", "new_password": "NewPassword123"},
    )
    assert bad_pw.status_code == 401

    # Valid password change -> 200, then login with new password succeeds
    ok_pw = client.post(
        "/api/auth/password",
        json={"current_password": "Password123", "new_password": "NewPassword123"},
    )
    assert ok_pw.status_code == 200
    client.post("/api/auth/logout")
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "updated@example.com", "password": "NewPassword123"},
        ).status_code
        == 200
    )

    # Delete account with wrong password -> 401
    bad_del = client.delete("/api/auth/account", json={"password": "WrongPassword1"})
    assert bad_del.status_code == 401

    # Delete account with correct password -> 200 and session cleared
    ok_del = client.delete("/api/auth/account", json={"password": "NewPassword123"})
    assert ok_del.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_gemini_health_endpoint_requires_auth_and_reports_unconfigured(tmp_path):
    db_file = str(tmp_path / "test_health_auth.db")
    app = create_app(
        gemini_client=MockGeminiClient(configured=False),
        ratelimit_enabled=False,
        auth_required=True,
        auth_db_path=db_file,
    )
    client = CsrfTestClient(app)

    # Unauthenticated -> 401
    assert client.post("/api/health/gemini").status_code == 401

    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Health Checker",
            "email": "health@example.com",
            "password": "Password123",
            "accept_terms": True,
        },
    )
    resp = client.post("/api/health/gemini")
    assert resp.status_code == 503
    assert resp.get_json()["connected"] is False
