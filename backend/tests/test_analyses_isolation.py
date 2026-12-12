import pytest
from app import create_app

from tests.conftest import CsrfTestClient


def _sample_analysis(title="Bakery App"):
    return {
        "project_title": title,
        "project_overview": "Ordering website for a bakery.",
        "confirmed_requirements": [
            {
                "requirement": "Online pickup ordering",
                "evidence": "online pickup ordering",
                "category": "functional",
                "reason": "Explicitly requested.",
            }
        ],
        "unclear_requirements": [],
        "missing_requirements": [],
        "vague_language_warnings": [],
        "deliverables": [
            {
                "item": "Pickup ordering portal",
                "source_requirement": "Online pickup ordering",
            }
        ],
        "clarification_questions": [
            {
                "question": "What are the store pickup hours?",
                "priority": "high",
                "related_to": "Pickup hours",
                "reason": "Needed for slot scheduling.",
            }
        ],
        "project_brief": {
            "project_overview": "Ordering website for a bakery.",
            "confirmed_objectives": ["Online pickup ordering"],
            "target_users": "Bakery customers",
            "confirmed_functional_requirements": ["Online pickup ordering"],
            "confirmed_non_functional_requirements": ["To be confirmed"],
            "scope_and_deliverables": ["Pickup ordering portal"],
            "unclear_details": [],
            "missing_information": [],
            "assumptions_requiring_confirmation": ["What are the store pickup hours?"],
        },
    }


@pytest.fixture
def isolated_app(tmp_path):
    db_file = tmp_path / "isolation_test.db"
    app = create_app(
        ratelimit_enabled=False,
        auth_required=True,
        auth_db_path=str(db_file),
    )
    app.config["TESTING"] = True
    return app


def _signup(client, name, email, password="StrongPass123!"):
    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": name,
            "email": email,
            "password": password,
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
    return resp.get_json()["user"]


def _login(client, email, password="StrongPass123!"):
    resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": password, "remember_me": True},
    )
    assert resp.status_code == 200
    return resp.get_json()["user"]


def test_unauthenticated_analyses_endpoints_rejected(isolated_app):
    client = isolated_app.test_client()
    assert client.get("/api/analyses").status_code == 401
    assert client.post("/api/analyses", json={"sourceText": "hi", "analysis": {}}).status_code == 401
    assert client.get("/api/analyses/some-id").status_code == 401
    assert client.patch("/api/analyses/some-id", json={"editedBrief": {}}).status_code == 401
    assert client.delete("/api/analyses/some-id").status_code == 401
    assert client.delete("/api/analyses").status_code == 401


def test_strict_user_isolation_across_crud_and_relogin(isolated_app):
    client_a = CsrfTestClient(isolated_app)
    client_b = CsrfTestClient(isolated_app)

    _signup(client_a, "User A", "usera@example.com")
    _signup(client_b, "User B", "userb@example.com")

    # 1. User A creates an analysis
    create_resp = client_a.post(
        "/api/analyses",
        json={
            "analysisType": "standard",
            "sourceText": "We need online pickup ordering for our bakery.",
            "analysis": _sample_analysis("Shared Title"),
        },
    )
    assert create_resp.status_code == 201
    rec_a = create_resp.get_json()["record"]
    rec_a_id = rec_a["id"]

    # 2. User B cannot see User A's analysis in list
    list_b = client_b.get("/api/analyses")
    assert list_b.status_code == 200
    assert list_b.get_json()["analyses"] == []
    assert list_b.get_json()["total"] == 0

    # 3. User B cannot retrieve User A's analysis by ID
    assert client_b.get(f"/api/analyses/{rec_a_id}").status_code == 404

    # 4. User B cannot update User A's analysis
    patch_b = client_b.patch(
        f"/api/analyses/{rec_a_id}",
        json={"editedBrief": {"project_overview": "Tampered by B"}},
    )
    assert patch_b.status_code == 404

    # 5. User B cannot delete User A's analysis (single or bulk)
    assert client_b.delete(f"/api/analyses/{rec_a_id}").status_code == 404
    bulk_del_b = client_b.delete("/api/analyses")
    assert bulk_del_b.status_code == 200
    assert bulk_del_b.get_json()["deleted_count"] == 0

    # 6. User B creates an analysis with the exact same title — no mixing
    create_b = client_b.post(
        "/api/analyses",
        json={
            "analysisType": "standard",
            "sourceText": "User B's own bakery request.",
            "analysis": _sample_analysis("Shared Title"),
        },
    )
    assert create_b.status_code == 201
    rec_b = create_b.get_json()["record"]
    assert rec_b["id"] != rec_a_id

    # 7. User A updates brief, deliverables, and question states
    patch_a = client_a.patch(
        f"/api/analyses/{rec_a_id}",
        json={
            "editedBrief": {"project_overview": "User A edited overview"},
            "deliverables": [{"id": "del-0", "item": "Pickup ordering portal", "status": "completed"}],
            "questionStates": {"0": {"status": "answered", "answerText": "8am - 6pm"}},
        },
    )
    assert patch_a.status_code == 200

    # 8. User A logs out and logs back in — still retrieves own intact edits
    client_a.post("/api/auth/logout")
    assert client_a.get("/api/analyses").status_code == 401
    _login(client_a, "usera@example.com")

    list_a = client_a.get("/api/analyses").get_json()
    assert list_a["total"] == 1
    assert len(list_a["analyses"]) == 1
    loaded_a = list_a["analyses"][0]
    assert loaded_a["id"] == rec_a_id
    assert loaded_a["editedBrief"]["project_overview"] == "User A edited overview"
    assert loaded_a["deliverables"][0]["status"] == "completed"
    assert loaded_a["questionStates"]["0"]["answerText"] == "8am - 6pm"


def test_pagination_and_account_deletion_cascade(isolated_app):
    client = CsrfTestClient(isolated_app)
    _signup(client, "Paged User", "paged@example.com")

    for i in range(4):
        resp = client.post(
            "/api/analyses",
            json={
                "sourceText": f"Request {i} with sufficient length.",
                "analysis": _sample_analysis(f"Project {i}"),
            },
        )
        assert resp.status_code == 201

    page1 = client.get("/api/analyses?limit=2&offset=0").get_json()
    page2 = client.get("/api/analyses?limit=2&offset=2").get_json()
    assert page1["total"] == 4
    assert len(page1["analyses"]) == 2
    assert len(page2["analyses"]) == 2
    ids1 = {r["id"] for r in page1["analyses"]}
    ids2 = {r["id"] for r in page2["analyses"]}
    assert ids1.isdisjoint(ids2)

    # Delete account cascades analyses
    del_resp = client.delete("/api/auth/account", json={"password": "StrongPass123!"})
    assert del_resp.status_code == 200
    assert client.get("/api/analyses").status_code == 401
