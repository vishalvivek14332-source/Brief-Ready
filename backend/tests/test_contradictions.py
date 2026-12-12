from app.validators import validate_analysis_payload

from tests.test_validator import CLEAR_CLIENT_REQUEST, _valid_payload

STATIC_VS_POSTGRES_REQUEST = (
    "Build a 100% static HTML-only website with zero backend or database, "
    "and also include user login accounts stored in PostgreSQL. Budget is $500."
)

NO_BACKEND_VS_CHAT_REQUEST = (
    "We want a pure frontend site with no backend server, "
    "plus real-time multi-user chat with message history."
)

CONTRADICTORY_PRICING_REQUEST = (
    "The platform must be 100% free for all users with no payment processing, "
    "and users must pay a $20 monthly subscription via Stripe checkout."
)


def test_static_html_vs_postgres_contradiction_rejects_confirmed_and_deliverables():
    payload = {
        "project_title": "Website with Conflicting Architecture",
        "project_overview": "Client requested conflicting static and database-backed features; architecture To be confirmed.",
        "confirmed_requirements": [
            {
                "requirement": "100% static HTML-only website with zero backend or database",
                "evidence": "100% static HTML-only website with zero backend or database",
                "category": "technical",
                "explanation": "Explicitly stated.",
            },
            {
                "requirement": "User login accounts stored in PostgreSQL",
                "evidence": "user login accounts stored in PostgreSQL",
                "category": "functional",
                "explanation": "Explicitly stated.",
            },
        ],
        "unclear_requirements": [
            {
                "requirement": "Contradiction: Static HTML-only vs PostgreSQL user logins",
                "evidence": "100% static HTML-only website with zero backend or database, and also include user login accounts stored in PostgreSQL",
                "ambiguity": "Mutually exclusive requirements: PostgreSQL user accounts require a backend and database.",
                "clarification_needed": "Confirm whether the site should be static HTML or backend-driven with PostgreSQL.",
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "100% static HTML-only website",
                "source_requirement": "100% static HTML-only website with zero backend or database",
                "status": "pending",
            }
        ],
        "clarification_questions": [
            {
                "question": "Should we build a static HTML site without logins, or a backend-enabled app with PostgreSQL?",
                "priority": "high",
                "reason": "Resolves mutually exclusive technical constraints.",
                "related_requirement": "Contradiction: Static HTML-only vs PostgreSQL user logins",
            }
        ],
    }

    result, errors = validate_analysis_payload(payload, STATIC_VS_POSTGRES_REQUEST)
    assert result is None
    assert any("contradictory unclear requirement" in e for e in errors)


def test_no_backend_vs_realtime_chat_properly_classified_passes():
    payload = {
        "project_title": "Site with Unresolved Architecture Conflict",
        "project_overview": "Conflicting no-backend and real-time chat requirements are To be confirmed.",
        "confirmed_requirements": [],
        "unclear_requirements": [
            {
                "requirement": "Contradiction: No-backend constraint vs real-time multi-user chat",
                "evidence": "pure frontend site with no backend server, plus real-time multi-user chat with message history",
                "ambiguity": "Incompatible requirements: real-time multi-user chat with persistent history requires backend infrastructure.",
                "clarification_needed": "Clarify whether to drop real-time chat or allow a backend/managed real-time service.",
            }
        ],
        "missing_requirements": [
            {
                "field": "Budget",
                "reason": "No budget was provided.",
                "importance": "high",
            }
        ],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [
            {
                "question": "Can we use a backend or real-time service for multi-user chat, or should chat be removed to keep it frontend-only?",
                "priority": "high",
                "reason": "Essential to resolve incompatible architecture requirements.",
                "related_requirement": "Contradiction: No-backend constraint vs real-time multi-user chat",
            }
        ],
    }

    result, errors = validate_analysis_payload(payload, NO_BACKEND_VS_CHAT_REQUEST)
    assert errors == []
    assert result is not None
    assert result.confirmed_requirements == []
    assert result.deliverables == []
    assert result.clarification_questions[0].priority == "high"


def test_contradictory_payment_and_pricing_rejects_confirmed_payment():
    payload = {
        "project_title": "Platform with Conflicting Pricing Rules",
        "project_overview": "Pricing and payment requirements conflict and are To be confirmed.",
        "confirmed_requirements": [
            {
                "requirement": "Stripe monthly subscription checkout",
                "evidence": "users must pay a $20 monthly subscription via Stripe checkout",
                "category": "functional",
                "explanation": "Explicitly stated.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Contradiction: Free platform with no payments vs $20 Stripe subscription",
                "evidence": "100% free for all users with no payment processing, and users must pay a $20 monthly subscription via Stripe checkout",
                "ambiguity": "Mutually exclusive pricing and payment requirements.",
                "clarification_needed": "Confirm whether the platform is free without payments or paid via Stripe.",
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [
            {
                "question": "Should the platform have no payment processing, or require a $20/month Stripe subscription?",
                "priority": "high",
                "reason": "Needed to define billing scope.",
                "related_requirement": "Contradiction: Free platform with no payments vs $20 Stripe subscription",
            }
        ],
    }

    result, errors = validate_analysis_payload(payload, CONTRADICTORY_PRICING_REQUEST)
    assert result is None
    assert any("contradictory unclear requirement" in e for e in errors)


def test_normal_request_without_contradictions_still_passes():
    result, errors = validate_analysis_payload(_valid_payload(), CLEAR_CLIENT_REQUEST)
    assert errors == []
    assert result is not None
    assert len(result.confirmed_requirements) == 4
    assert len(result.deliverables) == 2


def test_scheduling_conflict_feature_does_not_trigger_false_positive():
    source = (
        "We need a booking app that detects scheduling conflict between appointments "
        "and sends email reminders."
    )
    payload = {
        "project_title": "Booking App with Conflict Detection",
        "project_overview": "Booking app that detects scheduling conflicts and sends email reminders.",
        "confirmed_requirements": [
            {
                "requirement": "Detect scheduling conflict between appointments",
                "evidence": "detects scheduling conflict between appointments",
                "category": "functional",
                "explanation": "Explicitly requested feature.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Email reminder conflict notification timing",
                "evidence": "detects scheduling conflict between appointments",
                "ambiguity": "Unclear when scheduling conflict alerts should be sent.",
                "clarification_needed": "Specify notification timing.",
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "Scheduling conflict detection module",
                "source_requirement": "Detect scheduling conflict between appointments",
                "status": "pending",
            }
        ],
        "clarification_questions": [],
    }
    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    assert len(result.confirmed_requirements) == 1
    assert len(result.deliverables) == 1


def test_appointment_overlap_and_calendar_conflict_passes():
    source = (
        "Build a clinic scheduler that flags appointment overlap and calendar conflict "
        "warnings for doctors."
    )
    payload = {
        "project_title": "Clinic Scheduler",
        "project_overview": "Clinic scheduler flagging appointment overlap and calendar conflicts.",
        "confirmed_requirements": [
            {
                "requirement": "Flag appointment overlap and calendar conflict warnings",
                "evidence": "flags appointment overlap and calendar conflict warnings",
                "category": "functional",
                "explanation": "Explicitly requested.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Calendar conflict display behaviour",
                "evidence": "flags appointment overlap and calendar conflict warnings",
                "ambiguity": "Unclear whether calendar conflict warnings block booking or only warn.",
                "clarification_needed": "Clarify hard block vs warning.",
            }
        ],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [],
        "clarification_questions": [],
    }
    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    assert len(result.confirmed_requirements) == 1
