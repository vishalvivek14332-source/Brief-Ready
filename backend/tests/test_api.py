import json

from app import create_app
from app.services import GeminiAPIError, GeminiConfigurationError, GeminiTimeoutError

from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload


class MockGeminiClient:
    def __init__(self, response=None, error=None, configured=True):
        self._response = response
        self._error = error
        self._configured = configured

    def is_configured(self) -> bool:
        return self._configured

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        if self._error:
            raise self._error
        return self._response


VAGUE_REQUEST = (
    "Hi, I need a modern, simple, user-friendly website for my business. "
    "It should be super fast and secure. Let me know how soon you can finish it."
)

VAGUE_RESPONSE = {
    "project_title": "Business Website (Scope To Be Confirmed)",
    "project_overview": "Client requested a website for their business with subjective quality goals; core features, timeline, and budget are To be confirmed.",
    "confirmed_requirements": [
        {
            "requirement": "Website for the client's business",
            "evidence": "website for my business",
            "category": "goal",
            "explanation": "Explicitly requested a business website.",
        }
    ],
    "unclear_requirements": [
        {
            "requirement": "Modern, simple, user-friendly design",
            "evidence": "modern, simple, user-friendly website",
            "ambiguity": "No page list, brand guidelines, or target audience provided.",
            "clarification_needed": "Specify required pages, content, and design examples.",
        },
        {
            "requirement": "Fast and secure performance",
            "evidence": "super fast and secure",
            "ambiguity": "No measurable performance or security standards specified.",
            "clarification_needed": "Clarify expected traffic, compliance needs, and hosting.",
        },
    ],
    "missing_requirements": [
        {
            "field": "Budget",
            "reason": "No budget range was provided to scope design or development effort.",
            "importance": "high",
        },
        {
            "field": "Target Deadline",
            "reason": "Client asked when it can be finished without stating a target launch date.",
            "importance": "high",
        },
    ],
    "vague_terms": [
        {"term": "modern", "evidence": "modern", "why_vague": "Subjective visual style."},
        {"term": "simple", "evidence": "simple", "why_vague": "Unclear scope and complexity."},
        {"term": "user-friendly", "evidence": "user-friendly", "why_vague": "Lacks UX criteria."},
        {"term": "fast", "evidence": "super fast", "why_vague": "No latency metric."},
        {"term": "secure", "evidence": "secure", "why_vague": "No security requirements defined."},
    ],
    "deliverables": [
        {
            "item": "Business website (exact pages and features To be confirmed)",
            "source_requirement": "Website for the client's business",
            "status": "pending",
        }
    ],
    "clarification_questions": [
        {
            "question": "What pages and features does your business website need (for example, Home, About, Services, Contact form)?",
            "priority": "high",
            "reason": "Required to define scope and estimate effort.",
            "related_requirement": "Modern, simple, user-friendly design",
        },
        {
            "question": "What is your target budget and desired launch date?",
            "priority": "high",
            "reason": "Essential for planning scope and delivery schedule.",
            "related_requirement": "Budget",
        },
    ],
}


def test_health_endpoint():
    app = create_app(gemini_client=MockGeminiClient(configured=True))
    client = app.test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["gemini_configured"] is True


def test_analyze_valid_clear_request():
    app = create_app(
        gemini_client=MockGeminiClient(response=json.dumps(_valid_payload())),
        auth_required=False,
    )
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["project_title"] == "Bakery Online Pickup Ordering Web App"
    assert len(data["confirmed_requirements"]) == 4
    assert data["project_brief"] is not None


def test_analyze_vague_request_with_missing_budget_and_deadline():
    app = create_app(
        gemini_client=MockGeminiClient(response=json.dumps(VAGUE_RESPONSE)),
        auth_required=False,
    )
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": VAGUE_REQUEST})
    assert resp.status_code == 200
    data = resp.get_json()
    missing_fields = [m["field"] for m in data["missing_requirements"]]
    assert "Budget" in missing_fields
    assert "Target Deadline" in missing_fields
    assert len(data["vague_terms"]) >= 4


def test_analyze_empty_input_returns_400():
    app = create_app(gemini_client=MockGeminiClient(), auth_required=False)
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": "   "})
    assert resp.status_code == 400
    assert "empty" in resp.get_json()["message"].lower()


def test_analyze_very_short_input_returns_400():
    app = create_app(gemini_client=MockGeminiClient(), auth_required=False)
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": "Need an app"})
    assert resp.status_code == 400
    assert "short" in resp.get_json()["message"].lower()


def test_analyze_invalid_ai_json_returns_422():
    app = create_app(gemini_client=MockGeminiClient(response="invalid-json"), auth_required=False)
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert resp.status_code == 422
    assert resp.get_json()["error"] == "Analysis verification failed"


def test_analyze_missing_api_key_returns_503():
    app = create_app(
        gemini_client=MockGeminiClient(
            error=GeminiConfigurationError("Gemini API key is not configured"),
            configured=False,
        ),
        auth_required=False,
    )
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert resp.status_code == 503


def test_analyze_gemini_failure_returns_502():
    app = create_app(
        gemini_client=MockGeminiClient(error=GeminiAPIError("Upstream timeout")),
        auth_required=False,
    )
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert resp.status_code == 502


def test_analyze_gemini_timeout_returns_504():
    app = create_app(
        gemini_client=MockGeminiClient(error=GeminiTimeoutError("Timed out")),
        auth_required=False,
    )
    client = app.test_client()
    resp = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert resp.status_code == 504
    assert resp.get_json()["error"] == "AI service timeout"


def test_analyze_rate_limit_returns_429_and_health_remains_exempt():
    app = create_app(
        gemini_client=MockGeminiClient(response=json.dumps(_valid_payload())),
        ratelimit_enabled=True,
        analyze_rate_limit="2 per minute",
        auth_required=False,
    )
    client = app.test_client()

    assert client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST}).status_code == 200
    assert client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST}).status_code == 200

    limited = client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST})
    assert limited.status_code == 429
    assert limited.get_json() == {
        "error": "Rate limit exceeded",
        "message": "Too many analysis requests. Please wait a moment and try again.",
    }

    # Health endpoint must remain exempt
    for _ in range(5):
        assert client.get("/api/health").status_code == 200


def test_analyze_rate_limit_can_be_disabled():
    app = create_app(
        gemini_client=MockGeminiClient(response=json.dumps(_valid_payload())),
        ratelimit_enabled=False,
        analyze_rate_limit="1 per minute",
        auth_required=False,
    )
    client = app.test_client()

    for _ in range(3):
        assert client.post("/api/analyze", json={"request_text": CLEAR_CLIENT_REQUEST}).status_code == 200
