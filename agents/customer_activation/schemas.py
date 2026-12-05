"""
Data contracts for the Customer Activation Agent.

Agent #5 — Customer Success AI Agent Library
Version: 0.1.0

Deterministic activation assessments are separated from
LLM-generated interpretations and recommendations.

This agent does not authorize external customer actions.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


SCHEMA_VERSION = "0.1.0"
AGENT_VERSION = "0.1.0"


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


# =========================================================
# BASE MODEL
# =========================================================


class ActivationBaseModel(BaseModel):
    """
    Common validation configuration for activation schemas.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        allow_inf_nan=False,
    )


# =========================================================
# ENUMERATIONS
# =========================================================


class ActivationStatus(str, Enum):

    NOT_ASSESSABLE = "not_assessable"
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    AT_RISK = "at_risk"
    ACTIVATED = "activated"


class MilestoneStatus(str, Enum):

    UNKNOWN = "unknown"
    NOT_MET = "not_met"
    MET = "met"


class EvidenceType(str, Enum):

    PRODUCT_EVENT = "product_event"
    PRODUCT_METRIC = "product_metric"
    MANUAL_CONFIRMATION = "manual_confirmation"


class ComparisonOperator(str, Enum):

    EQUAL = "eq"
    GREATER_THAN = "gt"
    GREATER_THAN_OR_EQUAL = "gte"
    LESS_THAN = "lt"
    LESS_THAN_OR_EQUAL = "lte"


class BlockerSeverity(str, Enum):

    UNASSESSED = "unassessed"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecommendationPriority(str, Enum):

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ExecutionMode(str, Enum):

    DETERMINISTIC = "deterministic"
    HYBRID = "hybrid"
    FALLBACK = "fallback"


class AIAnalysisStatus(str, Enum):

    NOT_REQUESTED = "not_requested"
    COMPLETED = "completed"
    UNAVAILABLE = "unavailable"
    VALIDATION_FAILED = "validation_failed"


# =========================================================
# ACTIVATION DEFINITION
# =========================================================


class ActivationMilestone(ActivationBaseModel):
    """
    Defines a measurable activation criterion.

    Criteria must be supplied by the SaaS business rather
    than invented by the LLM.
    """

    milestone_id: str = Field(min_length=1)

    name: str = Field(min_length=1)

    description: str | None = None

    required: bool = True

    evidence_type: EvidenceType

    evidence_key: str = Field(min_length=1)

    operator: ComparisonOperator = (
        ComparisonOperator.GREATER_THAN_OR_EQUAL
    )

    threshold: float = 1.0

    weight: float = Field(default=1.0, gt=0)


class ActivationDefinition(ActivationBaseModel):
    """
    Versioned definition of activation for a SaaS product.
    """

    activation_definition_id: str = Field(min_length=1)

    version: str = Field(default="1.0", min_length=1)

    product_name: str = Field(min_length=1)

    product_category: str | None = None

    description: str | None = None

    target_days_to_activation: int = Field(gt=0)

    milestones: list[ActivationMilestone] = Field(
        min_length=1
    )

    @model_validator(mode="after")
    def validate_milestones(self):

        milestone_ids = [
            milestone.milestone_id
            for milestone in self.milestones
        ]

        if len(milestone_ids) != len(set(milestone_ids)):
            raise ValueError(
                "Milestone IDs must be unique."
            )

        if not any(
            milestone.required
            for milestone in self.milestones
        ):
            raise ValueError(
                "At least one required milestone is needed."
            )

        return self


# =========================================================
# PRODUCT USAGE EVIDENCE
# =========================================================


class ProductUsageEvidence(ActivationBaseModel):
    """
    Represents an observed product event, metric,
    or manual confirmation.

    Evidence must be validated before being used to
    establish activation.
    """

    evidence_id: str = Field(min_length=1)

    deal_id: str = Field(min_length=1)

    evidence_type: EvidenceType

    evidence_key: str = Field(min_length=1)

    value: float

    observed_at: AwareDatetime

    source: str = Field(min_length=1)

    source_reference: str | None = None

    description: str | None = None

    verified: bool = False


# =========================================================
# CUSTOMER ACTIVATION CONTEXT
# =========================================================


class ActivationContext(ActivationBaseModel):
    """
    Customer context assembled from available sources.

    Onboarding completion is not equivalent to activation.
    """

    deal_id: str = Field(min_length=1)

    customer_name: str | None = None

    activation_started_at: AwareDatetime | None = None

    onboarding_completed_at: AwareDatetime | None = None

    customer_goals: list[str] = Field(
        default_factory=list
    )

    onboarding_summary: str | None = None

    known_dependencies: list[str] = Field(
        default_factory=list
    )

    known_blockers: list[str] = Field(
        default_factory=list
    )

    source_references: list[str] = Field(
        default_factory=list
    )


