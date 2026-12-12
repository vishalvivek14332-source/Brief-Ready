from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock

from app import create_app
from app.services.analyses_service import AnalysesService
from app.services.auth_service import AuthService
from app.services.demo_service import DemoService, _build_demo_sample_records
from app.validators import validate_analysis_payload

DEMO_EMAIL = "judge-demo@briefready.test"
DEMO_PASSWORD = "JudgeDemo!Password2026"
DEMO_NAME = "Competition Judge (Demo)"


def _build_demo_app(tmp_path, **kwargs):
    db_path = str(tmp_path / "demo_test.db")
    return create_app(
        auth_db_path=db_path,
        ratelimit_enabled=kwargs.pop("ratelimit_enabled", False),
        demo_account_enabled=kwargs.pop("demo_account_enabled", True),
        demo_account_email=kwargs.pop("demo_account_email", DEMO_EMAIL),
        demo_account_password=kwargs.pop("demo_account_password", DEMO_PASSWORD),
        demo_account_name=kwargs.pop("demo_account_name", DEMO_NAME),
        **kwargs,
    )


def _csrf_headers(client):
    resp = client.get("/api/auth/csrf")
    assert resp.status_code == 200
    return {"X-CSRF-Token": resp.get_json()["csrf_token"]}


def test_demo_sample_payloads_pass_evidence_and_schema_validation():
    samples = _build_demo_sample_records()
    assert len(samples) == 2
    for sample in samples:
        result, errors = validate_analysis_payload(
            sample["analysis"], sample["sourceText"]
        )
        assert errors == []
        assert result is not None
        assert result.project_title.startswith("[Demo Sample]")


def test_demo_provisioning_is_idempotent_and_hashes_password(tmp_path):
    db_path = str(tmp_path / "provision.db")
    app1 = create_app(
        auth_db_path=db_path,
        ratelimit_enabled=False,
        demo_account_enabled=True,
        demo_account_email=DEMO_EMAIL,
        demo_account_password=DEMO_PASSWORD,
    )
    auth_svc = app1.extensions["auth_service"]
    user = auth_svc.get_user_by_email(DEMO_EMAIL)
    assert user is not None

    # Verify password is stored hashed, never plaintext
    with auth_svc.db.connect() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
        ).fetchone()
    assert row is not None
    assert row["password_hash"] != DEMO_PASSWORD
    assert "$" in row["password_hash"]

    # Second startup must not duplicate user or sample records
    app2 = create_app(
        auth_db_path=db_path,
        ratelimit_enabled=False,
        demo_account_enabled=True,
        demo_account_email=DEMO_EMAIL,
        demo_account_password=DEMO_PASSWORD,
    )
    analyses_svc = app2.extensions["analyses_service"]
    records, total = analyses_svc.list_for_user(user["id"])
    assert total == 2
    assert len(records) == 2


def test_demo_provisioning_does_not_overwrite_existing_user_password(tmp_path):
    db_path = str(tmp_path / "collision.db")
    auth_svc = AuthService(db_path=db_path)
    analyses_svc = AnalysesService(db_path=db_path)
    existing = auth_svc.register_user(
        "Real Existing User", DEMO_EMAIL, "RealUserSecret!999"
    )

    demo_svc = DemoService(
        auth_service=auth_svc,
        analyses_service=analyses_svc,
        enabled=True,
        email=DEMO_EMAIL,
        password=DEMO_PASSWORD,
    )
    outcome = demo_svc.ensure_demo_account_and_samples()
    assert outcome["provisioned"] is False
    assert outcome["reason"] == "existing_user_collision"

    # Existing user's original password still works and no demo samples were injected
    authed = auth_svc.authenticate_user(DEMO_EMAIL, "RealUserSecret!999")
    assert authed["id"] == existing["id"]
    _, total = analyses_svc.list_for_user(existing["id"])
    assert total == 0


def test_demo_endpoint_disabled_does_not_expose_credentials(tmp_path):
    app = _build_demo_app(tmp_path, demo_account_enabled=False)
    client = app.test_client()
    resp = client.get("/api/auth/demo")
    assert resp.status_code == 200
    assert resp.get_json() == {"enabled": False}


