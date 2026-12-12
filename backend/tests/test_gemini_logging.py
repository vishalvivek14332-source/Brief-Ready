import logging
from unittest.mock import MagicMock, patch

import pytest
from app.services.gemini_client import GeminiAPIError, GeminiClient
from google.genai import errors as genai_errors


def _make_api_error(code: int, status: str, message: str = "upstream error"):
    return genai_errors.APIError(
        code=code,
        response_json={"error": {"code": code, "status": status, "message": message}},
    )


@pytest.mark.parametrize(
    "status_code,api_status",
    [
        (429, "RESOURCE_EXHAUSTED"),
        (503, "UNAVAILABLE"),
    ],
)
def test_gemini_client_logs_429_and_503_safely_across_retries(
    caplog, status_code: int, api_status: str
):
    secret_key = "AIzaSySecretKeyDoNotLog12345"
    client_doc = "CONFIDENTIAL_CLIENT_DOCUMENT_CONTENT_DO_NOT_LOG"

    fake_sdk_client = MagicMock()
    fake_sdk_client.models.generate_content.side_effect = _make_api_error(
        status_code, api_status
    )

    caplog.set_level(logging.WARNING, logger="app.services.gemini_client")

    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk_client), patch(
        "app.services.gemini_client.time.sleep"
    ) as mock_sleep:
        client = GeminiClient(
            api_key=secret_key,
            model="gemini-3.5-flash-lite",
            max_attempts=3,
            retry_backoff_seconds=1.5,
        )
        with pytest.raises(GeminiAPIError) as exc_info:
            client.generate_json("system prompt", client_doc)

    expected_msg = (
        "Gemini AI rate limit or quota was exceeded. Please wait a few seconds and try again."
        if status_code == 429
        else "The Gemini AI service is temporarily busy due to high demand. Please wait a few seconds and try again."
    )
    assert str(exc_info.value) == expected_msg
    assert mock_sleep.call_count == 2

    records = [r for r in caplog.records if r.name == "app.services.gemini_client"]
    assert len(records) == 3

    # Attempts 1 and 2 log will_retry=True; attempt 3 logs will_retry=False
    assert f"attempt=1/3 status_code={status_code}" in records[0].message
    assert "exception_type=APIError will_retry=True" in records[0].message
    assert f"attempt=2/3 status_code={status_code}" in records[1].message
    assert "exception_type=APIError will_retry=True" in records[1].message
    assert f"attempt=3/3 status_code={status_code}" in records[2].message
    assert "exception_type=APIError will_retry=False" in records[2].message
    assert records[2].levelno == logging.ERROR

    # Secrets and client document content must never appear in logs
    all_logs = "\n".join(r.message for r in records)
    assert secret_key not in all_logs
    assert client_doc not in all_logs
