"""
Tests for deterministic weighted activation progress.

Agent #5 - Customer Activation Agent V0.1.0
"""

from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationContext,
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
    evaluate_milestones,
)

from agents.customer_activation.activation_progress import (
    ActivationProgressError,
    calculate_percentage,
    calculate_activation_progress,
    validate_assessment_consistency,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    ASSESSMENT_DATE,
    create_context,
    create_evidence,
    generate_scenarios,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def definition():

    return load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/analytics_activation_v1.json"
    )


def get_assessments(name, definition):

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


def get_progress(name, definition):

    return calculate_activation_progress(
        definition,
        get_assessments(name, definition),
    )


@pytest.mark.parametrize(
    "scenario,completion,coverage,required_met,all_met",
    [
        ("fully_activated", 100.0, 100.0, 3, True),
        ("partially_activated", 14.29, 100.0, 1, False),
        ("delayed_activation", 14.29, 100.0, 1, False),
        ("not_started", 0.0, 100.0, 0, False),
        ("missing_evidence", 0.0, 0.0, 0, False),
        ("unverified_evidence", 0.0, 0.0, 0, False),
        ("incorrect_customer", 0.0, 0.0, 0, False),
        ("future_dated_evidence", 0.0, 0.0, 0, False),
        ("conflicting_evidence", 71.43, 75.0, 2, False),
        ("optional_milestone_incomplete", 85.71, 100.0, 3, True),
    ],
)
def test_scenario_progress(
    definition,
    scenario,
    completion,
    coverage,
    required_met,
    all_met,
):

    progress = get_progress(
        scenario,
        definition,
    )

    assert progress.completion_percentage == completion

    assert progress.evidence_coverage_percentage == coverage

    assert progress.required_milestones_met == required_met

    assert progress.all_required_milestones_met is all_met

    assert progress.total_milestones == 4

    assert progress.required_milestones == 3


@pytest.mark.parametrize(
    "numerator,denominator,expected",
    [
        (0, 7, 0.0),
        (7, 7, 100.0),
        (1, 7, 14.29),
        (2, 7, 28.57),
        (3, 7, 42.86),
        (5, 7, 71.43),
        (6, 7, 85.71),
        (3, 4, 75.0),
    ],
)
def test_percentage_calculation(
    numerator,
    denominator,
    expected,
):

    assert calculate_percentage(
        numerator,
        denominator,
    ) == expected


@pytest.mark.parametrize(
    "numerator,denominator",
    [
        (1, 0),
        (1, -1),
        (-1, 7),
        (8, 7),
        (float("nan"), 7),
        (1, float("inf")),
    ],
)
def test_invalid_percentage_inputs(
    numerator,
    denominator,
):

    with pytest.raises(ActivationProgressError):

        calculate_percentage(
            numerator,
            denominator,
        )


def test_valid_assessment_consistency(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    assert validate_assessment_consistency(
        definition,
        assessments,
    ) is None


def test_missing_milestone_assessment(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    assessments.pop()

    with pytest.raises(
        ActivationProgressError,
        match="Missing milestone assessments",
    ):

        calculate_activation_progress(
            definition,
            assessments,
        )


def test_duplicate_milestone_assessment(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    assessments.append(
        assessments[0].model_copy(deep=True)
    )

    with pytest.raises(
        ActivationProgressError,
        match="Duplicate milestone assessments",
    ):

        calculate_activation_progress(
            definition,
            assessments,
        )


def test_unexpected_milestone_assessment(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    unexpected = assessments[0].model_copy(
        update={"milestone_id": "M999"}
    )

    assessments.append(unexpected)

    with pytest.raises(
        ActivationProgressError,
        match="Unexpected milestone assessments",
    ):

        calculate_activation_progress(
            definition,
            assessments,
        )


@pytest.mark.parametrize(
    "field,value,error_message",
    [
        ("weight", 99.0, "Milestone weight mismatch"),
        ("required", False, "Required flag mismatch"),
        ("threshold", 999.0, "Milestone threshold mismatch"),
    ],
)
def test_modified_assessment_metadata(
    definition,
    field,
    value,
    error_message,
):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    assessments[0] = assessments[0].model_copy(
        update={field: value}
    )

    with pytest.raises(
        ActivationProgressError,
        match=error_message,
    ):

        calculate_activation_progress(
            definition,
            assessments,
        )


def test_milestone_name_mismatch(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    assessments[0] = assessments[0].model_copy(
        update={"milestone_name": "Incorrect name"}
    )

    with pytest.raises(
        ActivationProgressError,
        match="Milestone name mismatch",
    ):

        calculate_activation_progress(
            definition,
            assessments,
        )


def test_milestone_counts_are_consistent(definition):

    for name in generate_scenarios():

        progress = get_progress(
            name,
            definition,
        )

        assert (
            progress.met_milestones
            + progress.not_met_milestones
            + progress.unknown_milestones
            == progress.total_milestones
        )


def test_missing_evidence_differs_from_not_started(
    definition,
):

    missing = get_progress(
        "missing_evidence",
        definition,
    )

    not_started = get_progress(
        "not_started",
        definition,
    )

    assert missing.completion_percentage == 0

    assert not_started.completion_percentage == 0

    assert missing.evidence_coverage_percentage == 0

    assert not_started.evidence_coverage_percentage == 100

    assert missing.unknown_milestones == 4

    assert not_started.not_met_milestones == 4


def test_optional_milestone_does_not_prevent_activation(
    definition,
):

    progress = get_progress(
        "optional_milestone_incomplete",
        definition,
    )

    assert progress.completion_percentage < 100

    assert progress.all_required_milestones_met is True


def test_conflict_preserves_partial_progress(definition):

    progress = get_progress(
        "conflicting_evidence",
        definition,
    )

    assert progress.met_milestones == 3

    assert progress.unknown_milestones == 1

    assert progress.completion_percentage == 71.43

    assert progress.evidence_coverage_percentage == 75

    assert progress.all_required_milestones_met is False


def test_weighted_completion_differs_from_simple_count(
    definition,
):

    progress = get_progress(
        "partially_activated",
        definition,
    )

    unweighted_completion = (
        progress.met_milestones
        / progress.total_milestones
    ) * 100

    assert unweighted_completion == 25

    assert progress.completion_percentage == 14.29


def test_progress_is_order_independent(definition):

    assessments = get_assessments(
        "fully_activated",
        definition,
    )

    first = calculate_activation_progress(
        definition,
        assessments,
    )

    second = calculate_activation_progress(
        definition,
        list(reversed(assessments)),
    )

    assert first.model_dump() == second.model_dump()


def test_progress_does_not_modify_assessments(definition):

    assessments = get_assessments(
        "conflicting_evidence",
        definition,
    )

    before = [
        item.model_dump()
        for item in assessments
    ]

    calculate_activation_progress(
        definition,
        assessments,
    )

    after = [
        item.model_dump()
        for item in assessments
    ]

    assert before == after


def test_crm_product_independence():

    definition = load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/crm_activation_v1.json"
    )

    evidence = [
        create_evidence(
            evidence_id=f"CRM-E{index:03}",
            evidence_key=milestone.evidence_key,
            evidence_type=milestone.evidence_type,
            value=(
                milestone.threshold
                if milestone.required
                else 0
            ),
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

    progress = calculate_activation_progress(
        definition,
        assessments,
    )

    assert progress.completion_percentage == 83.33

    assert progress.evidence_coverage_percentage == 100

    assert progress.required_milestones_met == 3

    assert progress.all_required_milestones_met is True
