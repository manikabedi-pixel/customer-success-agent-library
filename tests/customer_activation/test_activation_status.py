"""
Tests for deterministic activation status determination.

Agent #5 - Customer Activation Agent V0.1.0
"""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationContext,
    ActivationStatus,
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
    calculate_activation_progress,
)

from agents.customer_activation.time_to_value import (
    assess_time_to_value,
)

from agents.customer_activation.activation_status import (
    ActivationStatusError,
    determine_activation_status,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    ASSESSMENT_DATE,
    create_context,
    create_analytics_evidence,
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


def build_assessment_inputs(
    definition,
    context,
    evidence,
    assessed_at=ASSESSMENT_DATE,
):

    validation = validate_evidence(
        evidence,
        context,
        definition,
        assessed_at,
    )

    assessments = evaluate_milestones(
        definition,
        validation,
    )

    progress = calculate_activation_progress(
        definition,
        assessments,
    )

    ttv = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    return assessments, progress, ttv


def get_scenario_inputs(name, definition):

    scenario = generate_scenarios()[name]

    context = ActivationContext.model_validate(
        scenario["context"]
    )

    evidence = [
        ProductUsageEvidence.model_validate(item)
        for item in scenario["evidence"]
    ]

    assessed_at = datetime.fromisoformat(
        scenario["assessed_at"]
    )

    return build_assessment_inputs(
        definition,
        context,
        evidence,
        assessed_at,
    )


def classify_scenario(name, definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            name,
            definition,
        )
    )

    return determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )


def classify_observations(
    definition,
    context,
    evidence,
):

    assessments, progress, ttv = (
        build_assessment_inputs(
            definition,
            context,
            evidence,
        )
    )

    return determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )


# --------------------------------------------------
# Original synthetic scenarios: 10 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("fully_activated", ActivationStatus.ACTIVATED),
        ("partially_activated", ActivationStatus.IN_PROGRESS),
        ("delayed_activation", ActivationStatus.AT_RISK),
        ("not_started", ActivationStatus.NOT_STARTED),
        ("missing_evidence", ActivationStatus.NOT_ASSESSABLE),
        ("unverified_evidence", ActivationStatus.NOT_ASSESSABLE),
        ("incorrect_customer", ActivationStatus.NOT_ASSESSABLE),
        ("future_dated_evidence", ActivationStatus.NOT_ASSESSABLE),
        ("conflicting_evidence", ActivationStatus.IN_PROGRESS),
        ("optional_milestone_incomplete", ActivationStatus.ACTIVATED),
    ],
)
def test_scenario_activation_status(
    definition,
    scenario,
    expected,
):

    result = classify_scenario(
        scenario,
        definition,
    )

    assert result.status == expected

    assert result.rationale.strip()


# --------------------------------------------------
# Activation eligibility and target performance:
# 5 tests
# --------------------------------------------------

def test_optional_milestone_does_not_prevent_activation(
    definition,
):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "optional_milestone_incomplete",
            definition,
        )
    )

    result = determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )

    assert progress.completion_percentage < 100

    assert result.status == ActivationStatus.ACTIVATED


def test_late_activation_remains_activated(definition):

    context = create_context(
        days_since_start=30
    )

    result = classify_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert result.status == ActivationStatus.ACTIVATED

    assert "exceeded" in result.rationale


def test_optional_evidence_missing_after_activation(
    definition,
):

    evidence = create_analytics_evidence()[:3]

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.ACTIVATED


def test_incomplete_activation_exactly_on_target(
    definition,
):

    context = create_context(
        days_since_start=14
    )

    evidence = create_analytics_evidence(
        data_source=1,
        dashboard=0,
        business_value=0,
        team_members=0,
    )

    result = classify_observations(
        definition,
        context,
        evidence,
    )

    assert result.status == ActivationStatus.IN_PROGRESS


def test_overdue_customer_with_no_required_achievement(
    definition,
):

    context = create_context(
        days_since_start=21
    )

    evidence = create_analytics_evidence(
        data_source=0,
        dashboard=0,
        business_value=0,
        team_members=0,
    )

    result = classify_observations(
        definition,
        context,
        evidence,
    )

    assert result.status == ActivationStatus.AT_RISK


# --------------------------------------------------
# Incomplete evidence and decision precedence:
# 7 tests
# --------------------------------------------------

def test_overdue_missing_evidence_not_assessable(
    definition,
):

    result = classify_observations(
        definition,
        create_context(days_since_start=21),
        [],
    )

    assert result.status == ActivationStatus.NOT_ASSESSABLE

    assert "inactivity cannot be inferred" in result.rationale


def test_optional_progress_only_not_assessable(
    definition,
):

    evidence = [
        create_analytics_evidence()[3]
    ]

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.NOT_ASSESSABLE


def test_partial_required_progress_with_unknowns(
    definition,
):

    evidence = [
        create_analytics_evidence()[0]
    ]

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.IN_PROGRESS


def test_overdue_progress_with_only_unknown_remaining(
    definition,
):

    evidence = [
        create_analytics_evidence()[0]
    ]

    result = classify_observations(
        definition,
        create_context(days_since_start=21),
        evidence,
    )

    assert result.status == ActivationStatus.IN_PROGRESS

    assert "target window has elapsed" in result.rationale


