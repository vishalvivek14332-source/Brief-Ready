import json

import pytest

from app import create_app
from tests.test_api import MockGeminiClient
from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload


@pytest.fixture
def csrf_app(tmp_path):
    app = create_app(
        gemini_client=MockGeminiClient(response=json.dumps(_valid_payload())),
        ratelimit_enabled=True,
        auth_login_rate_limit="3 per minute",
        auth_required=True,
        auth_db_path=str(tmp_path / "csrf_test.db"),
    )
    app.config["TESTING"] = True
    return app


def _signup(client, email, name="CSRF User"):
    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPass123!",
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
    return resp.get_json()["csrf_token"]


def test_csrf_missing_and_invalid_tokens_rejected_with_403(csrf_app):
    client = csrf_app.test_client()
    token = _signup(client, "csrf1@example.com")

    # 1. Missing CSRF token on POST /api/analyze -> 403
    no_tok = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert no_tok.status_code == 403
    assert no_tok.get_json()["error"] == "CSRF validation failed"

    # 2. Invalid CSRF token -> 403
    bad_tok = client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST},
        headers={"X-CSRF-Token": "invalid-token-value"},
    )
    assert bad_tok.status_code == 403
    assert bad_tok.get_json()["error"] == "CSRF validation failed"

    # 3. Valid CSRF token -> 200
    ok_tok = client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST},
        headers={"X-CSRF-Token": token},
    )
    assert ok_tok.status_code == 200


def test_get_requests_work_without_csrf_header(csrf_app):
    client = csrf_app.test_client()
    _signup(client, "csrf_get@example.com")

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert client.get("/api/analyses").status_code == 200
    csrf_resp = client.get("/api/auth/csrf")
    assert csrf_resp.status_code == 200
    assert csrf_resp.headers.get("Cache-Control") == "no-store"
    assert len(csrf_resp.get_json()["csrf_token"]) >= 20


def test_analyses_crud_requires_valid_csrf_and_preserves_data(csrf_app):
    client = csrf_app.test_client()
    token = _signup(client, "csrf_crud@example.com")
    analysis_data = _valid_payload()

    # Create without token -> 403 and nothing persisted
    no_tok_create = client.post(
        "/api/analyses",
        json={"sourceText": CLEAR_CLIENT_REQUEST, "analysis": analysis_data},
    )
    assert no_tok_create.status_code == 403
    assert client.get("/api/analyses").get_json()["total"] == 0

    # Create with valid token -> 201
    ok_create = client.post(
        "/api/analyses",
        json={"sourceText": CLEAR_CLIENT_REQUEST, "analysis": analysis_data},
        headers={"X-CSRF-Token": token},
    )
    assert ok_create.status_code == 201
    rec_id = ok_create.get_json()["record"]["id"]

    # Update without token -> 403 and data unchanged
    no_tok_patch = client.patch(
        f"/api/analyses/{rec_id}",
        json={"editedBrief": {"project_overview": "Should not save"}},
    )
    assert no_tok_patch.status_code == 403
    current_rec = client.get(f"/api/analyses/{rec_id}").get_json()["record"]
    assert current_rec["editedBrief"] is None

    # Delete single without token -> 403 and record still exists
    no_tok_del = client.delete(f"/api/analyses/{rec_id}")
    assert no_tok_del.status_code == 403
    assert client.get(f"/api/analyses/{rec_id}").status_code == 200

    # Bulk delete without token -> 403 and record still exists
    assert client.delete("/api/analyses").status_code == 403
    assert client.get("/api/analyses").get_json()["total"] == 1

    # Delete with valid token -> 200
    ok_del = client.delete(
        f"/api/analyses/{rec_id}",
        headers={"X-CSRF-Token": token},
    )
    assert ok_del.status_code == 200
    assert client.get("/api/analyses").get_json()["total"] == 0


def test_logout_rotation_and_cross_session_csrf_rejection(csrf_app):
    client_a = csrf_app.test_client()
    client_b = csrf_app.test_client()

    token_a = _signup(client_a, "csrf_a@example.com", "User A")
    token_b = _signup(client_b, "csrf_b@example.com", "User B")
    assert token_a != token_b

    # Session B cannot reuse Session A's CSRF token
    cross_session = client_b.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST},
        headers={"X-CSRF-Token": token_a},
    )
    assert cross_session.status_code == 403

    # Cross-user data isolation still holds even with valid Session B CSRF token
    rec_a = client_a.post(
        "/api/analyses",
        json={"sourceText": CLEAR_CLIENT_REQUEST, "analysis": _valid_payload()},
        headers={"X-CSRF-Token": token_a},
    ).get_json()["record"]["id"]
    assert (
        client_b.patch(
            f"/api/analyses/{rec_a}",
            json={"editedBrief": {"project_overview": "Hacked"}},
            headers={"X-CSRF-Token": token_b},
        ).status_code
        == 404
    )

    # Logout without CSRF -> 403; with CSRF -> 200 and rotates token on next login
    assert client_a.post("/api/auth/logout").status_code == 403
    assert client_a.post("/api/auth/logout", headers={"X-CSRF-Token": token_a}).status_code == 200

    login_resp = client_a.post(
        "/api/auth/login",
        json={"email": "csrf_a@example.com", "password": "StrongPass123!"},
    )
    assert login_resp.status_code == 200
    new_token_a = login_resp.get_json()["csrf_token"]
    assert new_token_a != token_a

    # Old token_a is invalidated after logout/login
    assert (
        client_a.post(
            "/api/analyze",
            json={"request_text": CLEAR_CLIENT_REQUEST},
            headers={"X-CSRF-Token": token_a},
        ).status_code
        == 403
    )
    assert (
        client_a.post(
            "/api/analyze",
            json={"request_text": CLEAR_CLIENT_REQUEST},
            headers={"X-CSRF-Token": new_token_a},
        ).status_code
        == 200
    )


def test_auth_rate_limits_still_enforced_with_csrf(csrf_app):
    client = csrf_app.test_client()
    _signup(client, "csrf_rate@example.com")

    for _ in range(3):
        r = client.post(
            "/api/auth/login",
            json={"email": "csrf_rate@example.com", "password": "WrongPassword1!"},
        )
        assert r.status_code == 401

    r4 = client.post(
        "/api/auth/login",
        json={"email": "csrf_rate@example.com", "password": "WrongPassword1!"},
    )
    assert r4.status_code == 429
    assert r4.get_json()["error"] == "Too many attempts"
