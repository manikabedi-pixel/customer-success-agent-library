"""
Tests for deterministic milestone evaluation.

Agent #5 - Customer Activation Agent V0.1.0
"""

from datetime import timedelta
from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationContext,
    ComparisonOperator,
    MilestoneStatus,
    ProductUsageEvidence,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.evidence_validator import (
    validate_evidence,
)

from agents.customer_activation.milestone_evaluator import (
    compare_values,
    evaluate_milestone,
    evaluate_milestones,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    ASSESSMENT_DATE,
    create_context,
    create_evidence,
    create_analytics_evidence,
    generate_scenarios,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def definition():

    return load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/analytics_activation_v1.json"
    )


def evaluate_scenario(name, definition):

    scenario = generate_scenarios()[name]

    context = ActivationContext.model_validate(
        scenario["context"]
    )

    evidence = [
        ProductUsageEvidence.model_validate(item)
        for item in scenario["evidence"]
    ]

    validation = validate_evidence(
        evidence,
        context,
        definition,
        ASSESSMENT_DATE,
    )

    return evaluate_milestones(
        definition,
        validation,
    )


def evaluate_observations(evidence, definition):

    validation = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    return evaluate_milestones(
        definition,
        validation,
    )


@pytest.mark.parametrize(
    "comparison,value,threshold,expected",
    [
        (ComparisonOperator.EQUAL, 1, 1, True),
        (ComparisonOperator.EQUAL, 0, 1, False),
        (ComparisonOperator.GREATER_THAN, 6, 5, True),
        (ComparisonOperator.GREATER_THAN, 5, 5, False),
        (ComparisonOperator.GREATER_THAN_OR_EQUAL, 5, 5, True),
        (ComparisonOperator.GREATER_THAN_OR_EQUAL, 4, 5, False),
        (ComparisonOperator.LESS_THAN, 4, 5, True),
        (ComparisonOperator.LESS_THAN, 5, 5, False),
        (ComparisonOperator.LESS_THAN_OR_EQUAL, 5, 5, True),
        (ComparisonOperator.LESS_THAN_OR_EQUAL, 6, 5, False),
    ],
)
def test_comparison_operators(
    comparison,
    value,
    threshold,
    expected,
):

    assert compare_values(
        value,
        threshold,
        comparison,
    ) is expected


@pytest.mark.parametrize(
    "scenario_name,expected_counts",
    [
        ("fully_activated", (4, 0, 0)),
        ("partially_activated", (1, 3, 0)),
        ("delayed_activation", (1, 3, 0)),
        ("not_started", (0, 4, 0)),
        ("missing_evidence", (0, 0, 4)),
        ("unverified_evidence", (0, 0, 4)),
        ("incorrect_customer", (0, 0, 4)),
        ("future_dated_evidence", (0, 0, 4)),
        ("conflicting_evidence", (3, 0, 1)),
        ("optional_milestone_incomplete", (3, 1, 0)),
    ],
)
def test_scenario_milestone_counts(
    definition,
    scenario_name,
    expected_counts,
):

    assessments = evaluate_scenario(
        scenario_name,
        definition,
    )

    actual_counts = (
        sum(
            item.status == MilestoneStatus.MET
            for item in assessments
        ),
        sum(
            item.status == MilestoneStatus.NOT_MET
            for item in assessments
        ),
        sum(
            item.status == MilestoneStatus.UNKNOWN
            for item in assessments
        ),
    )

    assert actual_counts == expected_counts


def test_milestone_order_preserved(definition):

    assessments = evaluate_scenario(
        "fully_activated",
        definition,
    )

    assert [
        item.milestone_id
        for item in assessments
    ] == [
        milestone.milestone_id
        for milestone in definition.milestones
    ]


def test_milestone_metadata_preserved(definition):

    assessments = evaluate_scenario(
        "fully_activated",
        definition,
    )

    for assessment, milestone in zip(
        assessments,
        definition.milestones,
    ):

        assert assessment.milestone_name == milestone.name
        assert assessment.required == milestone.required
        assert assessment.weight == milestone.weight
        assert assessment.threshold == milestone.threshold


def test_met_milestone_has_evidence(definition):

    assessments = evaluate_scenario(
        "fully_activated",
        definition,
    )

    for item in assessments:

        assert item.status == MilestoneStatus.MET
        assert item.evidence_ids
        assert item.observed_value is not None
        assert item.achieved_at is not None


def test_not_met_has_no_achievement_timestamp(definition):

    assessments = evaluate_scenario(
        "not_started",
        definition,
    )

    for item in assessments:

        assert item.status == MilestoneStatus.NOT_MET
        assert item.achieved_at is None
        assert item.observed_value == 0
        assert item.evidence_ids


def test_unknown_does_not_imply_zero(definition):

    assessments = evaluate_scenario(
        "missing_evidence",
        definition,
    )

    for item in assessments:

        assert item.status == MilestoneStatus.UNKNOWN
        assert item.observed_value is None
        assert item.achieved_at is None


def test_conflict_preserves_evidence_references(definition):

    assessments = evaluate_scenario(
        "conflicting_evidence",
        definition,
    )

    dashboard = next(
        item
        for item in assessments
        if item.milestone_id == "M002"
    )

    assert dashboard.status == MilestoneStatus.UNKNOWN
    assert set(dashboard.evidence_ids) == {"E002", "E005"}
    assert dashboard.observed_value is None
    assert dashboard.achieved_at is None
    assert "Human review" in dashboard.rationale


