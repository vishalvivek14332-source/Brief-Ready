import json

import pytest
from app import create_app
from app.services import AnalysisService
from app.validators import validate_analysis_payload

CONFLICT_SOURCE = (
    "We need a mobile application for iOS and Android, and the application must work "
    "exclusively through desktop browsers. "
    "We need delivery within two weeks, although the backend requires a six-week development process. "
    "Also, the system must work 100% offline with zero internet, yet require continuous cloud synchronization."
)


def _conflict_payload():
    return {
        "project_title": "Field Operations App",
        "project_overview": "Field operations system with unresolved platform, timeline, and sync conflicts.",
        "confirmed_requirements": [],
        "unclear_requirements": [
            {
                "requirement": "Platform exclusivity conflict",
                "evidence": "mobile application for iOS and Android",
                "ambiguity": "Requests both mobile app and desktop-browser-only access.",
                "clarification_needed": "Confirm target platforms.",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {"requirement": "Mobile app", "evidence": "mobile application for iOS and Android"},
                    {"requirement": "Desktop browser only", "evidence": "exclusively through desktop browsers"},
                ],
                "severity": "high",
            },
            {
                "requirement": "Delivery timeline conflict",
                "evidence": "delivery within two weeks",
                "ambiguity": "Two-week deadline conflicts with six-week development process.",
                "clarification_needed": "Confirm target launch schedule.",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {"requirement": "Two-week delivery", "evidence": "delivery within two weeks"},
                    {"requirement": "Six-week development", "evidence": "six-week development process"},
                ],
                "severity": "high",
            },
            {
                "requirement": "Offline vs cloud sync conflict",
                "evidence": "100% offline with zero internet",
                "ambiguity": "Offline-only contradicts continuous cloud sync.",
                "clarification_needed": "Confirm offline vs sync mode.",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {"requirement": "100% offline", "evidence": "100% offline with zero internet"},
                    {"requirement": "Continuous cloud sync", "evidence": "continuous cloud synchronization"},
                ],
                "severity": "high",
            },
        ],
        "contradictions": [
            {
                "title": "Mobile App vs. Desktop-Browser Exclusivity",
                "category": "platform",
                "conflicting_requirements": [
                    {"requirement": "Mobile app for iOS and Android", "evidence": "mobile application for iOS and Android"},
                    {"requirement": "Desktop browser only", "evidence": "exclusively through desktop browsers"},
                ],
                "evidence": [
                    "mobile application for iOS and Android",
                    "exclusively through desktop browsers",
                ],
                "explanation": "A native mobile app cannot operate exclusively inside desktop browsers.",
                "severity": "high",
                "clarification_question": "Should we build a mobile app, a desktop web app, or both?",
                "status": "unresolved",
                "is_duplicate": False,
            },
            {
                "title": "Two-Week Deadline vs. Six-Week Development",
                "category": "deadline",
                "conflicting_requirements": [
                    {"requirement": "Two-week delivery", "evidence": "delivery within two weeks"},
                    {"requirement": "Six-week process", "evidence": "six-week development process"},
                ],
                "evidence": ["delivery within two weeks", "six-week development process"],
                "explanation": "A six-week build cannot finish in two weeks.",
                "severity": "high",
                "clarification_question": "Which timeline is binding: two weeks or six weeks?",
                "status": "unresolved",
                "is_duplicate": False,
            },
            {
                "title": "Offline-Only Operation vs. Continuous Cloud Sync",
                "category": "technology",
                "conflicting_requirements": [
                    {"requirement": "100% offline", "evidence": "100% offline with zero internet"},
                    {"requirement": "Continuous cloud sync", "evidence": "continuous cloud synchronization"},
                ],
                "evidence": ["100% offline with zero internet", "continuous cloud synchronization"],
                "explanation": "Continuous cloud sync requires internet connectivity.",
                "severity": "high",
                "clarification_question": "Should the app support intermittent offline caching with periodic sync?",
                "status": "unresolved",
                "is_duplicate": False,
            },
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [
            {
                "question": "Should we build a mobile app, a desktop web app, or both?",
                "priority": "high",
                "reason": "Platform scope is contradictory.",
                "related_requirement": "Platform exclusivity conflict",
            }
        ],
    }


