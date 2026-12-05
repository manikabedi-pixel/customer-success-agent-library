"""
Structured activation assessment generation.

Agent #5 - Customer Activation Agent V0.1.0

Combines deterministic findings and validated
AI advisory intelligence into the final
assessment data contract.
"""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from agents.customer_activation.schemas import (
    ActivationAssessment,
    ActivationContext,
    ActivationDefinition,
    ActivationBlocker,
    ActivationRecommendation,
    ActivationProgress,
    ActivationStatus,
    MilestoneAssessment,
    MilestoneStatus,
    TimeToValueAssessment,
    ExecutionMetadata,
    ExecutionMode,
    AIAnalysisStatus,
)

from agents.customer_activation.activation_status import (
    determine_activation_status,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)

from agents.customer_activation.ai_validation import (
    validate_advisor_result,
)


class ReportGenerationError(ValueError):
    """Invalid assessment report inputs."""


def unique_strings(values: list[str]) -> list[str]:
    """
    Return unique, nonempty strings.
    """

    return sorted({
        value.strip()
        for value in values
        if value and value.strip()
    })


def determine_execution_mode(
    ai_status: AIAnalysisStatus,
) -> ExecutionMode:
    """
    Map AI execution status to assessment mode.
    """

    if ai_status == AIAnalysisStatus.NOT_REQUESTED:

        return ExecutionMode.DETERMINISTIC

    if ai_status == AIAnalysisStatus.COMPLETED:

        return ExecutionMode.HYBRID

    return ExecutionMode.FALLBACK


def collect_missing_information(
    context: ActivationContext,
    assessments: list[MilestoneAssessment],
    time_to_value: TimeToValueAssessment,
) -> list[str]:
    """
    Identify unresolved assessment information.

    Missing information is not treated as
    evidence of customer inactivity.
    """

    missing = []

    if context.activation_started_at is None:

        missing.append(
            "Activation start timestamp is unavailable."
        )

    if not context.customer_goals:

        missing.append(
            "Customer business objectives are unavailable."
        )

    if context.onboarding_completed_at is None:

        missing.append(
            "Verified onboarding completion timestamp "
            "is unavailable."
        )

    for assessment in assessments:

        if (
            assessment.required
            and assessment.status == MilestoneStatus.UNKNOWN
        ):

            missing.append(
                "Eligible evidence is unavailable or "
                "inconclusive for required milestone "
                f"{assessment.milestone_id}: "
                f"{assessment.milestone_name}."
            )

        if (
            assessment.required
            and assessment.status == MilestoneStatus.MET
            and assessment.achieved_at is None
        ):

            missing.append(
                "Achievement timestamp is unavailable "
                f"for milestone {assessment.milestone_id}."
            )

    if (
        time_to_value.activation_started_at is None
    ):

        missing.append(
            "Time-to-Value cannot be established "
            "without an activation start timestamp."
        )

    return unique_strings(missing)


def validate_report_references(
    assessments: list[MilestoneAssessment],
    blockers: list[ActivationBlocker],
    recommendations: list[ActivationRecommendation],
) -> None:
    """
    Validate deterministic report relationships.
    """

    milestone_ids = {
        item.milestone_id
        for item in assessments
    }

    blocker_ids = [
        item.blocker_id
        for item in blockers
    ]

    recommendation_ids = [
        item.recommendation_id
        for item in recommendations
    ]

    if len(blocker_ids) != len(set(blocker_ids)):

        raise ReportGenerationError(
            "Duplicate blocker identifiers."
        )

    if len(recommendation_ids) != len(
        set(recommendation_ids)
    ):

        raise ReportGenerationError(
            "Duplicate recommendation identifiers."
        )

    for blocker in blockers:

        if not set(
            blocker.related_milestone_ids
        ).issubset(milestone_ids):

            raise ReportGenerationError(
                "Blocker references unknown milestones."
            )

    for recommendation in recommendations:

        if recommendation.source != "deterministic":

            raise ReportGenerationError(
                "AI recommendations must remain in "
                "the separate AI advisory section."
            )

        if not set(
            recommendation.related_milestone_ids
        ).issubset(milestone_ids):

            raise ReportGenerationError(
                "Recommendation references unknown milestones."
            )

        if not set(
            recommendation.related_blocker_ids
        ).issubset(set(blocker_ids)):

            raise ReportGenerationError(
                "Recommendation references unknown blockers."
            )


