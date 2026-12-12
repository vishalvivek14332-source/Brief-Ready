import json

import pytest
from app.services import AnalysisService, AnalysisValidationError, GeminiAPIError

from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload


class FakeGeminiClient:
    def __init__(self, responses: list[str], configured: bool = True):
        self.responses = responses
        self.configured = configured
        self.calls = 0

    def is_configured(self) -> bool:
        return self.configured

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        resp = self.responses[idx]
        if isinstance(resp, Exception):
            raise resp
        return resp


def test_analysis_service_succeeds_on_valid_json():
    client = FakeGeminiClient([json.dumps(_valid_payload())])
    service = AnalysisService(gemini_client=client)
    result = service.analyze_request(CLEAR_CLIENT_REQUEST)
    assert client.calls == 1
    assert len(result.confirmed_requirements) == 4


def test_analysis_service_retries_on_invalid_json_and_recovers():
    client = FakeGeminiClient(
        [
            "not valid json at all",
            json.dumps(_valid_payload()),
        ]
    )
    service = AnalysisService(gemini_client=client)
    result = service.analyze_request(CLEAR_CLIENT_REQUEST)
    assert client.calls == 2
    assert result.project_title == "Bakery Online Pickup Ordering Web App"


def test_analysis_service_raises_when_retry_also_invalid():
    bad_payload = _valid_payload()
    bad_payload["confirmed_requirements"][0]["evidence"] = "nonexistent quote"
    client = FakeGeminiClient(
        [
            "{bad json",
            json.dumps(bad_payload),
        ]
    )
    service = AnalysisService(gemini_client=client)
    with pytest.raises(AnalysisValidationError) as exc_info:
        service.analyze_request(CLEAR_CLIENT_REQUEST)
    assert client.calls == 2
    assert len(exc_info.value.errors) > 0


def test_analysis_service_propagates_gemini_api_failure():
    client = FakeGeminiClient([GeminiAPIError("Service failed")])
    service = AnalysisService(gemini_client=client)
    with pytest.raises(GeminiAPIError):
        service.analyze_request(CLEAR_CLIENT_REQUEST)
