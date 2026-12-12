import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
import pytest
from app.services.analysis_service import AnalysisService, AnalysisValidationError
from app.services.gemini_client import GeminiAPIError, GeminiClient, GeminiTimeoutError
from app.validators import validate_analysis_payload, validate_consistency_invariants
from google.genai import errors as genai_errors


def _api_error(code: int, status: str, retry_after: str | None = None):
    err = genai_errors.APIError(
        code=code,
        response_json={"error": {"code": code, "status": status, "message": "upstream"}},
    )
    if retry_after is not None:
        err.response = SimpleNamespace(headers={"Retry-After": retry_after})
    return err


def test_503_followed_by_success_recovers_with_backoff():
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = [
        _api_error(503, "UNAVAILABLE"),
        SimpleNamespace(text='{"ok": true}', candidates=[]),
    ]
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ) as mock_sleep:
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        out = client.generate_json("sys", "req")

    assert out == '{"ok": true}'
    assert fake_sdk.models.generate_content.call_count == 2
    assert mock_sleep.call_count == 1
    assert 1.5 <= mock_sleep.call_args[0][0] <= 2.25


def test_503_exhausted_raises_distinct_busy_error():
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _api_error(503, "UNAVAILABLE")
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ):
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiAPIError, match="temporarily busy due to high demand"):
            client.generate_json("sys", "req")
    assert fake_sdk.models.generate_content.call_count == 3


def test_429_exhausted_raises_distinct_rate_limit_error_and_respects_retry_after():
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _api_error(
        429, "RESOURCE_EXHAUSTED", retry_after="4"
    )
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ) as mock_sleep:
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiAPIError, match="rate limit or quota was exceeded"):
            client.generate_json("sys", "req")
    assert fake_sdk.models.generate_content.call_count == 3
    assert mock_sleep.call_args_list[0][0][0] == 4.0


def test_504_and_timeout_raise_gemini_timeout_error():
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = httpx.ReadTimeout("timed out")
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ):
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiTimeoutError):
            client.generate_json("sys", "req")


@pytest.mark.parametrize("code,status", [(401, "UNAUTHENTICATED"), (403, "PERMISSION_DENIED")])
def test_non_retryable_auth_errors_fail_immediately_without_sleep(code: int, status: str):
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _api_error(code, status)
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ) as mock_sleep:
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiAPIError):
            client.generate_json("sys", "req")
    assert fake_sdk.models.generate_content.call_count == 1
    assert mock_sleep.call_count == 0


def test_retry_deadline_enforced_prevents_sleeping_past_budget():
    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _api_error(503, "UNAVAILABLE")
    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk), patch(
        "app.services.gemini_client.time.sleep"
    ) as mock_sleep:
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        with pytest.raises(GeminiAPIError, match="allowed time budget"):
            client.generate_json("sys", "req", deadline_monotonic=time.monotonic() + 1.8)
    assert fake_sdk.models.generate_content.call_count == 1
    assert mock_sleep.call_count == 0