def test_overdue_known_failure_with_unknowns(
    definition,
):

    evidence = [
        create_analytics_evidence(
            data_source=0
        )[0]
    ]

    result = classify_observations(
        definition,
        create_context(days_since_start=21),
        evidence,
    )

    assert result.status == ActivationStatus.AT_RISK


def test_partial_negative_evidence_not_assessable(
    definition,
):

    evidence = [
        create_analytics_evidence(
            data_source=0
        )[0]
    ]

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.NOT_ASSESSABLE


def test_optional_achievement_not_required_progress(
    definition,
):

    evidence = create_analytics_evidence(
        data_source=0,
        dashboard=0,
        business_value=0,
        team_members=3,
    )

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.NOT_STARTED


# --------------------------------------------------
# Unknown activation start: 3 tests
# --------------------------------------------------

def test_activated_with_unknown_start(definition):

    context = create_context()

    context.activation_started_at = None

    result = classify_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert result.status == ActivationStatus.ACTIVATED

    assert "could not be established" in result.rationale


def test_partial_progress_with_unknown_start(
    definition,
):

    context = create_context()

    context.activation_started_at = None

    evidence = create_analytics_evidence(
        data_source=1,
        dashboard=0,
        business_value=0,
        team_members=0,
    )

    result = classify_observations(
        definition,
        context,
        evidence,
    )

    assert result.status == ActivationStatus.IN_PROGRESS

    assert "cannot currently be assessed" in result.rationale


def test_no_achievement_with_unknown_start(
    definition,
):

    context = create_context()

    context.activation_started_at = None

    evidence = create_analytics_evidence(
        data_source=0,
        dashboard=0,
        business_value=0,
        team_members=0,
    )

    result = classify_observations(
        definition,
        context,
        evidence,
    )

    assert result.status == ActivationStatus.NOT_STARTED


# --------------------------------------------------
# Input consistency and validation: 5 tests
# --------------------------------------------------

def test_inconsistent_progress_rejected(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "partially_activated",
            definition,
        )
    )

    incorrect_progress = progress.model_copy(
        update={"completion_percentage": 99.0}
    )

    with pytest.raises(
        ActivationStatusError,
        match="progress is inconsistent",
    ):

        determine_activation_status(
            definition,
            assessments,
            incorrect_progress,
            ttv,
        )


def test_inconsistent_target_rejected(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    incorrect_ttv = ttv.model_copy(
        update={"target_days_to_activation": 99}
    )

    with pytest.raises(
        ActivationStatusError,
        match="target is inconsistent",
    ):

        determine_activation_status(
            definition,
            assessments,
            progress,
            incorrect_ttv,
        )


def test_activation_timestamp_with_incomplete_milestones(
    definition,
):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "partially_activated",
            definition,
        )
    )

    incorrect_ttv = ttv.model_copy(
        update={
            "activated_at": (
                ASSESSMENT_DATE
                - timedelta(days=1)
            ),
            "actual_time_to_value_days": 6.0,
        }
    )

    with pytest.raises(
        ActivationStatusError,
        match="required milestones remain incomplete",
    ):

        determine_activation_status(
            definition,
            assessments,
            progress,
            incorrect_ttv,
        )


def test_missing_assessment_rejected(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    assessments.pop()

    with pytest.raises(
        ActivationProgressError,
        match="Missing milestone assessments",
    ):

        determine_activation_status(
            definition,
            assessments,
            progress,
            ttv,
        )


def test_duplicate_assessment_rejected(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    assessments.append(
        assessments[0].model_copy(deep=True)
    )

    with pytest.raises(
        ActivationProgressError,
        match="Duplicate milestone assessments",
    ):

        determine_activation_status(
            definition,
            assessments,
            progress,
            ttv,
        )


# --------------------------------------------------
# Explainability and data integrity: 5 tests
# --------------------------------------------------

def test_every_classification_has_rationale(
    definition,
):

    for name in generate_scenarios():

        result = classify_scenario(
            name,
            definition,
        )

        assert isinstance(result.rationale, str)

        assert result.rationale.strip()


def test_status_is_order_independent(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "conflicting_evidence",
            definition,
        )
    )

    first = determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )

    second = determine_activation_status(
        definition,
        list(reversed(assessments)),
        progress,
        ttv,
    )

    assert first == second


def test_status_does_not_modify_inputs(definition):

    assessments, progress, ttv = (
        get_scenario_inputs(
            "conflicting_evidence",
            definition,
        )
    )

    before_assessments = [
        item.model_dump()
        for item in assessments
    ]

    before_progress = progress.model_dump()

    before_ttv = ttv.model_dump()

    determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )

    assert [
        item.model_dump()
        for item in assessments
    ] == before_assessments

    assert progress.model_dump() == before_progress

    assert ttv.model_dump() == before_ttv


def test_all_activation_statuses_represented(
    definition,
):

    observed_statuses = {
        classify_scenario(
            name,
            definition,
        ).status
        for name in generate_scenarios()
    }

    assert observed_statuses == set(
        ActivationStatus
    )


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

    result = classify_observations(
        definition,
        create_context(),
        evidence,
    )

    assert result.status == ActivationStatus.ACTIVATED