def test_demo_login_session_sample_history_and_invalid_credentials(tmp_path):
    app = _build_demo_app(tmp_path)
    client = app.test_client()

    # 1. Public demo config endpoint
    demo_resp = client.get("/api/auth/demo")
    assert demo_resp.status_code == 200
    demo_data = demo_resp.get_json()
    assert demo_data["enabled"] is True
    assert demo_data["email"] == DEMO_EMAIL
    assert demo_data["password"] == DEMO_PASSWORD

    # 2. Invalid password for demo account is rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": "WrongPassword!123"},
    )
    assert bad_login.status_code == 401

    # 3. Valid demo login succeeds and sets session
    login_resp = client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD, "remember_me": True},
    )
    assert login_resp.status_code == 200
    login_json = login_resp.get_json()
    assert login_json["user"]["email"] == DEMO_EMAIL
    assert login_json["csrf_token"]

    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["user"]["email"] == DEMO_EMAIL

    # 4. Sample history is visible
    hist_resp = client.get("/api/analyses")
    assert hist_resp.status_code == 200
    hist_json = hist_resp.get_json()
    assert hist_json["total"] == 2
    titles = [r["analysis"]["project_title"] for r in hist_json["analyses"]]
    assert any("Smart Campus Event & Room Booking Portal" in t for t in titles)
    assert any("With Requirement Conflicts" in t for t in titles)

    # 5. Demo account cannot be modified or deleted by a judge
    headers = _csrf_headers(client)
    assert (
        client.patch(
            "/api/auth/profile",
            json={"full_name": "Hacked", "email": DEMO_EMAIL},
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/auth/password",
            json={
                "current_password": DEMO_PASSWORD,
                "new_password": "NewPassword!999",
            },
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            "/api/auth/account",
            json={"password": DEMO_PASSWORD},
            headers=headers,
        ).status_code
        == 403
    )

    # 6. Logout clears session
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_demo_user_data_isolation_and_analysis_creation(tmp_path):
    fake_gemini = MagicMock()
    fake_gemini.model = "gemini-3.5-flash-lite"
    fake_gemini.is_configured.return_value = True
    sample_source = "Build an inventory tracker with CSV export and role-based login."
    fake_gemini.generate_json.return_value = (
        '{"project_title":"Inventory Tracker","project_overview":"Tracks inventory.",'
        '"confirmed_requirements":[{"requirement":"CSV export","evidence":"CSV export",'
        '"category":"functional","explanation":"Requested"}],'
        '"unclear_requirements":[],"contradictions":[],"missing_requirements":[],'
        '"vague_terms":[],"deliverables":[{"item":"CSV exporter","source_requirement":"CSV export"}],'
        '"clarification_questions":[]}'
    )

    app = _build_demo_app(tmp_path, gemini_client=fake_gemini)
    demo_client = app.test_client()
    user_a_client = app.test_client()

    # Regular User A signs up and creates a private analysis
    signup_a = user_a_client.post(
        "/api/auth/signup",
        json={
            "full_name": "Alice Normal",
            "email": "alice@example.com",
            "password": "AlicePassword!123",
            "accept_terms": True,
        },
    )
    assert signup_a.status_code == 201
    a_headers = {"X-CSRF-Token": signup_a.get_json()["csrf_token"]}
    a_create = user_a_client.post(
        "/api/analyses",
        json={
            "sourceText": sample_source,
            "analysisType": "standard",
            "analysis": {"project_title": "Alice Secret Project"},
        },
        headers=a_headers,
    )
    assert a_create.status_code == 201
    alice_record_id = a_create.get_json()["record"]["id"]

    # Demo user logs in and runs a new analysis
    demo_login = demo_client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert demo_login.status_code == 200
    d_headers = {"X-CSRF-Token": demo_login.get_json()["csrf_token"]}

    analyze_resp = demo_client.post(
        "/api/analyze",
        json={"request_text": sample_source, "analysis_type": "standard"},
        headers=d_headers,
    )
    assert analyze_resp.status_code == 200
    save_resp = demo_client.post(
        "/api/analyses",
        json={
            "sourceText": sample_source,
            "analysisType": "standard",
            "analysis": analyze_resp.get_json(),
        },
        headers=d_headers,
    )
    assert save_resp.status_code == 201
    demo_record_id = save_resp.get_json()["record"]["id"]

    # Cross-user isolation checks
    assert demo_client.get(f"/api/analyses/{alice_record_id}").status_code == 404
    assert user_a_client.get(f"/api/analyses/{demo_record_id}").status_code == 404

    demo_list = demo_client.get("/api/analyses").get_json()
    assert demo_list["total"] == 3  # 2 seeded samples + 1 newly created

    # Existing normal user A can still update profile normally
    prof_resp = user_a_client.patch(
        "/api/auth/profile",
        json={"full_name": "Alice Updated", "email": "alice@example.com"},
        headers=a_headers,
    )
    assert prof_resp.status_code == 200


