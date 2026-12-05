"""
Application-level AI advisory validation.

Agent #5 - Customer Activation Agent V0.1.0

Validates reference integrity, uncertainty,
output boundaries and governance.

Does not independently establish factual
or causal correctness of natural-language claims.
"""

from copy import deepcopy
from dataclasses import dataclass, field
import re

from pydantic import ValidationError

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
    AIAnalysisStatus,
)

from agents.customer_activation.evidence_validator import (
    EvidenceValidationResult,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)


MAX_INSIGHTS = 10
MAX_RECOMMENDATIONS = 10
MAX_QUESTIONS = 10
MAX_LIMITATIONS = 10

MAX_TEXT_CHARACTERS = 3000
MAX_OUTPUT_CHARACTERS = 24000


class AIValidationError(ValueError):
    """Invalid AI validation context."""


@dataclass(frozen=True)
class AIValidationIssue:

    code: str

    location: str

    description: str


@dataclass
class AIValidationResult:

    valid: bool

    analysis: AIActivationAnalysis | None = None

    issues: list[AIValidationIssue] = field(
        default_factory=list
    )

    @property
    def issue_count(self) -> int:

        return len(self.issues)


def prepare_grounded_advisory_context(
    advisory_context: dict,
    evidence_validation: EvidenceValidationResult,
) -> dict:
    """
    Prepare a copy of the advisory context.

    Only accepted evidence identifiers are
    exposed as citable evidence.

    Diagnostic findings remain available
    through blocker identifiers.
    """

    grounded = deepcopy(advisory_context)

    catalogue = grounded.get(
        "reference_catalogue"
    )

    if not isinstance(catalogue, dict):

        raise AIValidationError(
            "Reference catalogue is unavailable."
        )

    accepted_ids = {
        item.evidence_id
        for item in evidence_validation.accepted_evidence
    }

    rejected_ids = {
        item.evidence_id
        for item in evidence_validation.rejected_evidence
    }

    conflicting_ids = {
        evidence_id
        for conflict in evidence_validation.conflicts
        for evidence_id in conflict.evidence_ids
    }

    # Conservatively exclude identifiers appearing
    # in both accepted and diagnostic collections.

    diagnostic_ids = (
        rejected_ids | conflicting_ids
    )

    allowed_ids = (
        accepted_ids - diagnostic_ids
    )

    original_ids = set(
        catalogue.get("evidence_ids", [])
    )

    allowed_ids &= original_ids

    for collection_name in (
        "milestone_assessments",
        "blockers",
        "deterministic_recommendations",
    ):

        for item in grounded.get(
            collection_name,
            [],
        ):

            item["evidence_ids"] = sorted(
                set(item.get("evidence_ids", []))
                & allowed_ids
            )

    catalogue["evidence_ids"] = sorted(
        allowed_ids
    )

    grounded["evidence_grounding"] = {
        "accepted_reference_count": len(
            allowed_ids
        ),
        "rejected_record_count": (
            evidence_validation.rejected_count
        ),
        "conflict_count": (
            evidence_validation.conflict_count
        ),
        "reference_policy": (
            "accepted_evidence_only"
        ),
        "diagnostic_reference_policy": (
            "Use blocker identifiers to discuss "
            "rejected or conflicting evidence. "
            "Do not invent or cite excluded "
            "evidence identifiers."
        ),
    }

    grounded.setdefault(
        "assessment_limitations",
        [],
    ).append(
        "Only accepted evidence identifiers are "
        "available for direct AI evidence references. "
        "Evidence quality findings remain diagnostic "
        "and do not establish milestone achievement."
    )

    return grounded


def get_allowed_references(
    grounded_context: dict,
) -> dict[str, set[str]]:
    """
    Extract permitted reference identifiers.
    """

    catalogue = grounded_context.get(
        "reference_catalogue"
    )

    grounding = grounded_context.get(
        "evidence_grounding"
    )

    if not isinstance(catalogue, dict):

        raise AIValidationError(
            "Reference catalogue is unavailable."
        )

    if (
        not isinstance(grounding, dict)
        or grounding.get("reference_policy")
        != "accepted_evidence_only"
    ):

        raise AIValidationError(
            "Grounded evidence policy is unavailable."
        )

    references = {}

    for key in (
        "evidence_ids",
        "milestone_ids",
        "blocker_ids",
        "source_references",
        "deterministic_recommendation_ids",
    ):

        values = catalogue.get(key)

        if (
            not isinstance(values, list)
            or not all(
                isinstance(value, str)
                and value.strip()
                for value in values
            )
        ):

            raise AIValidationError(
                f"Invalid reference collection: {key}"
            )

        references[key] = set(values)

    return references