def test_deduplication_and_consistency_invariants():
    source = (
        "Build a Smart Campus portal. Users must log in with university email. "
        "Users must view class schedules. Budget: $25,000."
    )
    payload = {
        "project_title": "Smart Campus Portal",
        "project_overview": "Smart Campus portal.",
        "confirmed_requirements": [
            {
                "requirement": "University email login",
                "evidence": "log in with university email",
                "category": "functional",
                "explanation": "Explicit login.",
            },
            {
                "requirement": "university email login.",
                "evidence": "Users must log in with university email.",
                "category": "functional",
                "explanation": "Duplicate entry.",
            },
            {
                "requirement": "View class schedules",
                "evidence": "view class schedules",
                "category": "functional",
                "explanation": "Distinct schedule feature.",
            },
            {
                "requirement": "Budget: $25,000",
                "evidence": "Budget: $25,000.",
                "category": "constraint",
                "explanation": "Explicit budget.",
            },
            {
                "requirement": "Hosting platform details",
                "evidence": "Smart Campus portal",
                "category": "technical",
                "explanation": "Overlaps with unclear item.",
            },
        ],
        "unclear_requirements": [
            {
                "requirement": "Hosting platform details",
                "evidence": "Smart Campus portal",
                "ambiguity": "No host specified.",
                "clarification_needed": "Specify cloud provider.",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "medium",
            },
            {
                "requirement": "hosting platform details",
                "evidence": "Smart Campus portal",
                "ambiguity": "Duplicate unclear.",
                "clarification_needed": "Specify cloud provider.",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "medium",
            },
        ],
        "contradictions": [],
        "missing_requirements": [
            {"field": "Budget", "reason": "No budget given", "importance": "high"},
            {"field": "Deadline", "reason": "No deadline given", "importance": "high"},
            {"field": "deadline", "reason": "Duplicate missing", "importance": "high"},
        ],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }

    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    # Duplicate "university email login" merged; overlapping "Hosting platform details" kept only in unclear
    assert len(result.confirmed_requirements) == 3
    assert len(result.unclear_requirements) == 1
    # Explicit "Budget" dropped from missing; duplicate "deadline" merged -> only Deadline remains
    assert [m.field for m in result.missing_requirements] == ["Deadline"]
    assert validate_consistency_invariants(result) == []