# =========================================================
# MILESTONE ASSESSMENT
# =========================================================


class MilestoneAssessment(ActivationBaseModel):
    """
    Deterministic assessment of an activation milestone.
    """

    milestone_id: str = Field(min_length=1)

    milestone_name: str = Field(min_length=1)

    required: bool

    weight: float = Field(gt=0)

    status: MilestoneStatus = MilestoneStatus.UNKNOWN

    observed_value: float | None = None

    threshold: float

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    achieved_at: AwareDatetime | None = None

    rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_assessment(self):

        if self.status != MilestoneStatus.UNKNOWN:
            if not self.evidence_ids:
                raise ValueError(
                    "A known milestone status requires evidence."
                )

            if self.observed_value is None:
                raise ValueError(
                    "A known milestone status requires "
                    "an observed value."
                )

        if self.achieved_at is not None:
            if self.status != MilestoneStatus.MET:
                raise ValueError(
                    "Only a met milestone can have "
                    "an achievement timestamp."
                )

        return self


# =========================================================
# ACTIVATION PROGRESS
# =========================================================


class ActivationProgress(ActivationBaseModel):
    """
    Calculated progress across activation milestones.

    Unknown milestones remain distinct from milestones
    that are known not to have been met.
    """

    total_milestones: int = Field(ge=0)

    met_milestones: int = Field(ge=0)

    not_met_milestones: int = Field(ge=0)

    unknown_milestones: int = Field(ge=0)

    required_milestones: int = Field(ge=0)

    required_milestones_met: int = Field(ge=0)

    completion_percentage: float = Field(
        ge=0,
        le=100,
    )

    evidence_coverage_percentage: float = Field(
        ge=0,
        le=100,
    )

    all_required_milestones_met: bool = False

    @model_validator(mode="after")
    def validate_progress(self):

        classified_milestones = (
            self.met_milestones
            + self.not_met_milestones
            + self.unknown_milestones
        )

        if classified_milestones != self.total_milestones:
            raise ValueError(
                "Milestone counts must equal total milestones."
            )

        if self.required_milestones > self.total_milestones:
            raise ValueError(
                "Required milestones cannot exceed total milestones."
            )

        if (
            self.required_milestones_met
            > self.required_milestones
        ):
            raise ValueError(
                "Required milestones met cannot exceed "
                "required milestones."
            )

        if self.required_milestones_met > self.met_milestones:
            raise ValueError(
                "Required milestones met cannot exceed "
                "all met milestones."
            )

        expected_completion = (
            self.required_milestones > 0
            and self.required_milestones_met
            == self.required_milestones
        )

        if (
            self.all_required_milestones_met
            != expected_completion
        ):
            raise ValueError(
                "Required milestone completion flag is inconsistent."
            )

        return self


# =========================================================
# TIME TO VALUE
# =========================================================


class TimeToValueAssessment(ActivationBaseModel):
    """
    Measures elapsed activation time and time to first value.

    Missing timestamps must not be replaced with invented
    values.
    """

    activation_started_at: AwareDatetime | None = None

    activated_at: AwareDatetime | None = None

    assessed_at: AwareDatetime

    target_days_to_activation: int = Field(gt=0)

    elapsed_days: float | None = Field(
        default=None,
        ge=0,
    )

    actual_time_to_value_days: float | None = Field(
        default=None,
        ge=0,
    )

    target_exceeded: bool | None = None

    rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_timestamps(self):

        if (
            self.activation_started_at
            and self.activation_started_at > self.assessed_at
        ):
            raise ValueError(
                "Activation cannot start after assessment."
            )

        if self.activated_at:

            if not self.activation_started_at:
                raise ValueError(
                    "Activation start timestamp is required "
                    "when an activation timestamp is supplied."
                )

            if self.activated_at < self.activation_started_at:
                raise ValueError(
                    "Activation cannot precede activation start."
                )

            if self.activated_at > self.assessed_at:
                raise ValueError(
                    "Activation cannot occur after assessment."
                )

        if (
            self.elapsed_days is not None
            and self.activation_started_at is None
        ):
            raise ValueError(
                "Elapsed time requires an activation start."
            )

        if (
            self.actual_time_to_value_days is not None
            and self.activated_at is None
        ):
            raise ValueError(
                "Actual time to value requires an activation timestamp."
            )

        return self


# =========================================================
# ACTIVATION BLOCKERS
# =========================================================


class ActivationBlocker(ActivationBaseModel):
    """
    Represents an observed or suspected activation barrier.
    """

    blocker_id: str = Field(min_length=1)

    category: str = Field(min_length=1)

    description: str = Field(min_length=1)

    severity: BlockerSeverity = BlockerSeverity.UNASSESSED

    related_milestone_ids: list[str] = Field(
        default_factory=list
    )

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    source_references: list[str] = Field(
        default_factory=list
    )

    verified: bool = False

    requires_human_review: Literal[True] = True