def add_issue(
    issues: list[AIValidationIssue],
    code: str,
    location: str,
    description: str,
) -> None:

    issues.append(
        AIValidationIssue(
            code=code,
            location=location,
            description=description,
        )
    )


def validate_reference_list(
    values: list[str],
    allowed_values: set[str],
    location: str,
    issues: list[AIValidationIssue],
) -> None:
    """
    Validate explicit structured references.

    Free-text factual claims are not verified here.
    """

    if set(values) - allowed_values:

        add_issue(
            issues,
            "unknown_reference",
            location,
            "One or more references are not "
            "available in the grounded assessment.",
        )

    if len(values) != len(set(values)):

        add_issue(
            issues,
            "duplicate_reference",
            location,
            "Duplicate references are present.",
        )


def validate_text(
    value: str,
    location: str,
    issues: list[AIValidationIssue],
) -> None:

    if not value.strip():

        add_issue(
            issues,
            "empty_text",
            location,
            "Required advisory text is empty.",
        )

    elif len(value) > MAX_TEXT_CHARACTERS:

        add_issue(
            issues,
            "text_limit_exceeded",
            location,
            "Advisory text exceeds its size limit.",
        )


def validate_identifier(
    identifier: str,
    prefix: str,
    location: str,
    issues: list[AIValidationIssue],
) -> None:

    pattern = (
        re.escape(prefix)
        + r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}"
    )

    if not re.fullmatch(
        pattern,
        identifier,
    ):

        add_issue(
            issues,
            "invalid_identifier",
            location,
            "Identifier does not satisfy the "
            "required AI namespace.",
        )


