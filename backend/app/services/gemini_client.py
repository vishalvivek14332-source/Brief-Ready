import logging
import random
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx
from config.settings import settings
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

logger = logging.getLogger(__name__)

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class GeminiConfigurationError(Exception):
    """Raised when the Gemini API key is not configured."""


class GeminiAPIError(Exception):
    """Raised when the Gemini API request fails."""


class GeminiTimeoutError(GeminiAPIError):
    """Raised when the Gemini API request or analysis deadline times out."""


class GeminiTruncatedResponseError(GeminiAPIError):
    """Raised when the Gemini response is truncated due to output token limits."""

    def __init__(self, message: str, partial_text: str = "") -> None:
        super().__init__(message)
        self.partial_text = partial_text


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

    @staticmethod
    def _prepare_response_schema(response_schema):
        """Convert Pydantic models to a Gemini-compatible JSON schema without default keys."""
        if response_schema is None:
            return None

        def _strip_defaults(obj):
            if isinstance(obj, dict):
                return {
                    k: _strip_defaults(v)
                    for k, v in obj.items()
                    if k != "default"
                }
            if isinstance(obj, list):
                return [_strip_defaults(item) for item in obj]
            return obj

        if hasattr(response_schema, "model_json_schema"):
            schema_dict = _strip_defaults(response_schema.model_json_schema())
        elif isinstance(response_schema, dict):
            schema_dict = _strip_defaults(response_schema)
        else:
            return response_schema

        props = schema_dict.get("properties")
        if isinstance(props, dict) and "confirmed_requirements" in props:
            # Remove backend-computed fields from the LLM output schema
            props.pop("project_brief", None)
            props.pop("analysis_type", None)
            required = list(schema_dict.get("required") or [])
            for field_name in (
                "confirmed_requirements",
                "unclear_requirements",
                "contradictions",
                "missing_requirements",
                "vague_terms",
                "deliverables",
                "clarification_questions",
            ):
                if field_name in props and field_name not in required:
                    required.append(field_name)
            schema_dict["required"] = required

        return schema_dict

    @staticmethod
    def _is_truncated_response(response) -> bool:
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            finish_reason = getattr(candidate, "finish_reason", None)
            if finish_reason is None:
                continue
            reason_str = str(getattr(finish_reason, "name", finish_reason)).upper()
            if "MAX_TOKENS" in reason_str:
                return True
        return False

    @staticmethod
    def _extract_retry_after_seconds(exc: Exception) -> float | None:
        """Parse Retry-After header (seconds or HTTP-date) if exposed on the exception."""
        response = getattr(exc, "response", None)
        headers = getattr(response, "headers", None)
        if not headers:
            return None
        raw = headers.get("retry-after") or headers.get("Retry-After")
        if not raw:
            return None
        raw_str = str(raw).strip()
        try:
            val = float(raw_str)
            return max(0.0, val)
        except ValueError:
            pass
        try:
            dt = parsedate_to_datetime(raw_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            delta = (dt - datetime.now(UTC)).total_seconds()
            return max(0.0, delta)
        except (TypeError, ValueError, OverflowError):
            return None

    def _compute_backoff_seconds(
        self, attempt: int, exc: Exception, max_backoff: float = 8.0
    ) -> float:
        """Compute bounded exponential backoff with jitter, respecting Retry-After when present."""
        retry_after = self._extract_retry_after_seconds(exc)
        if retry_after is not None:
            return min(retry_after, max_backoff)
        exp_delay = self.retry_backoff_seconds * (2 ** (attempt - 1))
        jitter = random.uniform(0.0, 0.5 * exp_delay)
        return min(exp_delay + jitter, max_backoff)

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        deadline_monotonic: float | None = None,
        max_output_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = 42,
        response_schema=None,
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
                prepared_schema = self._prepare_response_schema(response_schema)
                gen_config_kwargs = {
                    "system_instruction": system_prompt,
                    "response_mime_type": "application/json",
                    "temperature": temperature,
                }
                if seed is not None:
                    gen_config_kwargs["seed"] = seed
                if max_output_tokens is not None:
                    gen_config_kwargs["max_output_tokens"] = max_output_tokens
                if prepared_schema is not None:
                    gen_config_kwargs["response_schema"] = prepared_schema

                try:
                    response = client.models.generate_content(
                        model=self.model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(**gen_config_kwargs),
                    )
                except (genai_errors.APIError, ValueError) as param_exc:
                    is_api_400 = isinstance(param_exc, genai_errors.APIError) and getattr(
                        param_exc, "code", None
                    ) == 400
                    is_param_rejection = isinstance(param_exc, ValueError) or is_api_400
                    if not is_param_rejection:
                        raise

                    if "seed" in gen_config_kwargs:
                        logger.warning(
                            "Gemini seed fallback triggered (retaining response_schema): model=%s attempt=%d/%d status_code=%s exception_type=%s",
                            self.model,
                            attempt,
                            self.max_attempts,
                            getattr(param_exc, "code", None),
                            type(param_exc).__name__,
                        )
                        gen_config_kwargs.pop("seed", None)
                        try:
                            response = client.models.generate_content(
                                model=self.model,
                                contents=user_prompt,
                                config=types.GenerateContentConfig(**gen_config_kwargs),
                            )
                        except (genai_errors.APIError, ValueError) as schema_exc:
                            schema_is_400 = isinstance(
                                schema_exc, genai_errors.APIError
                            ) and getattr(schema_exc, "code", None) == 400
                            if "response_schema" in gen_config_kwargs and (
                                isinstance(schema_exc, ValueError) or schema_is_400
                            ):
                                logger.warning(
                                    "Gemini schema fallback triggered: model=%s attempt=%d/%d status_code=%s exception_type=%s",
                                    self.model,
                                    attempt,
                                    self.max_attempts,
                                    getattr(schema_exc, "code", None),
                                    type(schema_exc).__name__,
                                )
                                gen_config_kwargs.pop("response_schema", None)
                                response = client.models.generate_content(
                                    model=self.model,
                                    contents=user_prompt,
                                    config=types.GenerateContentConfig(**gen_config_kwargs),
                                )
                            else:
                                raise
                    elif "response_schema" in gen_config_kwargs:
                        logger.warning(
                            "Gemini schema fallback triggered: model=%s attempt=%d/%d status_code=%s exception_type=%s",
                            self.model,
                            attempt,
                            self.max_attempts,
                            getattr(param_exc, "code", None),
                            type(param_exc).__name__,
                        )
                        gen_config_kwargs.pop("response_schema", None)
                        response = client.models.generate_content(
                            model=self.model,
                            contents=user_prompt,
                            config=types.GenerateContentConfig(**gen_config_kwargs),
                        )
                    else:
                        raise

                text = getattr(response, "text", None)
                if self._is_truncated_response(response):
                    raise GeminiTruncatedResponseError(
                        "Gemini response was truncated because it reached the maximum output token limit.",
                        partial_text=text if isinstance(text, str) else "",
                    )
                if not text or not isinstance(text, str):
                    raise GeminiAPIError("Gemini returned an empty or unreadable response.")
                return text
            except GeminiTruncatedResponseError:
                raise
            except GeminiAPIError:
                raise
            except (
                genai_errors.APIError,
                httpx.HTTPError,
                TimeoutError,
                ConnectionError,
                OSError,
                ValueError,
                TypeError,
                RuntimeError,
            ) as exc:
                last_exc = exc
                status_code = getattr(exc, "code", None)
                api_status = getattr(exc, "status", None)
                exc_type = type(exc).__name__
                is_retryable = attempt < self.max_attempts and self._is_transient_error(exc)
                sleep_seconds = (
                    self._compute_backoff_seconds(attempt, exc) if is_retryable else 0.0
                )
                deadline_exhausted = False
                if is_retryable and deadline_monotonic is not None:
                    remaining_after_error = deadline_monotonic - time.monotonic()
                    if remaining_after_error <= sleep_seconds + 1.0:
                        deadline_exhausted = True

                will_retry = is_retryable and not deadline_exhausted
                log_fn = logger.warning if will_retry else logger.error
                log_fn(
                    "Gemini API call failed: model=%s attempt=%d/%d status_code=%s api_status=%s exception_type=%s will_retry=%s",
                    self.model,
                    attempt,
                    self.max_attempts,
                    status_code,
                    api_status,
                    exc_type,
                    will_retry,
                )

                if will_retry:
                    time.sleep(sleep_seconds)
                    continue
                if is_retryable and deadline_exhausted:
                    if self._is_timeout_error(exc):
                        raise GeminiTimeoutError(
                            "The Gemini AI service timed out while analyzing the request. Please try again."
                        ) from last_exc
                    raise GeminiAPIError(
                        "The Gemini AI service did not respond within the allowed time budget. Please try again."
                    ) from last_exc
                if self._is_timeout_error(exc):
                    raise GeminiTimeoutError(
                        "The Gemini AI service timed out while analyzing the request. Please try again."
                    ) from last_exc
                if isinstance(exc, genai_errors.APIError) and status_code == 429:
                    raise GeminiAPIError(
                        "Gemini AI rate limit or quota was exceeded. Please wait a few seconds and try again."
                    ) from last_exc
                if isinstance(exc, genai_errors.APIError) and status_code == 503:
                    raise GeminiAPIError(
                        "The Gemini AI service is temporarily busy due to high demand. Please wait a few seconds and try again."
                    ) from last_exc
                raise GeminiAPIError(
                    "Unable to complete AI analysis with the Gemini service right now. Please try again shortly."
                ) from last_exc

        raise GeminiAPIError(
            "Unable to complete AI analysis with the Gemini service right now. Please try again shortly."
        ) from last_exc
