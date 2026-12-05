"""
Tests for deterministic Time-to-Value assessment.

Agent #5 - Customer Activation Agent V0.1.0
"""

from datetime import datetime, timedelta, timezone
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
)

from agents.customer_activation.time_to_value import (
    TimeToValueError,
    calculate_duration_days,
    get_observed_activation_timestamp,
    assess_time_to_value,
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

    return context, assessments, assessed_at


def assess_scenario(name, definition):

    context, assessments, assessed_at = (
        get_scenario_inputs(name, definition)
    )

    return assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )


# --------------------------------------------------
# Synthetic scenario assessments: 10 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,elapsed,actual,exceeded",
    [
        ("fully_activated", 7, 5, False),
        ("partially_activated", 7, None, False),
        ("delayed_activation", 21, None, True),
        ("not_started", 7, None, False),
        ("missing_evidence", 7, None, False),
        ("unverified_evidence", 7, None, False),
        ("incorrect_customer", 7, None, False),
        ("future_dated_evidence", 7, None, False),
        ("conflicting_evidence", 7, None, False),
        ("optional_milestone_incomplete", 7, 5, False),
    ],
)
def test_scenario_time_to_value(
    definition,
    scenario,
    elapsed,
    actual,
    exceeded,
):

    result = assess_scenario(
        scenario,
        definition,
    )

    assert result.elapsed_days == elapsed

    assert result.actual_time_to_value_days == actual

    assert result.target_exceeded is exceeded

    assert result.target_days_to_activation == 14

    if actual is None:

        assert result.activated_at is None

    else:

        assert result.activated_at is not None


# --------------------------------------------------
# Duration calculations: 5 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "hours,expected_days",
    [
        (0, 0.0),
        (12, 0.5),
        (24, 1.0),
        (36, 1.5),
    ],
)
def test_duration_calculation(
    hours,
    expected_days,
):

    start = ASSESSMENT_DATE

    end = start + timedelta(hours=hours)

    assert calculate_duration_days(
        start,
        end,
    ) == expected_days


def test_duration_across_timezones():

    start = datetime(
        2026, 12, 1, 12, 0,
        tzinfo=timezone.utc,
    )

    end = datetime(
        2026, 12, 2, 17, 30,
        tzinfo=timezone(
            timedelta(hours=5, minutes=30)
        ),
    )

    assert calculate_duration_days(
        start,
        end,
    ) == 1.0


# --------------------------------------------------
# Invalid timestamp handling: 5 tests
# --------------------------------------------------

def test_naive_start_timestamp():

    start = ASSESSMENT_DATE.replace(
        tzinfo=None
    )

    with pytest.raises(
        TimeToValueError,
        match="timezone-aware",
    ):

        calculate_duration_days(
            start,
            ASSESSMENT_DATE,
        )


def test_naive_end_timestamp():

    end = ASSESSMENT_DATE.replace(
        tzinfo=None
    )

    with pytest.raises(
        TimeToValueError,
        match="timezone-aware",
    ):

        calculate_duration_days(
            ASSESSMENT_DATE,
            end,
        )


def test_end_precedes_start():

    with pytest.raises(
        TimeToValueError,
        match="cannot precede",
    ):

        calculate_duration_days(
            ASSESSMENT_DATE,
            ASSESSMENT_DATE - timedelta(days=1),
        )


