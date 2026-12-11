from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


AnalysisType = Literal["quick", "standard", "deep"]


def _normalize_evidence_payload(data: Any) -> Any:
    """Support either a single verbatim string or a list of separate verbatim evidence strings."""
    if not isinstance(data, dict):
        return data

    updated = dict(data)
    raw_evidence = updated.get("evidence")
    raw_items = updated.get("evidence_items")

    if isinstance(raw_evidence, list):
        items = [str(item).strip() for item in raw_evidence if isinstance(item, str) and item.strip()]
        updated["evidence_items"] = items
        updated["evidence"] = " | ".join(items) if items else ""
    elif isinstance(raw_evidence, str):
        cleaned = raw_evidence.strip()
        if isinstance(raw_items, list):
            items = [str(item).strip() for item in raw_items if isinstance(item, str) and item.strip()]
            updated["evidence_items"] = items or ([cleaned] if cleaned else [])
        else:
            updated["evidence_items"] = [cleaned] if cleaned else []

    return updated


class AnalyzeRequest(BaseModel):
    """Incoming client project request payload."""

    request_text: str = Field(..., description="Raw client project request text")
    analysis_type: AnalysisType = Field(
        default="standard",
        description="Analysis depth mode: quick, standard, or deep",
    )

    @field_validator("request_text")
    @classmethod
    def validate_request_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Client request text cannot be empty.")
        if len(cleaned) < 15:
            raise ValueError(
                "Client request is too short (minimum 15 characters) to perform meaningful requirement analysis."
            )
        if len(cleaned) > 20000:
            raise ValueError(
                "Client request exceeds the maximum allowed length of 20,000 characters."
            )
        return cleaned


class ConfirmedRequirement(BaseModel):
    """Requirement explicitly supported by exact evidence in the client request."""

    requirement: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)
    evidence_items: list[str] = Field(default_factory=list)
    category: Literal[
        "functional",
        "non_functional",
        "technical",
        "constraint",
        "goal",
        "target_user",
    ]
    explanation: str = Field(..., min_length=1)

    @model_validator(mode="before")
    @classmethod
    def normalize_evidence(cls, data: Any) -> Any:
        return _normalize_evidence_payload(data)


class ConflictingRequirementRef(BaseModel):
    """Reference to one side of a contradictory requirement pair with verbatim evidence."""

    requirement: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)


class UnclearRequirement(BaseModel):
    """Requirement mentioned in the request but lacking sufficient specificity."""

    requirement: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)
    evidence_items: list[str] = Field(default_factory=list)
    ambiguity: str = Field(..., min_length=1)
    clarification_needed: str = Field(..., min_length=1)
    is_contradiction: bool = Field(default=False)
    conflicting_requirements: list[ConflictingRequirementRef] = Field(
        default_factory=list
    )
    severity: Optional[Literal["high", "medium", "low"]] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_evidence(cls, data: Any) -> Any:
        return _normalize_evidence_payload(data)


ConflictCategory = Literal[
    "functional",
    "technology",
    "platform",
    "deadline",
    "budget",
    "security",
    "dependency",
    "performance",
    "duplicate",
    "other",
]
ConflictResolutionStatus = Literal[
    "unresolved",
    "resolved",
    "needs_client_clarification",
]


class ContradictionItem(BaseModel):
    """Explicit structured representation of mutually incompatible or duplicate requirements."""

    title: str = ""
    category: ConflictCategory = "other"
    conflicting_requirements: list[ConflictingRequirementRef] = Field(
        ..., min_length=2
    )
    evidence: list[str] = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    severity: Literal["high", "medium", "low"] = "high"
    clarification_question: str = Field(..., min_length=1)
    status: ConflictResolutionStatus = "unresolved"
    is_duplicate: bool = False

    @model_validator(mode="after")
    def populate_default_title(self) -> "ContradictionItem":
        if not self.title.strip() and len(self.conflicting_requirements) >= 2:
            a = self.conflicting_requirements[0].requirement.strip()
            b = self.conflicting_requirements[1].requirement.strip()
            self.title = f"{a} vs. {b}"
        return self


class MissingRequirement(BaseModel):
    """Important contextual requirement absent from the original client request."""

    field: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    importance: Literal["high", "medium", "low"]


class VagueTerm(BaseModel):
    """Subjective or unmeasurable phrasing detected in the client request."""

    term: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)
    evidence_items: list[str] = Field(default_factory=list)
    why_vague: str = Field(..., min_length=1)

    @model_validator(mode="before")
    @classmethod
    def normalize_evidence(cls, data: Any) -> Any:
        return _normalize_evidence_payload(data)


class DeliverableItem(BaseModel):
    """Actionable deliverable derived strictly from a confirmed requirement."""

    item: str = Field(..., min_length=1)
    source_requirement: str = Field(..., min_length=1)
    status: Literal["pending", "completed"] = "pending"


class ClarificationQuestion(BaseModel):
    """Prioritised question to resolve an unclear or missing requirement."""

    question: str = Field(..., min_length=1)
    priority: Literal["high", "medium", "low"]
    reason: str = Field(..., min_length=1)
    related_requirement: str = Field(..., min_length=1)


class ProjectBriefSections(BaseModel):
    """Structured editable project brief built from validated analysis."""

    project_overview: str
    confirmed_objectives: list[str]
    target_users: str
    confirmed_functional_requirements: list[str]
    confirmed_non_functional_requirements: list[str]
    scope_and_deliverables: list[str]
    unclear_details: list[str]
    missing_information: list[str]
    assumptions_requiring_confirmation: list[str]


class AnalysisResult(BaseModel):
    """Complete structured requirement analysis returned by the API."""

    project_title: str = Field(..., min_length=1)
    project_overview: str = Field(..., min_length=1)
    confirmed_requirements: list[ConfirmedRequirement] = Field(default_factory=list)
    unclear_requirements: list[UnclearRequirement] = Field(default_factory=list)
    missing_requirements: list[MissingRequirement] = Field(default_factory=list)
    vague_terms: list[VagueTerm] = Field(default_factory=list)
    deliverables: list[DeliverableItem] = Field(default_factory=list)
    clarification_questions: list[ClarificationQuestion] = Field(default_factory=list)
    project_brief: Optional[ProjectBriefSections] = None
    validation_warnings: list[str] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    analysis_type: AnalysisType = Field(default="standard")
