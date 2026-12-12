import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from app.prompts import get_analysis_mode_config
from app.schemas import AnalysisResult
from app.services import (
    AnalysisService,
    AnalysisValidationError,
    GeminiClient,
    GeminiTruncatedResponseError,
)
from app.validators import detect_incomplete_json, parse_json_response

from tests.test_deep_evidence_verification import (
    DETAILED_PROJECT_REQUEST,
    _atomic_payload,
)


def test_detect_incomplete_json_unterminated_string():
    truncated = '{"project_title": "Client Portal", "project_overview": "A portal that was cut off'
    err = detect_incomplete_json(truncated)
    assert err is not None
    assert "unterminated string literal" in err.lower()

    parsed, parse_err = parse_json_response(truncated)
    assert parsed is None
    assert parse_err == err


def test_detect_incomplete_json_unclosed_braces_and_fence():
    truncated_obj = '{"project_title": "Client Portal", "confirmed_requirements": [{"requirement": "Login"'
    err_obj = detect_incomplete_json(truncated_obj)
    assert err_obj is not None
    assert "unclosed" in err_obj.lower()

    truncated_fence = '```json\n{"project_title": "Client Portal"}'
    err_fence = detect_incomplete_json(truncated_fence)
    assert err_fence is not None
    assert "unclosed markdown code fence" in err_fence.lower()


def test_invalid_escape_sequence_returns_safe_diagnostic():
    bad_escape = '{"project_title": "Client \\q Portal"}'
    assert detect_incomplete_json(bad_escape) is None

    parsed, err = parse_json_response(bad_escape)
    assert parsed is None
    assert err is not None
    assert "invalid json returned by ai" in err.lower()
    assert "line 1" in err.lower()


def test_valid_large_json_response_passes():
    payload = _atomic_payload()
    # Expand with many valid requirements and long explanations to simulate large Deep Mode output
    base_req = payload["confirmed_requirements"][0]
    payload["confirmed_requirements"] = [
        {
            **base_req,
            "requirement": f"{base_req['requirement']} (#{i})",
            "explanation": f"Detailed architectural explanation #{i}: " + ("verified " * 30),
        }
        for i in range(1, 25)
    ]
    raw_large = json.dumps(payload)
    assert len(raw_large) > 8000

    parsed, err = parse_json_response(raw_large)
    assert err is None
    assert parsed is not None
    assert len(parsed["confirmed_requirements"]) == 24


def test_gemini_client_detects_max_tokens_finish_reason():
    fake_response = SimpleNamespace(
        text='{"project_title": "Cut off',
        candidates=[SimpleNamespace(finish_reason="MAX_TOKENS")],
    )
    fake_sdk_client = MagicMock()
    fake_sdk_client.models.generate_content.return_value = fake_response

    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk_client):
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiTruncatedResponseError) as exc_info:
            client.generate_json(
                "system",
                "user",
                max_output_tokens=16384,
                response_schema=AnalysisResult,
            )

    assert "maximum output token limit" in str(exc_info.value).lower()
    assert exc_info.value.partial_text == '{"project_title": "Cut off'


def test_mode_token_budgets_increased_for_standard_and_deep():
    assert get_analysis_mode_config("standard")["max_output_tokens"] >= 8192
    assert get_analysis_mode_config("deep")["max_output_tokens"] >= 16384


class _JsonResilienceFakeGemini:
    def __init__(self, responses):
        self.responses = responses
        self.calls = 0
        self.recorded_kwargs = []
        self.recorded_prompts = []

    def is_configured(self) -> bool:
        return True

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        deadline_monotonic=None,
        max_output_tokens=None,
        temperature=0.1,
        response_schema=None,
    ) -> str:
        self.recorded_prompts.append(user_prompt)
        self.recorded_kwargs.append(
            {
                "max_output_tokens": max_output_tokens,
                "temperature": temperature,
                "response_schema": response_schema,
            }
        )
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        item = self.responses[idx]
        if isinstance(item, Exception):
            raise item
        return item


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_retry_recovers_from_unterminated_string_json(mode: str):
    truncated = '{"project_title": "Client Portal", "project_overview": "Unterminated'
    valid = json.dumps(_atomic_payload())

    client = _JsonResilienceFakeGemini([truncated, valid])
    service = AnalysisService(gemini_client=client)
    result = service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert client.calls == 2
    assert client.recorded_kwargs[0]["response_schema"] is AnalysisResult
    assert "incomplete, truncated, or contained invalid json" in client.recorded_prompts[1].lower()
    assert result.analysis_type == mode
    assert len(result.confirmed_requirements) == 7


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_retry_recovers_from_gemini_truncated_response_error(mode: str):
    trunc_err = GeminiTruncatedResponseError(
        "Gemini response was truncated because it reached the maximum output token limit.",
        partial_text='{"project_title": "Client Portal',
    )
    valid = json.dumps(_atomic_payload())

    client = _JsonResilienceFakeGemini([trunc_err, valid])
    service = AnalysisService(gemini_client=client)
    result = service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert client.calls == 2
    assert client.recorded_kwargs[1]["max_output_tokens"] >= 16384
    assert result.analysis_type == mode


@pytest.mark.parametrize("mode", ["standard", "deep"])
def test_remains_invalid_after_retry_raises_validation_error(mode: str):
    truncated_1 = '{"project_title": "Client Portal", "project_overview": "Cut off 1'
    truncated_2 = '{"project_title": "Client Portal", "confirmed_requirements": ['

    client = _JsonResilienceFakeGemini([truncated_1, truncated_2])
    service = AnalysisService(gemini_client=client)

    with pytest.raises(AnalysisValidationError) as exc_info:
        service.analyze_request(DETAILED_PROJECT_REQUEST, analysis_type=mode)

    assert client.calls == 2
    assert "incomplete or invalid json" in str(exc_info.value).lower()
    assert len(exc_info.value.errors) == 1
    assert "unclosed" in exc_info.value.errors[0].lower()
