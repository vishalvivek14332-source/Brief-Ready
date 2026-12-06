import inspect
import time

from app.prompts import (
    SYSTEM_PROMPT,
    build_analysis_user_prompt,
    build_correction_prompt,
    get_analysis_mode_config,
)
from app.schemas import AnalysisResult
from app.services.gemini_client import (
    GeminiClient,
    GeminiTimeoutError,
    GeminiTruncatedResponseError,
)
from app.validators import parse_json_response, validate_analysis_payload
from config.settings import settings


class AnalysisValidationError(Exception):
    """Raised when AI output fails schema or deterministic evidence validation."""

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []


class AnalysisService:
    """Coordinates Gemini requirement analysis and deterministic validation."""

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        deadline_seconds: float | None = None,
    ) -> None:
        self.gemini_client = gemini_client or GeminiClient()
        self.deadline_seconds = (
            deadline_seconds
            if deadline_seconds is not None
            else settings.ANALYSIS_DEADLINE_SECONDS
        )

    def _call_gemini(
        self,
        prompt: str,
        deadline_monotonic: float,
        max_output_tokens: int | None = None,
        temperature: float = 0.1,
        response_schema=None,
    ) -> str:
        sig = inspect.signature(self.gemini_client.generate_json)
        params = sig.parameters
        if "deadline_monotonic" not in params and time.monotonic() >= deadline_monotonic:
            raise GeminiTimeoutError(
                "The AI analysis timed out before completing. Please try again."
            )
        kwargs = {}
        if "deadline_monotonic" in params:
            kwargs["deadline_monotonic"] = deadline_monotonic
        if "max_output_tokens" in params and max_output_tokens is not None:
            kwargs["max_output_tokens"] = max_output_tokens
        if "temperature" in params:
            kwargs["temperature"] = temperature
        if "response_schema" in params and response_schema is not None:
            kwargs["response_schema"] = response_schema
        return self.gemini_client.generate_json(SYSTEM_PROMPT, prompt, **kwargs)

    def analyze_request(
        self, request_text: str, analysis_type: str = "standard"
    ) -> AnalysisResult:
        """Analyze a client request using the selected depth mode and return a validated AnalysisResult."""
        mode_cfg = get_analysis_mode_config(analysis_type)
        deadline = time.monotonic() + self.deadline_seconds
        user_prompt = build_analysis_user_prompt(request_text, analysis_type=analysis_type)
        truncated_initial = False
        try:
            raw_output = self._call_gemini(
                user_prompt,
                deadline,
                max_output_tokens=mode_cfg["max_output_tokens"],
                temperature=mode_cfg["temperature"],
                response_schema=AnalysisResult,
            )
            result, errors = self._parse_and_validate(raw_output, request_text)
        except GeminiTruncatedResponseError as exc:
            truncated_initial = True
            raw_output = exc.partial_text
            result = None
            errors = [str(exc)]

        if result is not None:
            result.analysis_type = analysis_type
            return result

        if deadline - time.monotonic() < 1.0:
            raise GeminiTimeoutError(
                "The AI analysis timed out before completing verification. Please try again."
            )

        # Controlled single retry to correct invalid JSON, truncated output, or ungrounded evidence
        retry_max_tokens = (
            max(mode_cfg["max_output_tokens"], 16384)
            if truncated_initial
            else mode_cfg["max_output_tokens"]
        )
        correction_prompt = build_correction_prompt(request_text, raw_output, errors)
        try:
            retry_output = self._call_gemini(
                correction_prompt,
                deadline,
                max_output_tokens=retry_max_tokens,
                temperature=mode_cfg["temperature"],
                response_schema=AnalysisResult,
            )
            retry_result, retry_errors = self._parse_and_validate(retry_output, request_text)
        except GeminiTruncatedResponseError as exc:
            retry_result = None
            retry_errors = [str(exc)]

        if retry_result is not None:
            retry_result.analysis_type = analysis_type
            return retry_result

        is_json_failure = any(
            marker in err.lower()
            for err in retry_errors
            for marker in ("invalid json", "truncated", "incomplete", "empty response")
        )
        if is_json_failure:
            raise AnalysisValidationError(
                "AI analysis returned incomplete or invalid JSON after retry. Please try again.",
                errors=retry_errors,
            )

        raise AnalysisValidationError(
            "AI analysis could not be verified against the original client request. Please try again.",
            errors=retry_errors,
        )

    @staticmethod
    def _parse_and_validate(
        raw_output: str, source_text: str
    ) -> tuple[AnalysisResult | None, list[str]]:
        parsed, parse_error = parse_json_response(raw_output)
        if parse_error or parsed is None:
            return None, [parse_error or "Failed to parse JSON."]

        return validate_analysis_payload(parsed, source_text)
