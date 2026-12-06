import json

import pytest

from app import create_app
from app.prompts import get_analysis_mode_config
from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload


class CapturingGeminiClient:
    """Mock Gemini client capturing prompt, max_output_tokens, and temperature."""

    def __init__(self, response: str):
        self.response = response
        self.calls: list[dict] = []

    def is_configured(self) -> bool:
        return True

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        deadline_monotonic: float | None = None,
        max_output_tokens: int | None = None,
        temperature: float = 0.1,
    ) -> str:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "max_output_tokens": max_output_tokens,
                "temperature": temperature,
            }
        )
        return self.response


def _make_app(tmp_path, mock_client):
    return create_app(
        gemini_client=mock_client,
        ratelimit_enabled=False,
        auth_required=False,
        auth_db_path=str(tmp_path / "modes_test.db"),
    )


@pytest.mark.parametrize("mode,expected_tokens", [
    ("quick", 2048),
    ("standard", 8192),
    ("deep", 16384),
])
def test_supported_analysis_modes_dispatch_distinct_prompts_and_configs(
    tmp_path, mode, expected_tokens
):
    client_mock = CapturingGeminiClient(response=json.dumps(_valid_payload()))
    app = _make_app(tmp_path, client_mock)
    test_client = app.test_client()

    resp = test_client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST, "analysis_type": mode},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["analysis_type"] == mode
    assert len(client_mock.calls) == 1
    call = client_mock.calls[0]
    assert call["max_output_tokens"] == expected_tokens
    assert f"ANALYSIS MODE: {mode.upper()}" in call["user_prompt"]


def test_missing_analysis_type_defaults_to_standard(tmp_path):
    client_mock = CapturingGeminiClient(response=json.dumps(_valid_payload()))
    app = _make_app(tmp_path, client_mock)
    test_client = app.test_client()

    resp = test_client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST},
    )
    assert resp.status_code == 200
    assert resp.get_json()["analysis_type"] == "standard"
    assert client_mock.calls[0]["max_output_tokens"] == get_analysis_mode_config("standard")["max_output_tokens"]


def test_unsupported_analysis_type_rejected_with_422(tmp_path):
    client_mock = CapturingGeminiClient(response=json.dumps(_valid_payload()))
    app = _make_app(tmp_path, client_mock)
    test_client = app.test_client()

    resp = test_client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST, "analysis_type": "ultra"},
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"] == "Unsupported analysis type"
    assert len(client_mock.calls) == 0


@pytest.mark.parametrize("mode", ["quick", "standard", "deep"])
def test_all_modes_enforce_verbatim_evidence_validation(tmp_path, mode):
    bad_payload = _valid_payload()
    bad_payload["confirmed_requirements"][0]["evidence"] = "fabricated quote not in source"
    client_mock = CapturingGeminiClient(response=json.dumps(bad_payload))
    app = _make_app(tmp_path, client_mock)
    test_client = app.test_client()

    resp = test_client.post(
        "/api/analyze",
        json={"request_text": CLEAR_CLIENT_REQUEST, "analysis_type": mode},
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"] == "Analysis verification failed"


@pytest.mark.parametrize("mode", ["quick", "standard", "deep"])
def test_all_modes_reject_contradictory_confirmed_requirements(tmp_path, mode):
    src = (
        "Build a 100% static HTML-only brochure website with no backend server, "
        "and also use a PostgreSQL database for user accounts."
    )
    contradictory_payload = {
        "project_title": "Contradictory Site",
        "project_overview": "Conflicting hosting/backend request.",
        "confirmed_requirements": [
            {
                "requirement": "Use PostgreSQL database for user accounts",
                "evidence": "PostgreSQL database for user accounts",
                "category": "technical",
                "explanation": "Mentioned in text.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Contradiction: static HTML-only vs PostgreSQL database",
                "evidence": "100% static HTML-only brochure website with no backend server, and also use a PostgreSQL database for user accounts",
                "ambiguity": "Mutually exclusive requirements.",
                "clarification_needed": "Choose static or database-backed.",
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }
    client_mock = CapturingGeminiClient(response=json.dumps(contradictory_payload))
    app = _make_app(tmp_path, client_mock)
    test_client = app.test_client()

    resp = test_client.post(
        "/api/analyze",
        json={"request_text": src, "analysis_type": mode},
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"] == "Analysis verification failed"
