from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


AnalysisType = Literal["quick", "standard", "deep"]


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
    category: Literal[
        "functional",
        "non_functional",
        "technical",
        "constraint",
        "goal",
        "target_user",
    ]
    explanation: str = Field(..., min_length=1)


class ConflictingRequirementRef(BaseModel):
    """Reference to one side of a contradictory requirement pair with verbatim evidence."""

    requirement: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)


class UnclearRequirement(BaseModel):
    """Requirement mentioned in the request but lacking sufficient specificity."""

    requirement: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)
    ambiguity: str = Field(..., min_length=1)
    clarification_needed: str = Field(..., min_length=1)
    is_contradiction: bool = Field(default=False)
    conflicting_requirements: list[ConflictingRequirementRef] = Field(
        default_factory=list
    )
    severity: Optional[Literal["high", "medium", "low"]] = None


class ContradictionItem(BaseModel):
    """Explicit structured representation of mutually incompatible requirements."""

    conflicting_requirements: list[ConflictingRequirementRef] = Field(
        ..., min_length=2
    )
    evidence: list[str] = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    severity: Literal["high", "medium", "low"] = "high"
    clarification_question: str = Field(..., min_length=1)


class MissingRequirement(BaseModel):
    """Important contextual requirement absent from the original client request."""

    field: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    importance: Literal["high", "medium", "low"]


class VagueTerm(BaseModel):
    """Subjective or unmeasurable phrasing detected in the client request."""

    term: str = Field(..., min_length=1)
    evidence: str = Field(..., min_length=1)
    why_vague: str = Field(..., min_length=1)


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