def test_optional_milestone_evaluated_independently(definition):

    assessments = evaluate_scenario(
        "optional_milestone_incomplete",
        definition,
    )

    required = [
        item
        for item in assessments
        if item.required
    ]

    optional = [
        item
        for item in assessments
        if not item.required
    ]

    assert all(
        item.status == MilestoneStatus.MET
        for item in required
    )

    assert len(optional) == 1
    assert optional[0].status == MilestoneStatus.NOT_MET


def test_latest_observation_selected(definition):

    evidence = create_analytics_evidence()

    later = evidence[0].model_copy(deep=True)

    later.evidence_id = "E005"
    later.value = 0
    later.observed_at += timedelta(days=1)

    evidence.append(later)

    assessment = evaluate_observations(
        evidence,
        definition,
    )[0]

    assert assessment.status == MilestoneStatus.NOT_MET
    assert assessment.observed_value == 0
    assert assessment.evidence_ids == ["E005"]


def test_historical_failure_followed_by_success(definition):

    evidence = create_analytics_evidence()

    earlier = evidence[0].model_copy(deep=True)

    earlier.evidence_id = "E005"
    earlier.value = 0
    earlier.observed_at -= timedelta(days=1)

    evidence.append(earlier)

    assessment = evaluate_observations(
        evidence,
        definition,
    )[0]

    assert assessment.status == MilestoneStatus.MET

    assert assessment.achieved_at == (
        evidence[0].observed_at
    )


def test_consecutive_qualifying_observations(definition):

    evidence = create_analytics_evidence()

    later = evidence[0].model_copy(deep=True)

    later.evidence_id = "E005"
    later.value = 2
    later.observed_at += timedelta(days=1)

    evidence.append(later)

    assessment = evaluate_observations(
        evidence,
        definition,
    )[0]

    assert assessment.status == MilestoneStatus.MET
    assert assessment.observed_value == 2

    assert assessment.achieved_at == (
        evidence[0].observed_at
    )

    assert set(assessment.evidence_ids) == {
        "E001",
        "E005",
    }


def test_achievement_timestamp_resets_after_failure(definition):

    evidence = create_analytics_evidence()

    failure = evidence[0].model_copy(deep=True)

    failure.evidence_id = "E005"
    failure.value = 0
    failure.observed_at += timedelta(days=1)

    recovery = failure.model_copy(deep=True)

    recovery.evidence_id = "E006"
    recovery.value = 1
    recovery.observed_at += timedelta(days=1)

    evidence.extend([failure, recovery])

    assessment = evaluate_observations(
        evidence,
        definition,
    )[0]

    assert assessment.status == MilestoneStatus.MET
    assert assessment.achieved_at == recovery.observed_at
    assert assessment.evidence_ids == ["E006"]


def test_same_timestamp_agreeing_observations(definition):

    evidence = create_analytics_evidence()

    additional = evidence[0].model_copy(deep=True)

    additional.evidence_id = "E005"

    evidence.append(additional)

    assessment = evaluate_observations(
        evidence,
        definition,
    )[0]

    assert assessment.status == MilestoneStatus.MET

    assert set(assessment.evidence_ids) == {
        "E001",
        "E005",
    }


def test_evaluation_does_not_modify_input(definition):

    evidence = create_analytics_evidence()

    validation = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    before = [
        item.model_dump()
        for item in validation.accepted_evidence
    ]

    evaluate_milestones(
        definition,
        validation,
    )

    after = [
        item.model_dump()
        for item in validation.accepted_evidence
    ]

    assert before == after


def test_evaluation_is_order_independent(definition):

    evidence = create_analytics_evidence()

    first = evaluate_observations(
        evidence,
        definition,
    )

    second = evaluate_observations(
        list(reversed(evidence)),
        definition,
    )

    assert [
        item.model_dump()
        for item in first
    ] == [
        item.model_dump()
        for item in second
    ]


def test_single_milestone_evaluation(definition):

    validation = validate_evidence(
        create_analytics_evidence(),
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assessment = evaluate_milestone(
        definition.milestones[0],
        validation,
    )

    assert assessment.milestone_id == "M001"
    assert assessment.status == MilestoneStatus.MET


def test_crm_product_independence():

    definition = load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/crm_activation_v1.json"
    )

    evidence = [
        create_evidence(
            evidence_id=f"CRM-E{index:03}",
            evidence_key=milestone.evidence_key,
            value=milestone.threshold,
            evidence_type=milestone.evidence_type,
        )
        for index, milestone in enumerate(
            definition.milestones,
            start=1,
        )
    ]

    validation = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assessments = evaluate_milestones(
        definition,
        validation,
    )

    assert len(assessments) == 4

    assert all(
        item.status == MilestoneStatus.MET
        for item in assessments
    )


def test_assessments_are_serializable(definition):

    assessments = evaluate_scenario(
        "fully_activated",
        definition,
    )

    for item in assessments:

        serialized = item.model_dump(mode="json")

        assert serialized["status"] == "met"
        assert isinstance(serialized["achieved_at"], str)
        assert isinstance(serialized["evidence_ids"], list)