# =========================================================
# ACTIVATION RECOMMENDATIONS
# =========================================================


class ActivationRecommendation(ActivationBaseModel):
    """
    Proposed intervention for human consideration.

    A recommendation is not an authorized action.
    """

    recommendation_id: str = Field(min_length=1)

    title: str = Field(min_length=1)

    description: str = Field(min_length=1)

    rationale: str = Field(min_length=1)

    priority: RecommendationPriority = (
        RecommendationPriority.MEDIUM
    )

    related_blocker_ids: list[str] = Field(
        default_factory=list
    )

    related_milestone_ids: list[str] = Field(
        default_factory=list
    )

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    suggested_owner: str | None = None

    source: Literal[
        "deterministic",
        "llm",
    ] = "deterministic"

    requires_human_review: Literal[True] = True

    action_authorized: Literal[False] = False


# =========================================================
# AI INTERPRETATION
# =========================================================


class AIActivationInsight(ActivationBaseModel):
    """
    An LLM-generated interpretation of supplied evidence.

    Insights represent interpretations, not independently
    verified facts.
    """

    insight_id: str = Field(min_length=1)

    category: str = Field(min_length=1)

    description: str = Field(min_length=1)

    rationale: str = Field(min_length=1)

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    source_references: list[str] = Field(
        default_factory=list
    )

    uncertainty: str | None = None

    verified: Literal[False] = False

    requires_human_review: Literal[True] = True


class AIActivationAnalysis(ActivationBaseModel):
    """
    Structured output contract for LangChain integration.

    This schema deliberately excludes calculated activation
    status, progress percentages and authorization fields.
    """

    summary: str = Field(min_length=1)

    insights: list[AIActivationInsight] = Field(
        default_factory=list
    )

    recommendations: list[ActivationRecommendation] = Field(
        default_factory=list
    )

    clarification_questions: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )


# =========================================================
# EXECUTION METADATA
# =========================================================


class ExecutionMetadata(ActivationBaseModel):
    """
    Execution information for debugging, auditability,
    and future cloud deployment.
    """

    agent_name: Literal[
        "customer_activation"
    ] = "customer_activation"

    agent_version: str = AGENT_VERSION

    schema_version: str = SCHEMA_VERSION

    execution_id: str = Field(min_length=1)

    assessed_at: AwareDatetime = Field(
        default_factory=utc_now
    )

    execution_mode: ExecutionMode = (
        ExecutionMode.DETERMINISTIC
    )

    ai_analysis_status: AIAnalysisStatus = (
        AIAnalysisStatus.NOT_REQUESTED
    )

    model_provider: str | None = None

    model_name: str | None = None

    prompt_version: str | None = None

    warnings: list[str] = Field(
        default_factory=list
    )


# =========================================================
# FINAL ACTIVATION ASSESSMENT
# =========================================================


class ActivationAssessment(ActivationBaseModel):
    """
    Complete customer activation assessment.

    Deterministic findings and AI interpretations remain
    separate.

    This report does not authorize customer communication,
    configuration changes, or other external actions.
    """

    deal_id: str = Field(min_length=1)

    customer_name: str | None = None

    activation_definition_id: str = Field(min_length=1)

    activation_definition_version: str = Field(min_length=1)

    activation_status: ActivationStatus

    status_rationale: str = Field(min_length=1)

    milestone_assessments: list[MilestoneAssessment] = Field(
        default_factory=list
    )

    progress: ActivationProgress

    time_to_value: TimeToValueAssessment

    blockers: list[ActivationBlocker] = Field(
        default_factory=list
    )

    recommendations: list[ActivationRecommendation] = Field(
        default_factory=list
    )

    ai_analysis: AIActivationAnalysis | None = None

    missing_information: list[str] = Field(
        default_factory=list
    )

    source_references: list[str] = Field(
        default_factory=list
    )

    requires_human_review: Literal[True] = True

    action_authorized: Literal[False] = False

    metadata: ExecutionMetadata

    @model_validator(mode="after")
    def validate_final_assessment(self):

        if self.activation_status == ActivationStatus.ACTIVATED:
            if not self.progress.all_required_milestones_met:
                raise ValueError(
                    "Activated status requires all required "
                    "milestones to be met."
                )

        ai_completed = (
            self.metadata.ai_analysis_status
            == AIAnalysisStatus.COMPLETED
        )

        if ai_completed != (self.ai_analysis is not None):
            raise ValueError(
                "AI analysis content and execution status "
                "must be consistent."
            )

        return self