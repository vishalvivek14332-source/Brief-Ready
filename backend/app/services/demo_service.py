import logging
import threading
from typing import Any

from config.settings import settings

from app.services.analyses_service import AnalysesService
from app.services.auth_service import (
    AuthService,
    DuplicateEmailError,
    InvalidCredentialsError,
)

logger = logging.getLogger(__name__)


def _build_demo_sample_records() -> list[dict[str, Any]]:
    """Return deterministic, schema-valid demonstration analysis records for judges."""
    standard_source = (
        "We need a Smart Campus Event & Room Booking Portal for university students and staff. "
        "Students must sign in with their university email address, browse upcoming campus events, "
        "and reserve study rooms for 1-hour or 2-hour slots. "
        "Event organizers need a dashboard to approve room requests and export attendee lists as CSV. "
        "The interface should be mobile-friendly and fast."
    )
    standard_analysis = {
        "project_title": "[Demo Sample] Smart Campus Event & Room Booking Portal",
        "project_overview": (
            "[Demo Sample] Web portal for university students and staff to discover campus events, "
            "book study rooms, and manage organizer approvals."
        ),
        "confirmed_requirements": [
            {
                "requirement": "University email sign-in for students",
                "evidence": "Students must sign in with their university email address",
                "evidence_items": [
                    "Students must sign in with their university email address"
                ],
                "category": "functional",
                "explanation": "Explicitly specifies university email authentication for students.",
            },
            {
                "requirement": "Browse upcoming campus events",
                "evidence": "browse upcoming campus events",
                "evidence_items": ["browse upcoming campus events"],
                "category": "functional",
                "explanation": "Students must be able to view upcoming campus events.",
            },
            {
                "requirement": "Reserve study rooms in 1-hour or 2-hour slots",
                "evidence": "reserve study rooms for 1-hour or 2-hour slots",
                "evidence_items": ["reserve study rooms for 1-hour or 2-hour slots"],
                "category": "functional",
                "explanation": "Booking durations are explicitly constrained to 1-hour or 2-hour slots.",
            },
            {
                "requirement": "Organizer dashboard to approve room requests",
                "evidence": "Event organizers need a dashboard to approve room requests",
                "evidence_items": [
                    "Event organizers need a dashboard to approve room requests"
                ],
                "category": "functional",
                "explanation": "Organizers require an approval workflow for room bookings.",
            },
            {
                "requirement": "CSV export for attendee lists",
                "evidence": "export attendee lists as CSV",
                "evidence_items": ["export attendee lists as CSV"],
                "category": "functional",
                "explanation": "Explicitly requires CSV export of event attendee lists.",
            },
        ],
        "unclear_requirements": [
            {
                "requirement": "Performance and responsiveness target ('fast')",
                "evidence": "The interface should be mobile-friendly and fast.",
                "evidence_items": ["The interface should be mobile-friendly and fast."],
                "ambiguity": "No concrete latency, page-load time, or concurrency target is defined.",
                "clarification_needed": "What maximum page load time and concurrent user count should be supported?",
                "is_contradiction": False,
                "conflicting_requirements": [],
                "severity": "low",
            }
        ],
        "contradictions": [],
        "missing_requirements": [
            {
                "field": "Project Budget",
                "reason": "No budget range or hosting cost ceiling was provided.",
                "importance": "high",
            },
            {
                "field": "Launch Timeline",
                "reason": "No target launch date or academic semester deadline was specified.",
                "importance": "high",
            },
            {
                "field": "SSO / Identity Provider",
                "reason": "Unclear whether university email login requires campus SAML/OAuth SSO.",
                "importance": "medium",
            },
        ],
        "vague_terms": [
            {
                "term": "fast",
                "evidence": "The interface should be mobile-friendly and fast.",
                "evidence_items": ["The interface should be mobile-friendly and fast."],
                "why_vague": "Subjective performance adjective without measurable SLA (e.g., max page-load time under 2 seconds).",
            }
        ],
        "deliverables": [
            {
                "item": "Student Authentication & Event Discovery Module",
                "source_requirement": "University email sign-in for students",
            },
            {
                "item": "Study Room Slot Reservation System (1h / 2h)",
                "source_requirement": "Reserve study rooms in 1-hour or 2-hour slots",
            },
            {
                "item": "Organizer Approval Dashboard & CSV Attendee Export",
                "source_requirement": "Organizer dashboard to approve room requests",
            },
        ],
        "clarification_questions": [
            {
                "question": "Should student sign-in integrate with your university SSO (SAML/OAuth) or use standalone email/password accounts?",
                "priority": "high",
                "reason": "Determines authentication architecture and IT integration effort.",
                "related_requirement": "University email sign-in for students",
            },
            {
                "question": "What is the target launch date and total project budget?",
                "priority": "high",
                "reason": "Required for milestone planning and hosting selection.",
                "related_requirement": "Launch Timeline",
            },
            {
                "question": "What measurable page-load target defines 'fast' during peak registration periods?",
                "priority": "low",
                "reason": "Establishes acceptance criteria for performance testing.",
                "related_requirement": "Performance and responsiveness target ('fast')",
            },
        ],
        "project_brief": {
            "project_overview": (
                "[Demo Sample] Web portal for university students and staff to discover campus events, "
                "book study rooms, and manage organizer approvals."
            ),
            "confirmed_objectives": [
                "University email sign-in for students",
                "Browse upcoming campus events",
                "Reserve study rooms in 1-hour or 2-hour slots",
            ],
            "target_users": "University students and event organizers (staff)",
            "confirmed_functional_requirements": [
                "University email sign-in for students",
                "Browse upcoming campus events",
                "Reserve study rooms in 1-hour or 2-hour slots",
                "Organizer dashboard to approve room requests",
                "CSV export for attendee lists",
            ],
            "confirmed_non_functional_requirements": ["To be confirmed"],
            "scope_and_deliverables": [
                "Student Authentication & Event Discovery Module",
                "Study Room Slot Reservation System (1h / 2h)",
                "Organizer Approval Dashboard & CSV Attendee Export",
            ],
            "unclear_details": [
                "Performance and responsiveness target ('fast') (Ambiguity: No concrete latency target defined.)"
            ],
            "missing_information": [
                "Project Budget [HIGH]: No budget range or hosting cost ceiling was provided.",
                "Launch Timeline [HIGH]: No target launch date or academic semester deadline was specified.",
            ],
            "assumptions_requiring_confirmation": [
                "Should student sign-in integrate with your university SSO (SAML/OAuth) or use standalone email/password accounts?",
                "What is the target launch date and total project budget?",
            ],
        },
        "validation_warnings": [],
        "analysis_type": "standard",
    }

    conflict_source = (
        "Build an Enterprise Field Service App for technicians. "
        "Technicians must capture inspection checklists and customer signatures on mobile devices. "
        "The mobile app must operate 100% offline in remote areas with zero internet connectivity. "
        "At the same time, dispatchers require live real-time GPS tracking and instant cloud synchronization across all devices. "
        "The full production launch must happen in 2 weeks, although a mandatory 6-week enterprise security audit and pilot rollout is required before release."
    )
    conflict_analysis = {
        "project_title": "[Demo Sample] Enterprise Field Service App (With Requirement Conflicts)",
        "project_overview": (
            "[Demo Sample] Mobile field service application for technician inspections and dispatch tracking, "
            "containing architectural and timeline contradictions that require client resolution."
        ),
        "confirmed_requirements": [
            {
                "requirement": "Mobile inspection checklists and customer signature capture",
                "evidence": "Technicians must capture inspection checklists and customer signatures on mobile devices.",
                "evidence_items": [
                    "Technicians must capture inspection checklists and customer signatures on mobile devices."
                ],
                "category": "functional",
                "explanation": "Core technician workflow explicitly stated without contradiction.",
            }
        ],
        "unclear_requirements": [
            {
                "requirement": "Connectivity architecture: 100% offline vs. live real-time cloud sync",
                "evidence": "The mobile app must operate 100% offline in remote areas with zero internet connectivity.",
                "evidence_items": [
                    "The mobile app must operate 100% offline in remote areas with zero internet connectivity.",
                    "dispatchers require live real-time GPS tracking and instant cloud synchronization across all devices.",
                ],
                "ambiguity": "100% offline operation with zero connectivity cannot coexist with continuous live GPS tracking and instant cloud sync.",
                "clarification_needed": "Should the app use an offline-first queue that syncs once connectivity returns?",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {
                        "requirement": "100% offline operation with zero connectivity",
                        "evidence": "The mobile app must operate 100% offline in remote areas with zero internet connectivity.",
                    },
                    {
                        "requirement": "Live real-time GPS tracking and instant cloud sync",
                        "evidence": "dispatchers require live real-time GPS tracking and instant cloud synchronization across all devices.",
                    },
                ],
                "severity": "high",
            },
            {
                "requirement": "Release schedule: 2-week launch vs. 6-week pre-release security audit",
                "evidence": "The full production launch must happen in 2 weeks",
                "evidence_items": [
                    "The full production launch must happen in 2 weeks",
                    "mandatory 6-week enterprise security audit and pilot rollout is required before release.",
                ],
                "ambiguity": "A mandatory 6-week pre-release audit cannot finish before a 2-week production launch.",
                "clarification_needed": "Is the 2-week milestone for an internal prototype or is the production launch after the 6-week audit?",
                "is_contradiction": True,
                "conflicting_requirements": [
                    {
                        "requirement": "Full production launch in 2 weeks",
                        "evidence": "The full production launch must happen in 2 weeks",
                    },
                    {
                        "requirement": "Mandatory 6-week security audit and pilot before release",
                        "evidence": "mandatory 6-week enterprise security audit and pilot rollout is required before release.",
                    },
                ],
                "severity": "high",
            },
        ],
        "contradictions": [
            {
                "title": "Offline-Only Operation vs. Live Real-Time Cloud Sync",
                "category": "technology",
                "explanation": "A device operating with zero internet connectivity cannot transmit live real-time GPS updates or perform instant cloud synchronization.",
                "severity": "high",
                "evidence": [
                    "The mobile app must operate 100% offline in remote areas with zero internet connectivity.",
                    "dispatchers require live real-time GPS tracking and instant cloud synchronization across all devices.",
                ],
                "conflicting_requirements": [
                    {
                        "requirement": "100% offline operation with zero internet connectivity",
                        "evidence": "The mobile app must operate 100% offline in remote areas with zero internet connectivity.",
                    },
                    {
                        "requirement": "Live real-time GPS tracking and instant cloud synchronization",
                        "evidence": "dispatchers require live real-time GPS tracking and instant cloud synchronization across all devices.",
                    },
                ],
                "clarification_question": "Can we adopt an offline-first architecture that stores inspections locally and syncs GPS/records automatically when connectivity is restored?",
            },
            {
                "title": "2-Week Production Launch vs. 6-Week Pre-Release Audit",
                "category": "deadline",
                "explanation": "Requiring a 6-week security audit and pilot rollout before release makes a 2-week full production launch mathematically impossible.",
                "severity": "high",
                "evidence": [
                    "The full production launch must happen in 2 weeks",
                    "mandatory 6-week enterprise security audit and pilot rollout is required before release.",
                ],
                "conflicting_requirements": [
                    {
                        "requirement": "Full production launch in 2 weeks",
                        "evidence": "The full production launch must happen in 2 weeks",
                    },
                    {
                        "requirement": "Mandatory 6-week security audit and pilot rollout before release",
                        "evidence": "mandatory 6-week enterprise security audit and pilot rollout is required before release.",
                    },
                ],
                "clarification_question": "Does the 2-week deadline apply to an initial MVP for the pilot, with full production release following the 6-week audit?",
            },
        ],
        "missing_requirements": [
            {
                "field": "Target Mobile Platforms",
                "reason": "Client did not specify iOS, Android, or cross-platform support.",
                "importance": "high",
            },
            {
                "field": "Project Budget",
                "reason": "No budget range was specified.",
                "importance": "high",
            },
        ],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "Mobile Inspection Checklist & Signature Capture Module",
                "source_requirement": "Mobile inspection checklists and customer signature capture",
            }
        ],
        "clarification_questions": [
            {
                "question": "Can we adopt an offline-first architecture that stores inspections locally and syncs GPS/records automatically when connectivity is restored?",
                "priority": "high",
                "reason": "Resolves the contradiction between 100% offline mode and live cloud sync.",
                "related_requirement": "Connectivity architecture: 100% offline vs. live real-time cloud sync",
            },
            {
                "question": "Does the 2-week deadline apply to an initial pilot build, with production release after the 6-week security audit?",
                "priority": "high",
                "reason": "Resolves the conflicting 2-week and 6-week timeline statements.",
                "related_requirement": "Release schedule: 2-week launch vs. 6-week pre-release security audit",
            },
        ],
        "project_brief": {
            "project_overview": (
                "[Demo Sample] Mobile field service application for technician inspections and dispatch tracking, "
                "containing architectural and timeline contradictions that require client resolution."
            ),
            "confirmed_objectives": [
                "Mobile inspection checklists and customer signature capture"
            ],
            "target_users": "Field technicians and dispatchers (pending conflict resolution)",
            "confirmed_functional_requirements": [
                "Mobile inspection checklists and customer signature capture"
            ],
            "confirmed_non_functional_requirements": ["To be confirmed"],
            "scope_and_deliverables": [
                "Mobile Inspection Checklist & Signature Capture Module"
            ],
            "unclear_details": [
                "Connectivity architecture: 100% offline vs. live real-time cloud sync",
                "Release schedule: 2-week launch vs. 6-week pre-release security audit",
            ],
            "missing_information": [
                "Target Mobile Platforms [HIGH]: Client did not specify iOS, Android, or cross-platform support.",
                "Project Budget [HIGH]: No budget range was specified.",
            ],
            "assumptions_requiring_confirmation": [
                "Can we adopt an offline-first architecture that stores inspections locally and syncs GPS/records automatically when connectivity is restored?",
                "Does the 2-week deadline apply to an initial pilot build, with production release after the 6-week security audit?",
            ],
        },
        "validation_warnings": [],
        "analysis_type": "deep",
    }

    return [
        {
            "sampleKey": "campus-portal",
            "analysisType": "standard",
            "sourceText": standard_source,
            "analysis": standard_analysis,
            "conflictStates": {},
        },
        {
            "sampleKey": "field-service-conflicts",
            "analysisType": "deep",
            "sourceText": conflict_source,
            "analysis": conflict_analysis,
            "conflictStates": {
                "conflict-0": {"status": "unresolved"},
                "conflict-1": {"status": "unresolved"},
            },
        },
    ]