def test_clear_contradictions_with_categories_and_titles_validate():
    result, errors = validate_analysis_payload(_conflict_payload(), CONFLICT_SOURCE)
    assert errors == []
    assert result is not None
    assert len(result.contradictions) == 3
    assert result.contradictions[0].category == "platform"
    assert result.contradictions[1].category == "deadline"
    assert result.contradictions[2].category == "technology"
    assert all(c.status == "unresolved" for c in result.contradictions)


def test_duplicate_requirements_conflict_supported():
    source = (
        "Section 1: Users log in via email and password. "
        "Section 4: Users log in using SSO-only with no password."
    )
    payload = {
        "project_title": "Auth Portal",
        "project_overview": "Portal with duplicate/conflicting auth rules.",
        "confirmed_requirements": [],
        "unclear_requirements": [
            {
                "requirement": "Overlapping login rules",
                "evidence": "Users log in via email and password",
                "ambiguity": "Two sections define conflicting login mechanisms.",
                "clarification_needed": "Clarify whether email/password or SSO-only is required.",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {"requirement": "Email/password login", "evidence": "Users log in via email and password"},
                    {"requirement": "SSO-only login", "evidence": "Users log in using SSO-only with no password"},
                ],
                "severity": "medium",
            }
        ],
        "contradictions": [
            {
                "title": "Duplicate Auth Rule: Email/Password vs. SSO-Only",
                "category": "duplicate",
                "conflicting_requirements": [
                    {"requirement": "Email/password login", "evidence": "Users log in via email and password"},
                    {"requirement": "SSO-only login", "evidence": "Users log in using SSO-only with no password"},
                ],
                "evidence": [
                    "Users log in via email and password",
                    "Users log in using SSO-only with no password",
                ],
                "explanation": "Overlapping login specifications conflict on password usage.",
                "severity": "medium",
                "clarification_question": "Should login use email/password, SSO-only, or both?",
                "status": "unresolved",
                "is_duplicate": True,
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }
    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    assert result.contradictions[0].is_duplicate is True
    assert result.contradictions[0].category == "duplicate"


def test_missing_evidence_in_contradiction_rejected():
    payload = _conflict_payload()
    payload["contradictions"][0]["evidence"][1] = "fabricated non-existent quote"
    result, errors = validate_analysis_payload(payload, CONFLICT_SOURCE)
    assert result is None
    assert any("Contradiction #1 evidence #2" in e for e in errors)


def test_ambiguous_non_contradiction_and_no_conflict_scenarios():
    source = "Build a clean, fast customer dashboard with email login."
    payload = {
        "project_title": "Customer Dashboard",
        "project_overview": "Customer dashboard with email login.",
        "confirmed_requirements": [
            {
                "requirement": "Email login",
                "evidence": "email login",
                "category": "functional",
                "explanation": "Explicitly requested.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Fast performance target",
                "evidence": "clean, fast customer dashboard",
                "ambiguity": "No numeric latency target provided.",
                "clarification_needed": "Specify target page load time.",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "low",
            }
        ],
        "contradictions": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {"item": "Email login flow", "source_requirement": "Email login", "status": "pending"}
        ],
        "clarification_questions": [],
    }
    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    assert result.contradictions == []
    assert result.unclear_requirements[0].is_contradiction is False