class _CountingFakeGemini:
    def __init__(self, payload: dict):
        self.payload = payload
        self.model = "gemini-3.5-flash-lite"
        self.calls = 0

    def is_configured(self) -> bool:
        return True

    def generate_json(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
        self.calls += 1
        return json.dumps(self.payload)


def test_user_scoped_repeatability_cache_isolates_users_and_skips_failures():
    source = "Build a Smart Campus portal with student login and timetable view."
    valid_payload = {
        "project_title": "Smart Campus",
        "project_overview": "Campus portal.",
        "confirmed_requirements": [
            {
                "requirement": "Student login",
                "evidence": "student login",
                "category": "functional",
                "explanation": "Explicit.",
            }
        ],
        "unclear_requirements": [],
        "contradictions": [],
        "missing_requirements": [
            {"field": "Budget", "reason": "Missing budget.", "importance": "high"}
        ],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }
    gemini = _CountingFakeGemini(valid_payload)
    svc = AnalysisService(gemini_client=gemini)

    r1 = svc.analyze_request(source, analysis_type="standard", user_id=1)
    r2 = svc.analyze_request(source, analysis_type="standard", user_id=1)
    assert gemini.calls == 1
    assert len(r1.confirmed_requirements) == len(r2.confirmed_requirements) == 1

    # Different user must NOT reuse User 1's cached result
    svc.analyze_request(source, analysis_type="standard", user_id=2)
    assert gemini.calls == 2

    # Failed analysis must NEVER be cached
    bad_payload = {
        **valid_payload,
        "confirmed_requirements": [
            {
                "requirement": "Ghost feature",
                "evidence": "totally fabricated quote",
                "category": "functional",
                "explanation": "Bad.",
            }
        ],
    }
    bad_gemini = _CountingFakeGemini(bad_payload)
    bad_svc = AnalysisService(gemini_client=bad_gemini)
    with pytest.raises(AnalysisValidationError):
        bad_svc.analyze_request(source, analysis_type="standard", user_id=1)
    with pytest.raises(AnalysisValidationError):
        bad_svc.analyze_request(source, analysis_type="standard", user_id=1)
    assert bad_gemini.calls == 4  # 2 attempts * 2 uncached calls


def test_cache_key_preserves_casing_and_includes_sampling_config():
    source_upper = "Build a Smart Campus Portal with Student Login."
    source_lower = "build a smart campus portal with student login."
    payload = {
        "project_title": "Smart Campus",
        "project_overview": "Campus portal.",
        "confirmed_requirements": [
            {
                "requirement": "Student Login",
                "evidence": "Student Login",
                "category": "functional",
                "explanation": "Explicit.",
            }
        ],
        "unclear_requirements": [],
        "contradictions": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }
    gemini = _CountingFakeGemini(payload)
    svc = AnalysisService(gemini_client=gemini)

    svc.analyze_request(source_upper, analysis_type="standard", user_id=1)
    svc.analyze_request(source_lower, analysis_type="standard", user_id=1)
    assert gemini.calls == 2  # Different casing must not share cache key

    k1 = svc._build_cache_key(
        1, source_upper, "standard", {"max_output_tokens": 8192, "temperature": 0.0, "seed": 42}
    )
    k2 = svc._build_cache_key(
        1, source_upper, "standard", {"max_output_tokens": 8192, "temperature": 0.2, "seed": 42}
    )
    k3 = svc._build_cache_key(
        1, source_upper, "standard", {"max_output_tokens": 8192, "temperature": 0.0, "seed": 99}
    )
    assert len({k1, k2, k3}) == 3


def test_single_flight_concurrent_cache_misses_execute_once():
    source = "Build a Smart Campus portal with student login and timetable view."
    payload = {
        "project_title": "Smart Campus",
        "project_overview": "Campus portal.",
        "confirmed_requirements": [
            {
                "requirement": "Student login",
                "evidence": "student login",
                "category": "functional",
                "explanation": "Explicit.",
            }
        ],
        "unclear_requirements": [],
        "contradictions": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }

    class _SlowGemini:
        def __init__(self):
            self.model = "gemini-3.5-flash-lite"
            self.calls = 0
            self.lock = threading.Lock()

        def is_configured(self) -> bool:
            return True

        def generate_json(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
            with self.lock:
                self.calls += 1
            time.sleep(0.08)
            return json.dumps(payload)

    slow_gemini = _SlowGemini()
    svc = AnalysisService(gemini_client=slow_gemini)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(
                lambda _: svc.analyze_request(source, analysis_type="standard", user_id=7),
                range(4),
            )
        )

    assert slow_gemini.calls == 1
    assert len(results) == 4
    assert all(len(r.confirmed_requirements) == 1 for r in results)


def test_single_flight_releases_waiters_on_failure():
    source = "Build a Smart Campus portal with student login."

    class _FailingSlowGemini:
        def __init__(self):
            self.model = "gemini-3.5-flash-lite"
            self.calls = 0
            self.lock = threading.Lock()

        def is_configured(self) -> bool:
            return True

        def generate_json(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
            with self.lock:
                self.calls += 1
            time.sleep(0.05)
            return "{not valid json"

    svc = AnalysisService(gemini_client=_FailingSlowGemini())

    def _call(_):
        with pytest.raises(AnalysisValidationError):
            svc.analyze_request(source, analysis_type="standard", user_id=9)
        return "raised"

    with ThreadPoolExecutor(max_workers=3) as pool:
        outcomes = list(pool.map(_call, range(3)))

    assert outcomes == ["raised", "raised", "raised"]


def test_seed_rejection_retries_without_seed_while_retaining_response_schema():
    from app.schemas import AnalysisResult

    recorded_configs = []

    def _fake_generate(model=None, contents=None, config=None):
        recorded_configs.append(config)
        if len(recorded_configs) == 1:
            raise _api_error(400, "INVALID_ARGUMENT")
        return SimpleNamespace(text='{"ok": true}', candidates=[])

    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _fake_generate

    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk):
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        out = client.generate_json(
            "sys",
            "req",
            seed=42,
            response_schema=AnalysisResult,
        )

    assert out == '{"ok": true}'
    assert len(recorded_configs) == 2
    assert recorded_configs[0].seed == 42
    assert recorded_configs[0].response_schema is not None
    assert recorded_configs[1].seed is None
    assert recorded_configs[1].response_schema is not None


def test_seed_and_schema_fallback_drops_schema_only_when_independently_rejected():
    from app.schemas import AnalysisResult

    recorded_configs = []

    def _fake_generate(model=None, contents=None, config=None):
        recorded_configs.append(config)
        if len(recorded_configs) <= 2:
            raise _api_error(400, "INVALID_ARGUMENT")
        return SimpleNamespace(text='{"ok": true}', candidates=[])

    fake_sdk = MagicMock()
    fake_sdk.models.generate_content.side_effect = _fake_generate

    with patch("app.services.gemini_client.genai.Client", return_value=fake_sdk):
        client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
        out = client.generate_json(
            "sys",
            "req",
            seed=42,
            response_schema=AnalysisResult,
        )

    assert out == '{"ok": true}'
    assert len(recorded_configs) == 3
    assert recorded_configs[0].seed == 42 and recorded_configs[0].response_schema is not None
    assert recorded_configs[1].seed is None and recorded_configs[1].response_schema is not None
    assert recorded_configs[2].seed is None and recorded_configs[2].response_schema is None


def test_confirmed_prefix_does_not_drop_missing_and_unclear_merges_evidence():
    source = (
        "Use Security headers on all responses. "
        "The app should have fast loading and quick loading."
    )
    payload = {
        "project_title": "Security Portal",
        "project_overview": "Portal with security headers.",
        "confirmed_requirements": [
            {
                "requirement": "Security headers",
                "evidence": "Security headers on all responses",
                "category": "technical",
                "explanation": "Explicit.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Fast loading performance",
                "evidence": "fast loading",
                "ambiguity": "No SLA.",
                "clarification_needed": "Provide ms target.",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "medium",
            },
            {
                "requirement": "fast loading performance",
                "evidence": "quick loading",
                "ambiguity": "Duplicate unclear item.",
                "clarification_needed": "Provide ms target.",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "medium",
            },
        ],
        "contradictions": [],
        "missing_requirements": [
            {
                "field": "Security",
                "reason": "Authentication and encryption requirements are missing.",
                "importance": "high",
            }
        ],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }

    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    # Confirmed "Security headers" must NOT remove missing "Security"
    assert [m.field for m in result.missing_requirements] == ["Security"]
    # Duplicate unclear requirement merges evidence_items
    assert len(result.unclear_requirements) == 1
    assert result.unclear_requirements[0].evidence_items == ["fast loading", "quick loading"]


def test_retry_after_http_date_header_parsed():
    future_dt = datetime.now(UTC) + timedelta(seconds=3)
    http_date = format_datetime(future_dt, usegmt=True)
    err = _api_error(429, "RESOURCE_EXHAUSTED", retry_after=http_date)
    parsed = GeminiClient._extract_retry_after_seconds(err)
    assert parsed is not None
    assert 0.0 <= parsed <= 4.0


def test_retry_after_deterministic_http_date_timezone_and_delay():
    fixed_now = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)

    class _FrozenDateTime:
        @staticmethod
        def now(tz=None):
            return fixed_now if tz is None else fixed_now.astimezone(tz)

    client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
    gmt_err = _api_error(
        429, "RESOURCE_EXHAUSTED", retry_after="Sat, 12 Dec 2026 12:00:05 GMT"
    )
    naive_err = _api_error(
        429, "RESOURCE_EXHAUSTED", retry_after="Sat, 12 Dec 2026 12:00:03"
    )
    past_err = _api_error(
        429, "RESOURCE_EXHAUSTED", retry_after="Sat, 12 Dec 2026 11:59:50 GMT"
    )

    with patch("app.services.gemini_client.datetime", _FrozenDateTime):
        assert GeminiClient._extract_retry_after_seconds(gmt_err) == 5.0
        assert client._compute_backoff_seconds(1, gmt_err) == 5.0
        assert GeminiClient._extract_retry_after_seconds(naive_err) == 3.0
        assert client._compute_backoff_seconds(1, naive_err) == 3.0
        assert GeminiClient._extract_retry_after_seconds(past_err) == 0.0
        assert client._compute_backoff_seconds(1, past_err) == 0.0
