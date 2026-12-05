"""
Deterministic milestone evaluation engine.

Agent #5 - Customer Activation Agent V0.1.0
"""

import operator

from agents.customer_activation.schemas import (
    ActivationDefinition,
    ActivationMilestone,
    ComparisonOperator,
    MilestoneAssessment,
    MilestoneStatus,
)

from agents.customer_activation.evidence_validator import (
    EvidenceValidationResult,
)


COMPARISON_OPERATORS = {
    ComparisonOperator.EQUAL: operator.eq,
    ComparisonOperator.GREATER_THAN: operator.gt,
    ComparisonOperator.GREATER_THAN_OR_EQUAL: operator.ge,
    ComparisonOperator.LESS_THAN: operator.lt,
    ComparisonOperator.LESS_THAN_OR_EQUAL: operator.le,
}


def compare_values(
    observed_value: float,
    threshold: float,
    comparison_operator: ComparisonOperator,
) -> bool:
    """
    Compare an observed value against a configured threshold.
    """

    comparison = COMPARISON_OPERATORS[
        comparison_operator
    ]

    return comparison(
        observed_value,
        threshold,
    )


def evaluate_milestone(
    milestone: ActivationMilestone,
    validation_result: EvidenceValidationResult,
) -> MilestoneAssessment:
    """
    Evaluate a milestone using eligible product evidence.
    """

    common_fields = {
        "milestone_id": milestone.milestone_id,
        "milestone_name": milestone.name,
        "required": milestone.required,
        "weight": milestone.weight,
        "threshold": milestone.threshold,
    }

    if (
        milestone.milestone_id
        in validation_result.ambiguous_milestone_ids
    ):

        conflicting_ids = sorted({
            evidence_id
            for conflict in validation_result.conflicts
            if (
                conflict.evidence_key
                == milestone.evidence_key
                and conflict.evidence_type
                == milestone.evidence_type
            )
            for evidence_id in conflict.evidence_ids
        })

        return MilestoneAssessment(
            **common_fields,
            status=MilestoneStatus.UNKNOWN,
            evidence_ids=conflicting_ids,
            rationale=(
                "Conflicting observations prevent "
                "a reliable milestone assessment. "
                "Human review is required."
            ),
        )

    matching_evidence = [
        item
        for item in validation_result.accepted_evidence
        if (
            item.evidence_key
            == milestone.evidence_key
            and item.evidence_type
            == milestone.evidence_type
        )
    ]

    if not matching_evidence:

        return MilestoneAssessment(
            **common_fields,
            status=MilestoneStatus.UNKNOWN,
            rationale=(
                "No eligible evidence is available "
                "for this milestone."
            ),
        )

    ordered_evidence = sorted(
        matching_evidence,
        key=lambda item: (
            item.observed_at,
            item.evidence_id,
        ),
    )

    latest = ordered_evidence[-1]

    latest_observations = [
        item
        for item in ordered_evidence
        if item.observed_at == latest.observed_at
    ]

    evidence_ids = sorted({
        item.evidence_id
        for item in latest_observations
    })

    threshold_met = compare_values(
        latest.value,
        milestone.threshold,
        milestone.operator,
    )

    if not threshold_met:

        return MilestoneAssessment(
            **common_fields,
            status=MilestoneStatus.NOT_MET,
            observed_value=latest.value,
            evidence_ids=evidence_ids,
            rationale=(
                f"Latest eligible observation "
                f"{latest.value} does not satisfy "
                f"{milestone.operator.value} "
                f"{milestone.threshold}."
            ),
        )

    achieved_at = latest.observed_at

    qualifying_ids = set(evidence_ids)

    for item in reversed(ordered_evidence):

        if not compare_values(
            item.value,
            milestone.threshold,
            milestone.operator,
        ):

            break

        achieved_at = item.observed_at

        qualifying_ids.add(item.evidence_id)

    return MilestoneAssessment(
        **common_fields,
        status=MilestoneStatus.MET,
        observed_value=latest.value,
        evidence_ids=sorted(qualifying_ids),
        achieved_at=achieved_at,
        rationale=(
            f"Latest eligible observation "
            f"{latest.value} satisfies "
            f"{milestone.operator.value} "
            f"{milestone.threshold}. "
            "Achievement timestamp is based on "
            "the latest sequence of qualifying "
            "observations."
        ),
    )


def evaluate_milestones(
    definition: ActivationDefinition,
    validation_result: EvidenceValidationResult,
) -> list[MilestoneAssessment]:
    """
    Evaluate every configured activation milestone.
    """

    return [
        evaluate_milestone(
            milestone,
            validation_result,
        )
        for milestone in definition.milestones
    ]
