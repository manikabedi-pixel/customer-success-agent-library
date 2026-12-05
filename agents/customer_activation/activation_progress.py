"""
Deterministic weighted activation progress calculation.

Agent #5 - Customer Activation Agent V0.1.0

Progress measures demonstrated milestone achievement.
Missing evidence does not establish customer inactivity.
"""

import math

from agents.customer_activation.schemas import (
    ActivationDefinition,
    ActivationProgress,
    MilestoneAssessment,
    MilestoneStatus,
)


class ActivationProgressError(ValueError):
    """Invalid or inconsistent milestone assessments."""


def validate_assessment_consistency(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
) -> None:
    """
    Ensure assessments correspond exactly to the
    configured activation definition.
    """

    configured = {
        milestone.milestone_id: milestone
        for milestone in definition.milestones
    }

    assessment_ids = [
        item.milestone_id
        for item in assessments
    ]

    if len(assessment_ids) != len(set(assessment_ids)):

        raise ActivationProgressError(
            "Duplicate milestone assessments detected."
        )

    expected_ids = set(configured)

    actual_ids = set(assessment_ids)

    missing_ids = expected_ids - actual_ids

    unexpected_ids = actual_ids - expected_ids

    if missing_ids:

        raise ActivationProgressError(
            f"Missing milestone assessments: "
            f"{sorted(missing_ids)}"
        )

    if unexpected_ids:

        raise ActivationProgressError(
            f"Unexpected milestone assessments: "
            f"{sorted(unexpected_ids)}"
        )

    for assessment in assessments:

        milestone = configured[
            assessment.milestone_id
        ]

        if assessment.required != milestone.required:

            raise ActivationProgressError(
                f"Required flag mismatch: "
                f"{assessment.milestone_id}"
            )

        if assessment.weight != milestone.weight:

            raise ActivationProgressError(
                f"Milestone weight mismatch: "
                f"{assessment.milestone_id}"
            )

        if assessment.threshold != milestone.threshold:

            raise ActivationProgressError(
                f"Milestone threshold mismatch: "
                f"{assessment.milestone_id}"
            )

        if assessment.milestone_name != milestone.name:

            raise ActivationProgressError(
                f"Milestone name mismatch: "
                f"{assessment.milestone_id}"
            )


def calculate_percentage(
    numerator: float,
    denominator: float,
) -> float:
    """
    Calculate a percentage rounded to two decimal places.
    """

    if not (
        math.isfinite(numerator)
        and math.isfinite(denominator)
    ):

        raise ActivationProgressError(
            "Percentage inputs must be finite."
        )

    if denominator <= 0:

        raise ActivationProgressError(
            "Percentage denominator must be positive."
        )

    if numerator < 0 or numerator > denominator:

        raise ActivationProgressError(
            "Percentage numerator is outside valid bounds."
        )

    return round(
        (numerator / denominator) * 100,
        2,
    )


def calculate_activation_progress(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
) -> ActivationProgress:
    """
    Calculate weighted progress, evidence coverage
    and required milestone completion.
    """

    validate_assessment_consistency(
        definition,
        assessments,
    )

    total_milestones = len(
        definition.milestones
    )

    met_milestones = [
        item
        for item in assessments
        if item.status == MilestoneStatus.MET
    ]

    not_met_milestones = [
        item
        for item in assessments
        if item.status == MilestoneStatus.NOT_MET
    ]

    unknown_milestones = [
        item
        for item in assessments
        if item.status == MilestoneStatus.UNKNOWN
    ]

    required_milestones = [
        item
        for item in assessments
        if item.required
    ]

    required_milestones_met = [
        item
        for item in required_milestones
        if item.status == MilestoneStatus.MET
    ]

    total_weight = math.fsum(
        milestone.weight
        for milestone in definition.milestones
    )

    achieved_weight = math.fsum(
        item.weight
        for item in met_milestones
    )

    completion_percentage = calculate_percentage(
        achieved_weight,
        total_weight,
    )

    assessed_milestones = (
        len(met_milestones)
        + len(not_met_milestones)
    )

    evidence_coverage_percentage = (
        calculate_percentage(
            assessed_milestones,
            total_milestones,
        )
    )

    all_required_milestones_met = (
        len(required_milestones) > 0
        and len(required_milestones_met)
        == len(required_milestones)
    )

    return ActivationProgress(
        total_milestones=total_milestones,
        met_milestones=len(met_milestones),
        not_met_milestones=len(not_met_milestones),
        unknown_milestones=len(unknown_milestones),
        required_milestones=len(required_milestones),
        required_milestones_met=len(
            required_milestones_met
        ),
        completion_percentage=completion_percentage,
        evidence_coverage_percentage=(
            evidence_coverage_percentage
        ),
        all_required_milestones_met=(
            all_required_milestones_met
        ),
    )
