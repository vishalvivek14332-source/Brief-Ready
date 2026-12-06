import json
import pytest

from app.prompts import build_analysis_user_prompt, SYSTEM_PROMPT
from app.services import AnalysisService, AnalysisValidationError
from app.validators import validate_analysis_payload


DETAILED_PROJECT_REQUEST = (
    "We need a client portal web application.\n"
    "Users must be able to log in with email and password, log out from any page, "
    "update their profile details, and change their password from account settings.\n"
    "The backend must use “PostgreSQL” in production — with SQLite for local dev.\n"
    "Deploy the app on Render as a single web service with HTTPS-only session cookies.\n"
    "The project must be completed within 6 weeks."
)


def _atomic_payload():
    return {
        "project_title": "Client Portal Web Application",
        "project_overview": "A client portal with account management, PostgreSQL/SQLite storage, and Render deployment.",
        "confirmed_requirements": [
            {
                "requirement": "User login with email and password",
                "evidence": "log in with email and password",
                "category": "functional",
                "explanation": "Explicitly requested user authentication.",
            },
            {
                "requirement": "User logout from any page",
                "evidence": "log out from any page",
                "category": "functional",
                "explanation": "Explicitly requested session termination.",
            },
            {
                "requirement": "User profile updates",
                "evidence": "update their profile details",
                "category": "functional",
                "explanation": "Explicitly requested profile editing.",
            },
            {
                "requirement": "User password change in account settings",
                "evidence": "change their password from account settings",
                "category": "functional",
                "explanation": "Explicitly requested password management.",
            },
            {
                "requirement": "PostgreSQL database in production with SQLite for local development",
                "evidence": [
                    'The backend must use "PostgreSQL" in production',
                    "with SQLite for local dev.",
                ],
                "category": "technical",
                "explanation": "Both production and local database engines are explicitly specified.",
            },
            {
                "requirement": "Single-service Render deployment with HTTPS-only session cookies",
                "evidence": [
                    "Deploy the app on Render as a single web service",
                    "HTTPS-only session cookies",
                ],
                "category": "technical",
                "explanation": "Hosting and session cookie security are explicitly stated.",
            },
            {
                "requirement": "Six-week delivery timeline constraint",
                "evidence": "completed within 6 weeks",
                "category": "constraint",
                "explanation": "Explicit timeline constraint.",
            },
        ],
        "unclear_requirements": [],
        "contradictions": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "Email/password login flow",
                "source_requirement": "User login with email and password",
                "status": "pending",
            },
            {
                "item": "Account settings password change",
                "source_requirement": "User password change in account settings",
                "status": "pending",
            },
        ],
        "clarification_questions": [],
    }


class _ModeCapturingFakeGemini:
    def __init__(self, responses: list[str]):
        self.responses = responses
        self.prompts: list[str] = []
        self.calls = 0

    def is_configured(self) -> bool:
        return True

    def generate_json(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
        self.prompts.append(user_prompt)
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return self.responses[idx]


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_multiple_evidence_entries_and_atomic_requirements_pass(mode: str):
    client = _ModeCapturingFakeGemini([json.dumps(_atomic_payload())])
    service = AnalysisService(gemini_client=client)

    result = service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert result.analysis_type == mode
    assert len(result.confirmed_requirements) == 7
    db_req = result.confirmed_requirements[4]
    assert db_req.evidence_items == [
        'The backend must use "PostgreSQL" in production',
        "with SQLite for local dev.",
    ]


def test_whitespace_linebreak_dash_and_quote_normalization():
    payload = _atomic_payload()
    # Introduce harmless formatting differences: smart quotes, em-dash, newline, extra spaces
    payload["confirmed_requirements"][4]["evidence"] = [
        "The backend   must use\n“PostgreSQL” in production —   with SQLite for local dev."
    ]

    result, errors = validate_analysis_payload(payload, DETAILED_PROJECT_REQUEST)

    assert errors == []
    assert result is not None


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_fabricated_or_paraphrased_evidence_rejected(mode: str):
    payload = _atomic_payload()
    # Unsupported paraphrase / fabrication must be rejected
    payload["confirmed_requirements"][0]["evidence"] = "Users can authenticate via OAuth2 SSO"
    client = _ModeCapturingFakeGemini([json.dumps(payload), json.dumps(payload)])
    service = AnalysisService(gemini_client=client)

    with pytest.raises(AnalysisValidationError) as exc_info:
        service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert len(exc_info.value.errors) == 1
    assert "User login with email and password" in exc_info.value.errors[0]


def test_single_failing_evidence_in_multi_entry_identifies_only_that_requirement():
    payload = _atomic_payload()
    # Second evidence entry in requirement #5 is fabricated; all other 6 requirements are valid
    payload["confirmed_requirements"][4]["evidence"] = [
        'The backend must use "PostgreSQL" in production',
        "with Redis cluster caching",
    ]

    result, errors = validate_analysis_payload(payload, DETAILED_PROJECT_REQUEST)

    assert result is None
    assert len(errors) == 1
    assert "Confirmed requirement #5" in errors[0]
    assert "evidence #2" in errors[0]
    assert "with Redis cluster caching" in errors[0]


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_targeted_retry_fixes_single_failing_requirement(mode: str):
    bad_payload = _atomic_payload()
    # Combined/fabricated phrase on requirement #6 only
    bad_payload["confirmed_requirements"][5]["evidence"] = (
        "Deploy the app on Render ... HTTPS-only session cookies"
    )
    fixed_payload = _atomic_payload()

    client = _ModeCapturingFakeGemini(
        [json.dumps(bad_payload), json.dumps(fixed_payload)]
    )
    service = AnalysisService(gemini_client=client)

    result = service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert client.calls == 2
    assert "Confirmed requirement #6" in client.prompts[1]
    assert "Fix ONLY the listed validation errors" in client.prompts[1]
    assert result.analysis_type == mode
    assert len(result.confirmed_requirements) == 7


def test_prompts_enforce_atomic_decomposition_and_separate_evidence():
    assert "ATOMIC" in SYSTEM_PROMPT
    assert "JSON array of separate exact verbatim strings" in SYSTEM_PROMPT
    deep_prompt = build_analysis_user_prompt(DETAILED_PROJECT_REQUEST, analysis_type="deep")
    assert "ANALYSIS MODE: DEEP" in deep_prompt
    assert "Decompose compound statements into atomic requirements" in deep_prompt
