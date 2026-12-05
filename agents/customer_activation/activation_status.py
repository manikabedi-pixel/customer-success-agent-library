"""
Deterministic customer activation status determination.

Agent #5 - Customer Activation Agent V0.1.0

Activation status is based on configured required
milestones, eligible evidence and target performance.

It does not represent overall customer health
or churn probability.
"""

from dataclasses import dataclass

from agents.customer_activation.schemas import (
    ActivationDefinition,
    ActivationProgress,
    ActivationStatus,
    MilestoneAssessment,
    MilestoneStatus,
    TimeToValueAssessment,
)

from agents.customer_activation.activation_progress import (
    calculate_activation_progress,
)


class ActivationStatusError(ValueError):
    """Inconsistent inputs for activation classification."""


@dataclass(frozen=True)
class ActivationStatusResult:
    """
    Deterministic activation classification and rationale.
    """

    status: ActivationStatus
    rationale: str


def validate_status_inputs(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
) -> None:
    """
    Ensure supplied progress and temporal assessment
    are consistent with the activation definition.
    """

    expected_progress = calculate_activation_progress(
        definition,
        assessments,
    )

    if (
        progress.model_dump()
        != expected_progress.model_dump()
    ):

        raise ActivationStatusError(
            "Activation progress is inconsistent "
            "with milestone assessments."
        )

    if (
        time_to_value.target_days_to_activation
        != definition.target_days_to_activation
    ):

        raise ActivationStatusError(
            "Time-to-Value target is inconsistent "
            "with the activation definition."
        )

    if not progress.all_required_milestones_met:

        if (
            time_to_value.activated_at is not None
            or time_to_value.actual_time_to_value_days
            is not None
        ):

            raise ActivationStatusError(
                "Observed activation cannot be "
                "established while required "
                "milestones remain incomplete."
            )


def determine_activation_status(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
) -> ActivationStatusResult:
    """
    Determine customer activation status using
    explicit, deterministic business rules.
    """

    validate_status_inputs(
        definition,
        assessments,
        progress,
        time_to_value,
    )

    required = [
        item
        for item in assessments
        if item.required
    ]

    required_met = [
        item
        for item in required
        if item.status == MilestoneStatus.MET
    ]

    required_not_met = [
        item
        for item in required
        if item.status == MilestoneStatus.NOT_MET
    ]

    required_unknown = [
        item
        for item in required
        if item.status == MilestoneStatus.UNKNOWN
    ]

    total_required = len(required)

    met_count = len(required_met)

    not_met_count = len(required_not_met)

    unknown_count = len(required_unknown)

    # Rule 1:
    # All required activation milestones achieved.

    if progress.all_required_milestones_met:

        rationale = (
            f"All {total_required} required activation "
            "milestones are MET. Optional milestones "
            "do not prevent activation."
        )

        if time_to_value.target_exceeded is True:

            rationale += (
                " Observed activation exceeded "
                "the configured target."
            )

        elif time_to_value.target_exceeded is None:

            rationale += (
                " Activation target performance "
                "could not be established."
            )

        return ActivationStatusResult(
            status=ActivationStatus.ACTIVATED,
            rationale=rationale,
        )

    # Rule 2:
    # No required milestone can be assessed.

    if unknown_count == total_required:

        rationale = (
            "No required activation milestone has "
            "sufficient eligible evidence for "
            "assessment. Customer activation "
            "cannot be established."
        )

        if time_to_value.target_exceeded is True:

            rationale += (
                " The target window has elapsed "
                "without confirmed activation, "
                "but customer inactivity cannot "
                "be inferred from missing evidence."
            )

        return ActivationStatusResult(
            status=ActivationStatus.NOT_ASSESSABLE,
            rationale=rationale,
        )

    # Rule 3:
    # Known incomplete activation after target.

    if (
        time_to_value.target_exceeded is True
        and not_met_count > 0
    ):

        return ActivationStatusResult(
            status=ActivationStatus.AT_RISK,
            rationale=(
                "The configured activation target "
                "has been exceeded and "
                f"{not_met_count} required milestone(s) "
                "are NOT_MET. "
                f"{unknown_count} required milestone(s) "
                "remain UNKNOWN. "
                "Activation delays require "
                "investigation."
            ),
        )

    # Rule 4:
    # Required activation progress demonstrated.

    if met_count > 0:

        rationale = (
            f"{met_count} of {total_required} required "
            "activation milestones are MET. "
            f"{not_met_count} are NOT_MET and "
            f"{unknown_count} are UNKNOWN. "
            "Required activation criteria remain "
            "incomplete."
        )

        if time_to_value.target_exceeded is None:

            rationale += (
                " Activation target performance "
                "cannot currently be assessed."
            )

        elif time_to_value.target_exceeded is True:

            rationale += (
                " The target window has elapsed, "
                "but remaining required milestone "
                "outcomes are not established."
            )

        return ActivationStatusResult(
            status=ActivationStatus.IN_PROGRESS,
            rationale=rationale,
        )

    # Rule 5:
    # Every required milestone is assessable,
    # but none currently satisfies its threshold.

    if not_met_count == total_required:

        rationale = (
            "All required activation milestones "
            "are assessable, but none currently "
            "satisfies its configured threshold. "
            "No required milestone achievement "
            "has been demonstrated."
        )

        if time_to_value.target_exceeded is None:

            rationale += (
                " Activation target performance "
                "cannot currently be assessed."
            )

        return ActivationStatusResult(
            status=ActivationStatus.NOT_STARTED,
            rationale=rationale,
        )

    # Rule 6:
    # Partial negative evidence and unresolved
    # required milestone outcomes.

    return ActivationStatusResult(
        status=ActivationStatus.NOT_ASSESSABLE,
        rationale=(
            f"{not_met_count} required milestone(s) "
            "are NOT_MET and "
            f"{unknown_count} are UNKNOWN. "
            "Available evidence does not establish "
            "required milestone achievement or "
            "a complete absence of activation progress."
        ),
    )