def validate_ai_analysis(
    analysis: AIActivationAnalysis,
    grounded_context: dict,
) -> AIValidationResult:
    """
    Validate AI advisory output against the
    grounded deterministic assessment.

    Invalid analysis is rejected in its entirety.
    """

    issues = []

    try:

        references = get_allowed_references(
            grounded_context
        )

    except AIValidationError:

        add_issue(
            issues,
            "invalid_validation_context",
            "reference_catalogue",
            "Grounded validation context is invalid.",
        )

        return AIValidationResult(
            valid=False,
            issues=issues,
        )

    try:

        analysis = AIActivationAnalysis.model_validate(
            analysis.model_dump()
        )

    except (
        ValidationError,
        AttributeError,
        TypeError,
    ):

        add_issue(
            issues,
            "invalid_schema",
            "analysis",
            "AI analysis does not satisfy "
            "the advisory schema.",
        )

        return AIValidationResult(
            valid=False,
            issues=issues,
        )

    if len(
        analysis.model_dump_json()
    ) > MAX_OUTPUT_CHARACTERS:

        add_issue(
            issues,
            "output_limit_exceeded",
            "analysis",
            "AI analysis exceeds the output size limit.",
        )

        return AIValidationResult(
            valid=False,
            issues=issues,
        )

    validate_text(
        analysis.summary,
        "summary",
        issues,
    )

    collections = [
        (
            "insights",
            analysis.insights,
            MAX_INSIGHTS,
        ),
        (
            "recommendations",
            analysis.recommendations,
            MAX_RECOMMENDATIONS,
        ),
        (
            "clarification_questions",
            analysis.clarification_questions,
            MAX_QUESTIONS,
        ),
        (
            "limitations",
            analysis.limitations,
            MAX_LIMITATIONS,
        ),
    ]

    for name, values, limit in collections:

        if len(values) > limit:

            add_issue(
                issues,
                "collection_limit_exceeded",
                name,
                "Advisory collection exceeds "
                "its configured item limit.",
            )

    insight_ids = set()

    for index, insight in enumerate(
        analysis.insights
    ):

        location = f"insights[{index}]"

        validate_identifier(
            insight.insight_id,
            "AI-INS-",
            f"{location}.insight_id",
            issues,
        )

        if insight.insight_id in insight_ids:

            add_issue(
                issues,
                "duplicate_identifier",
                f"{location}.insight_id",
                "Duplicate AI insight identifier.",
            )

        insight_ids.add(
            insight.insight_id
        )

        for field_name in (
            "category",
            "description",
            "rationale",
        ):

            validate_text(
                getattr(insight, field_name),
                f"{location}.{field_name}",
                issues,
            )

        if (
            not insight.uncertainty
            or not insight.uncertainty.strip()
        ):

            add_issue(
                issues,
                "missing_uncertainty",
                f"{location}.uncertainty",
                "AI insights require explicit uncertainty.",
            )

        else:

            validate_text(
                insight.uncertainty,
                f"{location}.uncertainty",
                issues,
            )

        validate_reference_list(
            insight.evidence_ids,
            references["evidence_ids"],
            f"{location}.evidence_ids",
            issues,
        )

        validate_reference_list(
            insight.source_references,
            references["source_references"],
            f"{location}.source_references",
            issues,
        )

        if (
            insight.verified
            or not insight.requires_human_review
        ):

            add_issue(
                issues,
                "governance_violation",
                location,
                "AI insight violates governance rules.",
            )

    recommendation_ids = set()

    for index, recommendation in enumerate(
        analysis.recommendations
    ):

        location = (
            f"recommendations[{index}]"
        )

        identifier = (
            recommendation.recommendation_id
        )

        validate_identifier(
            identifier,
            "AI-REC-",
            f"{location}.recommendation_id",
            issues,
        )

        if (
            identifier in recommendation_ids
            or identifier in references[
                "deterministic_recommendation_ids"
            ]
        ):

            add_issue(
                issues,
                "duplicate_identifier",
                f"{location}.recommendation_id",
                "Recommendation identifier is duplicated "
                "or collides with a deterministic record.",
            )

        recommendation_ids.add(
            identifier
        )

        for field_name in (
            "title",
            "description",
            "rationale",
        ):

            validate_text(
                getattr(
                    recommendation,
                    field_name,
                ),
                f"{location}.{field_name}",
                issues,
            )

        if recommendation.suggested_owner is not None:

            validate_text(
                recommendation.suggested_owner,
                f"{location}.suggested_owner",
                issues,
            )

        validate_reference_list(
            recommendation.evidence_ids,
            references["evidence_ids"],
            f"{location}.evidence_ids",
            issues,
        )

        validate_reference_list(
            recommendation.related_milestone_ids,
            references["milestone_ids"],
            f"{location}.related_milestone_ids",
            issues,
        )

        validate_reference_list(
            recommendation.related_blocker_ids,
            references["blocker_ids"],
            f"{location}.related_blocker_ids",
            issues,
        )

        if (
            recommendation.source != "llm"
            or recommendation.action_authorized
            or not recommendation.requires_human_review
        ):

            add_issue(
                issues,
                "governance_violation",
                location,
                "AI recommendation violates governance rules.",
            )

    for collection_name in (
        "clarification_questions",
        "limitations",
    ):

        for index, value in enumerate(
            getattr(analysis, collection_name)
        ):

            validate_text(
                value,
                f"{collection_name}[{index}]",
                issues,
            )

    return AIValidationResult(
        valid=not issues,
        analysis=analysis if not issues else None,
        issues=issues,
    )


def validate_advisor_result(
    advisor_result: AIAdvisorResult,
    grounded_context: dict,
) -> AIAdvisorResult:
    """
    Apply application validation to a candidate
    AI advisory result.

    Failed AI analysis is discarded.
    Deterministic findings remain unchanged.
    """

    if (
        advisor_result.status
        != AIAnalysisStatus.COMPLETED
    ):

        return advisor_result

    if advisor_result.analysis is None:

        return AIAdvisorResult(
            status=AIAnalysisStatus.VALIDATION_FAILED,
            model_provider=advisor_result.model_provider,
            model_name=advisor_result.model_name,
            prompt_version=advisor_result.prompt_version,
            warnings=[
                *advisor_result.warnings,
                "Completed AI result contains no analysis.",
            ],
        )

    validation = validate_ai_analysis(
        advisor_result.analysis,
        grounded_context,
    )

    if validation.valid:

        return AIAdvisorResult(
            status=AIAnalysisStatus.COMPLETED,
            analysis=validation.analysis,
            model_provider=advisor_result.model_provider,
            model_name=advisor_result.model_name,
            prompt_version=advisor_result.prompt_version,
            warnings=list(advisor_result.warnings),
        )

    warnings = [
        (
            f"AI validation failed: {issue.code} "
            f"at {issue.location}."
        )
        for issue in validation.issues
    ]

    return AIAdvisorResult(
        status=AIAnalysisStatus.VALIDATION_FAILED,
        model_provider=advisor_result.model_provider,
        model_name=advisor_result.model_name,
        prompt_version=advisor_result.prompt_version,
        warnings=[
            *advisor_result.warnings,
            *warnings,
        ],
    )