def test_milestone_achievement_before_start(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    assessments[0] = assessments[0].model_copy(
        update={
            "achieved_at": (
                context.activation_started_at
                - timedelta(days=1)
            )
        }
    )

    with pytest.raises(
        TimeToValueError,
        match="precedes activation start",
    ):

        assess_time_to_value(
            context,
            definition,
            assessments,
            assessed_at,
        )


def test_milestone_achievement_after_assessment(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    assessments[0] = assessments[0].model_copy(
        update={
            "achieved_at": (
                assessed_at + timedelta(days=1)
            )
        }
    )

    with pytest.raises(
        TimeToValueError,
        match="occurs after assessment",
    ):

        assess_time_to_value(
            context,
            definition,
            assessments,
            assessed_at,
        )


# --------------------------------------------------
# Target boundary conditions: 5 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "elapsed_days,expected_exceeded",
    [
        (13, False),
        (14, False),
        (15, True),
    ],
)
def test_incomplete_activation_target_boundary(
    definition,
    elapsed_days,
    expected_exceeded,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "not_started",
            definition,
        )
    )

    context.activation_started_at = (
        assessed_at
        - timedelta(days=elapsed_days)
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.elapsed_days == elapsed_days

    assert result.target_exceeded is expected_exceeded

    assert result.actual_time_to_value_days is None


def test_activation_exactly_on_target(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    activated_at = (
        get_observed_activation_timestamp(
            assessments
        )
    )

    context.activation_started_at = (
        activated_at - timedelta(days=14)
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.actual_time_to_value_days == 14

    assert result.target_exceeded is False


def test_unrounded_duration_used_for_target(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    activated_at = (
        get_observed_activation_timestamp(
            assessments
        )
    )

    context.activation_started_at = (
        activated_at
        - timedelta(days=14, seconds=1)
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.actual_time_to_value_days == 14.0

    assert result.target_exceeded is True


# --------------------------------------------------
# Missing temporal information: 3 tests
# --------------------------------------------------

def test_unknown_activation_start(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    context.activation_started_at = None

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.elapsed_days is None

    assert result.activated_at is None

    assert result.actual_time_to_value_days is None

    assert result.target_exceeded is None


def test_missing_required_achievement_timestamp(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    assessments[0] = assessments[0].model_copy(
        update={"achieved_at": None}
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.elapsed_days == 7

    assert result.activated_at is None

    assert result.actual_time_to_value_days is None

    assert result.target_exceeded is None


def test_missing_optional_achievement_timestamp(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    optional_index = next(
        index
        for index, item in enumerate(assessments)
        if not item.required
    )

    assessments[optional_index] = (
        assessments[optional_index].model_copy(
            update={"achieved_at": None}
        )
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.actual_time_to_value_days == 5

    assert result.target_exceeded is False


# --------------------------------------------------
# Business logic and data integrity: 7 tests
# --------------------------------------------------

def test_historical_activation_preserves_target(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    later_assessment = (
        context.activation_started_at
        + timedelta(days=30)
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        later_assessment,
    )

    assert result.elapsed_days == 30

    assert result.actual_time_to_value_days == 5

    assert result.target_exceeded is False


def test_optional_milestones_do_not_delay_activation(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    required_timestamps = [
        item.achieved_at
        for item in assessments
        if item.required
    ]

    optional_timestamps = [
        item.achieved_at
        for item in assessments
        if not item.required
    ]

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.activated_at == max(
        required_timestamps
    )

    assert result.activated_at < max(
        optional_timestamps
    )


def test_overdue_missing_evidence(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "missing_evidence",
            definition,
        )
    )

    context.activation_started_at = (
        assessed_at - timedelta(days=21)
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert result.elapsed_days == 21

    assert result.target_exceeded is True

    assert result.actual_time_to_value_days is None

    assert result.activated_at is None


def test_incomplete_assessment_set_rejected(
    definition,
):

    context, assessments, assessed_at = (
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

        assess_time_to_value(
            context,
            definition,
            assessments,
            assessed_at,
        )


def test_assessment_order_independence(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    first = assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    second = assess_time_to_value(
        context,
        definition,
        list(reversed(assessments)),
        assessed_at,
    )

    assert first.model_dump() == second.model_dump()


def test_inputs_not_modified(
    definition,
):

    context, assessments, assessed_at = (
        get_scenario_inputs(
            "fully_activated",
            definition,
        )
    )

    context_before = context.model_dump()

    assessments_before = [
        item.model_dump()
        for item in assessments
    ]

    assess_time_to_value(
        context,
        definition,
        assessments,
        assessed_at,
    )

    assert context.model_dump() == context_before

    assert [
        item.model_dump()
        for item in assessments
    ] == assessments_before


def test_crm_product_independence():

    definition = load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/crm_activation_v1.json"
    )

    context = create_context(
        days_since_start=10
    )

    evidence = [
        create_evidence(
            evidence_id=f"CRM-E{index:03}",
            evidence_key=milestone.evidence_key,
            evidence_type=milestone.evidence_type,
            value=milestone.threshold,
            days_ago=5,
        )
        for index, milestone in enumerate(
            definition.milestones,
            start=1,
        )
    ]

    validation = validate_evidence(
        evidence,
        context,
        definition,
        ASSESSMENT_DATE,
    )

    assessments = evaluate_milestones(
        definition,
        validation,
    )

    result = assess_time_to_value(
        context,
        definition,
        assessments,
        ASSESSMENT_DATE,
    )

    assert result.elapsed_days == 10

    assert result.actual_time_to_value_days == 5

    assert result.target_days_to_activation == 21

    assert result.target_exceeded is False