def test_conflict_status_updates_and_user_isolation(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "conflicts_persist.db"),
    )
    user_a = app.test_client()
    user_b = app.test_client()

    csrf_a = user_a.post(
        "/api/auth/signup",
        json={
            "full_name": "User A",
            "email": "usera_c@example.com",
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    ).get_json()["csrf_token"]

    csrf_b = user_b.post(
        "/api/auth/signup",
        json={
            "full_name": "User B",
            "email": "userb_c@example.com",
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    ).get_json()["csrf_token"]

    created = user_a.post(
        "/api/analyses",
        json={"sourceText": CONFLICT_SOURCE, "analysis": _conflict_payload()},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert created.status_code == 201
    rec_id = created.get_json()["record"]["id"]

    # Valid conflict status update
    patch_ok = user_a.patch(
        f"/api/analyses/{rec_id}",
        json={
            "conflictStates": {
                "conflict-0": {"status": "resolved", "note": "Client chose responsive web app"},
                "conflict-1": {"status": "needs_client_clarification"},
            }
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert patch_ok.status_code == 200
    saved_states = patch_ok.get_json()["record"]["conflictStates"]
    assert saved_states["conflict-0"]["status"] == "resolved"
    assert saved_states["conflict-1"]["status"] == "needs_client_clarification"

    # Invalid status rejected
    patch_bad = user_a.patch(
        f"/api/analyses/{rec_id}",
        json={"conflictStates": {"conflict-0": {"status": "ignored_invalid"}}},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert patch_bad.status_code == 400

    # User B cannot update User A's conflict states
    patch_other = user_b.patch(
        f"/api/analyses/{rec_id}",
        json={"conflictStates": {"conflict-0": {"status": "resolved"}}},
        headers={"X-CSRF-Token": csrf_b},
    )
    assert patch_other.status_code == 404

    # Logout and re-login as User A (new session) — conflict states must persist
    logout_resp = user_a.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_a})
    assert logout_resp.status_code == 200

    relogin_client = app.test_client()
    login_resp = relogin_client.post(
        "/api/auth/login",
        json={"email": "usera_c@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200

    fetched = relogin_client.get(f"/api/analyses/{rec_id}")
    assert fetched.status_code == 200
    persisted = fetched.get_json()["record"]["conflictStates"]
    assert persisted["conflict-0"]["status"] == "resolved"
    assert persisted["conflict-1"]["status"] == "needs_client_clarification"


class _MockGemini:
    def __init__(self, payload: dict):
        self.payload = payload

    def is_configured(self) -> bool:
        return True

    def generate_json(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
        return json.dumps(self.payload)


@pytest.mark.parametrize(
    "source_text,confirmed_items",
    [
        (
            "Customers should be able to create accounts. Customers must be able to create accounts before placing orders.",
            [
                {
                    "requirement": "Customer account creation before placing orders",
                    "evidence": [
                        "Customers should be able to create accounts",
                        "Customers must be able to create accounts before placing orders.",
                    ],
                    "category": "functional",
                    "explanation": "Compatible statements refining the same account creation requirement.",
                }
            ],
        ),
        (
            "The application should support desktop browsers. The application should also support mobile browsers.",
            [
                {
                    "requirement": "Desktop browser support",
                    "evidence": "support desktop browsers",
                    "category": "technical",
                    "explanation": "Explicitly requested desktop support.",
                },
                {
                    "requirement": "Mobile browser support",
                    "evidence": "support mobile browsers",
                    "category": "technical",
                    "explanation": "Compatible mobile web support.",
                },
            ],
        ),
        (
            "Customers can view their order history. Customers can access their previous orders.",
            [
                {
                    "requirement": "View order history / previous orders",
                    "evidence": [
                        "Customers can view their order history",
                        "Customers can access their previous orders.",
                    ],
                    "category": "functional",
                    "explanation": "Compatible overlapping phrasing for viewing past orders.",
                }
            ],
        ),
    ],
)
def test_compatible_duplicate_and_overlapping_requirements_not_classified_as_contradictions(
    source_text: str, confirmed_items: list[dict]
):
    payload = {
        "project_title": "Customer Portal",
        "project_overview": "Portal with compatible requirements.",
        "confirmed_requirements": confirmed_items,
        "unclear_requirements": [],
        "contradictions": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {
                "item": confirmed_items[0]["requirement"],
                "source_requirement": confirmed_items[0]["requirement"],
                "status": "pending",
            }
        ],
        "clarification_questions": [],
    }
    service = AnalysisService(gemini_client=_MockGemini(payload))
    result = service.analyze_request(source_text, analysis_type="standard")

    assert result.contradictions == []
    assert all(not u.is_contradiction for u in result.unclear_requirements)
    assert len(result.confirmed_requirements) == len(confirmed_items)

