import hashlib
import inspect
import re
import threading
import time
from collections import OrderedDict

from config.settings import settings

from app.prompts import (
    PROMPT_VERSION,
    SCHEMA_VERSION,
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


class AnalysisValidationError(Exception):
    """Raised when AI output fails schema or deterministic evidence validation."""

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []


class _InFlightCall:
    """Coordination slot for single-flight deduplication of identical concurrent misses."""

    def __init__(self) -> None:
        self.event = threading.Event()
        self.result: AnalysisResult | None = None
        self.error: Exception | None = None


class AnalysisService:
    """Coordinates Gemini requirement analysis and deterministic validation."""

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        deadline_seconds: float | None = None,
        cache_max_entries: int = 128,
    ) -> None:
        self.gemini_client = gemini_client or GeminiClient()
        self.deadline_seconds = (
            deadline_seconds
            if deadline_seconds is not None
            else settings.ANALYSIS_DEADLINE_SECONDS
        )
        self._cache_max_entries = max(0, cache_max_entries)
        self._cache_lock = threading.Lock()
        self._result_cache: OrderedDict[tuple, AnalysisResult] = OrderedDict()
        self._inflight: dict[tuple, _InFlightCall] = {}

    def _build_cache_key(
        self,
        user_id: int | str,
        request_text: str,
        analysis_type: str,
        mode_cfg: dict | None = None,
    ) -> tuple:
        cfg = mode_cfg or get_analysis_mode_config(analysis_type)
        # Preserve original casing so case-sensitive verbatim evidence remains exact
        normalized_input = re.sub(r"\s+", " ", request_text).strip()
        input_hash = hashlib.sha256(normalized_input.encode("utf-8")).hexdigest()
        model_name = getattr(self.gemini_client, "model", settings.GEMINI_MODEL)
        return (
            str(user_id),
            input_hash,
            analysis_type,
            model_name,
            PROMPT_VERSION,
            SCHEMA_VERSION,
            cfg.get("max_output_tokens"),
            cfg.get("temperature"),
            cfg.get("seed"),
        )

    def _call_gemini(
        self,
        prompt: str,
        deadline_monotonic: float,
        max_output_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = 42,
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
        if "seed" in params and seed is not None:
            kwargs["seed"] = seed
        if "response_schema" in params and response_schema is not None:
            kwargs["response_schema"] = response_schema
        return self.gemini_client.generate_json(SYSTEM_PROMPT, prompt, **kwargs)

    def analyze_request(
        self,
        request_text: str,
        analysis_type: str = "standard",
        user_id: int | str | None = None,
    ) -> AnalysisResult:
        """Analyze a client request using the selected depth mode and return a validated AnalysisResult."""
        mode_cfg = get_analysis_mode_config(analysis_type)
        cache_key = (
            self._build_cache_key(user_id, request_text, analysis_type, mode_cfg)
            if user_id is not None and self._cache_max_entries > 0
            else None
        )
        inflight_slot: _InFlightCall | None = None
        is_leader = True

        if cache_key is not None:
            with self._cache_lock:
                cached = self._result_cache.get(cache_key)
                if cached is not None:
                    self._result_cache.move_to_end(cache_key)
                    return cached.model_copy(deep=True)
                existing_inflight = self._inflight.get(cache_key)
                if existing_inflight is not None:
                    inflight_slot = existing_inflight
                    is_leader = False
                else:
                    inflight_slot = _InFlightCall()
                    self._inflight[cache_key] = inflight_slot

        if not is_leader and inflight_slot is not None:
            completed = inflight_slot.event.wait(timeout=self.deadline_seconds)
            if not completed:
                raise GeminiTimeoutError(
                    "The AI analysis timed out while waiting for an identical request. Please try again."
                )
            if inflight_slot.result is not None:
                return inflight_slot.result.model_copy(deep=True)
            if inflight_slot.error is not None:
                raise inflight_slot.error

        try:
            final_result = self._execute_analysis(request_text, analysis_type, mode_cfg)
            if cache_key is not None:
                with self._cache_lock:
                    self._result_cache[cache_key] = final_result.model_copy(deep=True)
                    if len(self._result_cache) > self._cache_max_entries:
                        self._result_cache.popitem(last=False)
            if inflight_slot is not None:
                inflight_slot.result = final_result
            return final_result
        except Exception as exc:
            if inflight_slot is not None:
                inflight_slot.error = exc
            raise
        finally:
            if is_leader and cache_key is not None and inflight_slot is not None:
                with self._cache_lock:
                    self._inflight.pop(cache_key, None)
                inflight_slot.event.set()

    def _execute_analysis(
        self,
        request_text: str,
        analysis_type: str,
        mode_cfg: dict,
    ) -> AnalysisResult:
        """Execute Gemini analysis and controlled correction retry within deadline."""
        deadline = time.monotonic() + self.deadline_seconds
        user_prompt = build_analysis_user_prompt(request_text, analysis_type=analysis_type)
        truncated_initial = False
        try:
            raw_output = self._call_gemini(
                user_prompt,
                deadline,
                max_output_tokens=mode_cfg["max_output_tokens"],
                temperature=mode_cfg["temperature"],
                seed=mode_cfg.get("seed", 42),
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
                seed=mode_cfg.get("seed", 42),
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
