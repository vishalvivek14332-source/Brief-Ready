import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.services.analysis_service import AnalysisService
from app.services.gemini_client import GeminiAPIError, GeminiClient, GeminiTimeoutError


def test_gemini_client_passes_configured_http_timeout():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text='{"ok": true}')

    with patch("app.services.gemini_client.genai.Client", return_value=mock_client) as ctor:
        client = GeminiClient(
            api_key="test-key",
            model="gemini-3.5-flash-lite",
            timeout_ms=20000,
        )
        result = client.generate_json("sys", "user")

    assert result == '{"ok": true}'
    _, kwargs = ctor.call_args
    assert kwargs["http_options"].timeout == 20000


def test_gemini_client_retries_transient_error_and_succeeds():
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [
        httpx.ReadTimeout("Transient timeout"),
        SimpleNamespace(text='{"ok": true}'),
    ]

    with patch("app.services.gemini_client.genai.Client", return_value=mock_client):
        client = GeminiClient(
            api_key="test-key",
            model="gemini-3.5-flash-lite",
            max_attempts=3,
            retry_backoff_seconds=0,
        )
        result = client.generate_json("sys", "user")

    assert result == '{"ok": true}'
    assert mock_client.models.generate_content.call_count == 2


def test_gemini_client_raises_timeout_error_after_exhausting_retries():
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = httpx.ReadTimeout("Persistent timeout")

    with patch("app.services.gemini_client.genai.Client", return_value=mock_client):
        client = GeminiClient(
            api_key="test-key",
            model="gemini-3.5-flash-lite",
            max_attempts=3,
            retry_backoff_seconds=0,
        )
        with pytest.raises(GeminiTimeoutError):
            client.generate_json("sys", "user")

    assert mock_client.models.generate_content.call_count == 3


def test_gemini_client_stops_before_backoff_exceeds_deadline():
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = httpx.ReadTimeout("Slow timeout")

    with (
        patch("app.services.gemini_client.genai.Client", return_value=mock_client),
        patch("app.services.gemini_client.time.sleep") as mock_sleep,
    ):
        client = GeminiClient(
            api_key="test-key",
            model="gemini-3.5-flash-lite",
            max_attempts=3,
            retry_backoff_seconds=5.0,
        )
        # Only 3 seconds left, backoff is 5s -> must not sleep or retry
        deadline = time.monotonic() + 3.0
        with pytest.raises(GeminiTimeoutError):
            client.generate_json("sys", "user", deadline_monotonic=deadline)

    assert mock_client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()


def test_gemini_client_raises_timeout_immediately_when_deadline_expired():
    with patch("app.services.gemini_client.genai.Client") as ctor:
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        expired_deadline = time.monotonic() - 1.0
        with pytest.raises(GeminiTimeoutError):
            client.generate_json("sys", "user", deadline_monotonic=expired_deadline)

    ctor.assert_not_called()


def test_analysis_service_stops_correction_retry_when_deadline_exhausted():
    class SlowInvalidClient:
        def __init__(self):
            self.calls = 0

        def generate_json(self, system_prompt, user_prompt, deadline_monotonic=None):
            self.calls += 1
            time.sleep(0.15)
            return "not-valid-json"

    client = SlowInvalidClient()
    service = AnalysisService(gemini_client=client, deadline_seconds=0.1)
    with pytest.raises(GeminiTimeoutError):
        service.analyze_request("Build a simple website for a bakery with a menu.")
    assert client.calls == 1