class DemoService:
    """Idempotent provisioning and sample seeding for the competition Judge Demo Account."""

    def __init__(
        self,
        auth_service: AuthService,
        analyses_service: AnalysesService,
        enabled: bool | None = None,
        email: str | None = None,
        password: str | None = None,
        full_name: str | None = None,
    ) -> None:
        self.auth_service = auth_service
        self.analyses_service = analyses_service
        self.enabled = (
            settings.DEMO_ACCOUNT_ENABLED if enabled is None else bool(enabled)
        )
        self.email = (
            settings.DEMO_ACCOUNT_EMAIL if email is None else email
        ).strip().lower()
        self.password = (
            settings.DEMO_ACCOUNT_PASSWORD if password is None else password
        ).strip()
        self.full_name = (
            settings.DEMO_ACCOUNT_NAME if full_name is None else full_name
        ).strip() or "Competition Judge (Demo)"
        self._lock = threading.Lock()

    def is_configured(self) -> bool:
        return bool(self.enabled and self.email and self.password)

    def is_demo_email(self, email: str | None) -> bool:
        if not self.is_configured() or not email:
            return False
        return email.strip().lower() == self.email

    def is_demo_user_id(self, user_id: int | None) -> bool:
        if not self.is_configured() or user_id is None:
            return False
        user = self.auth_service.get_user_by_id(int(user_id))
        return bool(user and self.is_demo_email(user.get("email")))

    def is_protected_sample_id(self, user_id: int | None, analysis_id: str) -> bool:
        if not self.is_demo_user_id(user_id) or not analysis_id:
            return False
        return analysis_id.startswith(f"demo-sample-{int(user_id)}-")

    def get_public_demo_config(self) -> dict[str, Any]:
        """Return public demo metadata when configured; never exposes real users."""
        if not self.is_configured():
            return {"enabled": False}
        return {
            "enabled": True,
            "email": self.email,
            "password": self.password,
            "full_name": self.full_name,
        }

    def ensure_demo_account_and_samples(self) -> dict[str, Any]:
        """Safely provision the demo account and seed sample analyses if empty."""
        if not self.is_configured():
            return {"provisioned": False, "reason": "not_configured", "seeded": 0}

        with self._lock:
            existing = self.auth_service.get_user_by_email(self.email)
            created = False
            if existing is None:
                try:
                    user = self.auth_service.register_user(
                        self.full_name, self.email, self.password
                    )
                    created = True
                except DuplicateEmailError:
                    user = self.auth_service.get_user_by_email(self.email)
            else:
                # Never overwrite an existing user's password or account details.
                try:
                    user = self.auth_service.authenticate_user(
                        self.email, self.password
                    )
                except InvalidCredentialsError:
                    logger.warning(
                        "Demo provisioning skipped: an existing account uses the configured demo email with a different password."
                    )
                    return {
                        "provisioned": False,
                        "reason": "existing_user_collision",
                        "seeded": 0,
                    }

            if user is None:
                return {"provisioned": False, "reason": "lookup_failed", "seeded": 0}

            uid = int(user["id"])
            _, total = self.analyses_service.list_for_user(uid, limit=1, offset=0)
            seeded = 0
            if total == 0:
                for sample in _build_demo_sample_records():
                    sample_id = f"demo-sample-{uid}-{sample['sampleKey']}"
                    if self.analyses_service.create_idempotent_for_user(
                        uid, sample_id, sample
                    ):
                        seeded += 1

            return {
                "provisioned": True,
                "created": created,
                "user_id": uid,
                "seeded": seeded,
            }


def main() -> None:
    auth_service = AuthService(
        db_path=settings.AUTH_DB_PATH, database_url=settings.DATABASE_URL
    )
    analyses_service = AnalysesService(
        db_path=settings.AUTH_DB_PATH, database_url=settings.DATABASE_URL
    )
    demo_service = DemoService(auth_service=auth_service, analyses_service=analyses_service)
    result = demo_service.ensure_demo_account_and_samples()
    print(f"Demo provisioning result: {result}")


if __name__ == "__main__":
    main()