def test_repeated_and_concurrent_demo_logins(tmp_path):
    app = _build_demo_app(tmp_path, ratelimit_enabled=True, auth_login_rate_limit="20 per minute")

    def _login_and_list(_idx: int):
        c = app.test_client()
        r1 = c.post("/api/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        r2 = c.get("/api/analyses")
        return r1.status_code, r2.status_code, r2.get_json().get("total")

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_login_and_list, range(6)))

    for login_code, list_code, total in results:
        assert login_code == 200
        assert list_code == 200
        assert total == 2


def test_cross_process_sample_seeding_is_idempotent(tmp_path):
    db_path = str(tmp_path / "cross_process.db")
    auth_svc1 = AuthService(db_path=db_path)
    analyses_svc1 = AnalysesService(db_path=db_path)
    auth_svc2 = AuthService(db_path=db_path)
    analyses_svc2 = AnalysesService(db_path=db_path)

    demo1 = DemoService(
        auth_service=auth_svc1,
        analyses_service=analyses_svc1,
        enabled=True,
        email=DEMO_EMAIL,
        password=DEMO_PASSWORD,
    )
    demo2 = DemoService(
        auth_service=auth_svc2,
        analyses_service=analyses_svc2,
        enabled=True,
        email=DEMO_EMAIL,
        password=DEMO_PASSWORD,
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(demo1.ensure_demo_account_and_samples)
        f2 = pool.submit(demo2.ensure_demo_account_and_samples)
        r1 = f1.result()
        r2 = f2.result()

    assert r1["provisioned"] is True
    assert r2["provisioned"] is True
    user = auth_svc1.get_user_by_email(DEMO_EMAIL)
    assert user is not None
    _, total = analyses_svc1.list_for_user(user["id"])
    assert total == 2


def test_demo_sample_deletion_protected_while_own_analysis_deletable(tmp_path):
    app = _build_demo_app(tmp_path)
    client = app.test_client()
    login_resp = client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert login_resp.status_code == 200
    headers = {"X-CSRF-Token": login_resp.get_json()["csrf_token"]}

    records = client.get("/api/analyses").get_json()["analyses"]
    sample_id = records[0]["id"]

    # Seeded demo sample cannot be deleted individually or via Clear History
    assert (
        client.delete(f"/api/analyses/{sample_id}", headers=headers).status_code == 403
    )
    assert client.delete("/api/analyses", headers=headers).status_code == 403

    # Judge can still create and delete their own new analysis
    own_resp = client.post(
        "/api/analyses",
        json={
            "sourceText": "Custom judge analysis request with login and export.",
            "analysisType": "standard",
            "analysis": {"project_title": "Judge Custom Project"},
        },
        headers=headers,
    )
    assert own_resp.status_code == 201
    own_id = own_resp.get_json()["record"]["id"]
    assert client.delete(f"/api/analyses/{own_id}", headers=headers).status_code == 200


def test_startup_provisioning_failure_does_not_crash_app(tmp_path, monkeypatch):
    def _boom(_self):
        raise RuntimeError("Simulated transient DB error")

    monkeypatch.setattr(DemoService, "ensure_demo_account_and_samples", _boom)
    app = _build_demo_app(tmp_path)
    client = app.test_client()
    assert client.get("/api/health").status_code == 200
