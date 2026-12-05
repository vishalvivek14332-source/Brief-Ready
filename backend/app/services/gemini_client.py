import time

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from config.settings import settings

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class GeminiConfigurationError(Exception):
    """Raised when the Gemini API key is not configured."""


class GeminiAPIError(Exception):
    """Raised when the Gemini API request fails."""


class GeminiTimeoutError(GeminiAPIError):
    """Raised when the Gemini API request or analysis deadline times out."""


class GeminiClient:
    """Thin wrapper around the Google GenAI SDK with bounded transient retries."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_attempts: int = 3,
        retry_backoff_seconds: float = 1.5,
        timeout_ms: int | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model = (model if model is not None else settings.GEMINI_MODEL).strip()
        self.max_attempts = max(1, max_attempts)
        self.retry_backoff_seconds = retry_backoff_seconds
        self.timeout_ms = (
            timeout_ms if timeout_ms is not None else settings.GEMINI_TIMEOUT_MS
        )

    def is_configured(self) -> bool:
        return bool(self.api_key)

    @staticmethod
    def _is_timeout_error(exc: Exception) -> bool:
        if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
            return True
        if isinstance(exc, genai_errors.APIError):
            return getattr(exc, "code", None) in (408, 504)
        return False

    @staticmethod
    def _is_transient_error(exc: Exception) -> bool:
        if isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, TimeoutError, ConnectionError)):
            return True
        if isinstance(exc, genai_errors.APIError):
            code = getattr(exc, "code", None)
            return code in TRANSIENT_STATUS_CODES
        return False

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        deadline_monotonic: float | None = None,
        max_output_tokens: int | None = None,
        temperature: float = 0.1,
    ) -> str:
        """Send a prompt to Gemini and return the raw JSON text response."""
        if not self.is_configured():
            raise GeminiConfigurationError(
                "Gemini API key is not configured on the server. "
                "Set GEMINI_API_KEY in backend/.env to enable live analysis."
            )

        last_exc: Exception | None = None

        for attempt in range(1, self.max_attempts + 1):
            call_timeout_ms = self.timeout_ms
            if deadline_monotonic is not None:
                remaining = deadline_monotonic - time.monotonic()
                if remaining < 1.0:
                    raise GeminiTimeoutError(
                        "The AI analysis timed out before completing. Please try again."
                    ) from last_exc
                call_timeout_ms = min(self.timeout_ms, int(remaining * 1000))

            client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=call_timeout_ms),
            )

            try:
                gen_config_kwargs = {
                    "system_instruction": system_prompt,
                    "response_mime_type": "application/json",
                    "temperature": temperature,
                }
                if max_output_tokens is not None:
                    gen_config_kwargs["max_output_tokens"] = max_output_tokens

                response = client.models.generate_content(
                    model=self.model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(**gen_config_kwargs),
                )
                text = getattr(response, "text", None)
                if not text or not isinstance(text, str):
                    raise GeminiAPIError("Gemini returned an empty or unreadable response.")
                return text
            except GeminiAPIError:
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_attempts and self._is_transient_error(exc):
                    sleep_seconds = self.retry_backoff_seconds * attempt
                    if deadline_monotonic is not None:
                        remaining_after_error = deadline_monotonic - time.monotonic()
                        if remaining_after_error <= sleep_seconds + 1.0:
                            if self._is_timeout_error(exc):
                                raise GeminiTimeoutError(
                                    "The Gemini AI service timed out while analyzing the request. Please try again."
                                ) from last_exc
                            raise GeminiAPIError(
                                "The Gemini AI service did not respond within the allowed time budget. Please try again."
                            ) from last_exc
                    time.sleep(sleep_seconds)
                    continue
                if self._is_timeout_error(exc):
                    raise GeminiTimeoutError(
                        "The Gemini AI service timed out while analyzing the request. Please try again."
                    ) from last_exc
                if isinstance(exc, genai_errors.APIError) and getattr(exc, "code", None) in (429, 503):
                    raise GeminiAPIError(
                        "The Gemini AI service is temporarily busy due to high demand. Please wait a few seconds and try again."
                    ) from last_exc
                raise GeminiAPIError(
                    "Unable to complete AI analysis with the Gemini service right now. Please try again shortly."
                ) from last_exc

        raise GeminiAPIError(
            "Unable to complete AI analysis with the Gemini service right now. Please try again shortly."
        ) from last_exc