def generate_activation_report(
    context: ActivationContext,
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
    activation_status: ActivationStatus,
    blockers: list[ActivationBlocker],
    recommendations: list[ActivationRecommendation],
    assessed_at: datetime,
    advisor_result: AIAdvisorResult | None = None,
    grounded_context: dict | None = None,
    warnings: list[str] | None = None,
    execution_id: str | None = None,
) -> ActivationAssessment:
    """
    Assemble the final validated activation assessment.

    Completed AI output is revalidated against
    the supplied grounded advisory context.

    No model invocation is performed.
    """

    if (
        assessed_at.tzinfo is None
        or assessed_at.utcoffset() is None
    ):

        raise ReportGenerationError(
            "Assessment timestamp must be timezone-aware."
        )

    if assessed_at != time_to_value.assessed_at:

        raise ReportGenerationError(
            "Assessment timestamps are inconsistent."
        )

    if (
        context.activation_started_at
        != time_to_value.activation_started_at
    ):

        raise ReportGenerationError(
            "Activation start timestamps are inconsistent."
        )

    status_result = determine_activation_status(
        definition,
        assessments,
        progress,
        time_to_value,
    )

    if activation_status != status_result.status:

        raise ReportGenerationError(
            "Activation status is inconsistent "
            "with assessment inputs."
        )

    validate_report_references(
        assessments,
        blockers,
        recommendations,
    )

    if advisor_result is None:

        advisor_result = AIAdvisorResult(
            status=AIAnalysisStatus.NOT_REQUESTED
        )

    if (
        advisor_result.status
        == AIAnalysisStatus.COMPLETED
    ):

        advisor_result = validate_advisor_result(
            advisor_result,
            grounded_context or {},
        )

    ai_status = advisor_result.status

    ai_analysis = (
        advisor_result.analysis
        if ai_status == AIAnalysisStatus.COMPLETED
        else None
    )

    execution_mode = determine_execution_mode(
        ai_status
    )

    source_references = list(
        context.source_references
    )

    for blocker in blockers:

        source_references.extend(
            blocker.source_references
        )

    metadata = ExecutionMetadata(
        execution_id=execution_id or str(uuid4()),
        assessed_at=assessed_at,
        execution_mode=execution_mode,
        ai_analysis_status=ai_status,
        model_provider=advisor_result.model_provider,
        model_name=advisor_result.model_name,
        prompt_version=(
            advisor_result.prompt_version
            if ai_status != AIAnalysisStatus.NOT_REQUESTED
            else None
        ),
        warnings=unique_strings([
            *(warnings or []),
            *advisor_result.warnings,
        ]),
    )

    report = ActivationAssessment(
        deal_id=context.deal_id,
        customer_name=context.customer_name,
        activation_definition_id=(
            definition.activation_definition_id
        ),
        activation_definition_version=(
            definition.version
        ),
        activation_status=activation_status,
        status_rationale=status_result.rationale,
        milestone_assessments=assessments,
        progress=progress,
        time_to_value=time_to_value,
        blockers=blockers,
        recommendations=recommendations,
        ai_analysis=ai_analysis,
        missing_information=collect_missing_information(
            context,
            assessments,
            time_to_value,
        ),
        source_references=unique_strings(
            source_references
        ),
        requires_human_review=True,
        action_authorized=False,
        metadata=metadata,
    )

    # Return a revalidated snapshot rather than
    # retaining mutable input object references.

    return ActivationAssessment.model_validate(
        report.model_dump()
    )


def serialize_activation_report(
    report: ActivationAssessment,
) -> str:
    """
    Serialize the validated assessment as JSON.
    """

    validated = ActivationAssessment.model_validate(
        report.model_dump()
    )

    return validated.model_dump_json(
        indent=2
    ) + "\n"


def write_json_report(
    report: ActivationAssessment,
    output_path: str | Path,
) -> Path:
    """
    Persist the structured activation report.
    """

    path = Path(output_path)

    content = serialize_activation_report(
        report
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        content,
        encoding="utf-8",
    )

    return path
