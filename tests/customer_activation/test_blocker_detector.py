"""
Tests for deterministic activation blocker detection.

Agent #5 - Customer Activation Agent V0.1.0
"""

from datetime import datetime
from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationContext,
    ActivationStatus,
    BlockerSeverity,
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
    calculate_activation_progress,
)

from agents.customer_activation.time_to_value import (
    assess_time_to_value,
)

from agents.customer_activation.activation_status import (
    determine_activation_status,
)

from agents.customer_activation.blocker_detector import (
    BlockerDetectionError,
    SEVERITY_ORDER,
    detect_activation_blockers,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    ASSESSMENT_DATE,
    create_context,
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


def build_inputs(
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

    status = determine_activation_status(
        definition,
        assessments,
        progress,
        ttv,
    )

    return {
        "context": context,
        "definition": definition,
        "assessments": assessments,
        "progress": progress,
        "time_to_value": ttv,
        "activation_status": status.status,
        "evidence_validation": validation,
    }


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

    return build_inputs(
        definition,
        context,
        evidence,
        assessed_at,
    )


def get_blockers(name, definition):

    return detect_activation_blockers(
        **get_scenario_inputs(name, definition)
    )


def detect_observations(
    definition,
    context,
    evidence,
):

    return detect_activation_blockers(
        **build_inputs(
            definition,
            context,
            evidence,
        )
    )


# --------------------------------------------------
# Original synthetic scenarios: 10 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,expected_count",
    [
        ("fully_activated", 0),
        ("partially_activated", 2),
        ("delayed_activation", 3),
        ("not_started", 3),
        ("missing_evidence", 3),
        ("unverified_evidence", 4),
        ("incorrect_customer", 4),
        ("future_dated_evidence", 4),
        ("conflicting_evidence", 1),
        ("optional_milestone_incomplete", 0),
    ],
)
def test_scenario_blocker_counts(
    definition,
    scenario,
    expected_count,
):

    blockers = get_blockers(
        scenario,
        definition,
    )

    assert len(blockers) == expected_count


# --------------------------------------------------
# Severity and investigation priorities: 5 tests
# --------------------------------------------------

def test_partial_activation_medium_severity(
    definition,
):

    blockers = get_blockers(
        "partially_activated",
        definition,
    )

    assert len(blockers) == 2

    assert all(
        item.severity == BlockerSeverity.MEDIUM
        for item in blockers
    )


def test_delayed_activation_high_severity(
    definition,
):

    blockers = get_blockers(
        "delayed_activation",
        definition,
    )

    assert len(blockers) == 3

    assert all(
        item.severity == BlockerSeverity.HIGH
        for item in blockers
    )


def test_customer_mismatch_high_severity(
    definition,
):

    blockers = get_blockers(
        "incorrect_customer",
        definition,
    )

    quality = [
        item
        for item in blockers
        if item.category == "evidence_quality"
    ]

    assert len(quality) == 1

    assert quality[0].severity == BlockerSeverity.HIGH

    assert "customer_mismatch" in quality[0].description


def test_overdue_missing_evidence_high_priority(
    definition,
):

    context = create_context(
        days_since_start=21
    )

    inputs = build_inputs(
        definition,
        context,
        [],
    )

    blockers = detect_activation_blockers(
        **inputs
    )

    assert (
        inputs["activation_status"]
        == ActivationStatus.NOT_ASSESSABLE
    )

    assert len(blockers) == 4

    assert all(
        item.severity == BlockerSeverity.HIGH
        for item in blockers
    )

    assert any(
        item.category == "activation_delay"
        for item in blockers
    )


def test_late_activation_not_current_delay(
    definition,
):

    context = create_context(
        days_since_start=30
    )

    inputs = build_inputs(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert inputs["time_to_value"].target_exceeded is True

    assert (
        inputs["activation_status"]
        == ActivationStatus.ACTIVATED
    )

    blockers = detect_activation_blockers(
        **inputs
    )

    assert not any(
        item.category == "activation_delay"
        for item in blockers
    )


# --------------------------------------------------
# Evidence handling and traceability: 6 tests
# --------------------------------------------------

def test_conflict_does_not_duplicate_missing_evidence(
    definition,
):

    blockers = get_blockers(
        "conflicting_evidence",
        definition,
    )

    assert len(blockers) == 1

    assert blockers[0].category == "conflicting_evidence"

    assert blockers[0].related_milestone_ids == ["M002"]

    assert set(blockers[0].evidence_ids) == {
        "E002",
        "E005",
    }


def test_missing_evidence_not_customer_inactivity(
    definition,
):

    blockers = get_blockers(
        "missing_evidence",
        definition,
    )

    assert len(blockers) == 3

    assert all(
        item.category == "missing_milestone_evidence"
        for item in blockers
    )

    assert all(
        "does not establish customer inactivity"
        in item.description
        for item in blockers
    )


def test_rejections_grouped_by_reason(
    definition,
):

    blockers = get_blockers(
        "unverified_evidence",
        definition,
    )

    quality = [
        item
        for item in blockers
        if item.category == "evidence_quality"
    ]

    assert len(quality) == 1

    assert len(quality[0].evidence_ids) == 4

    assert "unverified_evidence" in quality[0].description


def test_identical_duplicates_not_blockers(
    definition,
):

    evidence = create_analytics_evidence()

    evidence.append(
        evidence[0].model_copy(deep=True)
    )

    blockers = detect_observations(
        definition,
        create_context(),
        evidence,
    )

    assert blockers == []


def test_required_gap_preserves_evidence_reference(
    definition,
):

    blockers = get_blockers(
        "partially_activated",
        definition,
    )

    dashboard = next(
        item
        for item in blockers
        if item.related_milestone_ids == ["M002"]
    )

    assert dashboard.evidence_ids == ["E002"]

    assert dashboard.verified is True

    assert (
        "underlying cause has not been established"
        in dashboard.description
    )


def test_optional_milestone_not_activation_blocker(
    definition,
):

    blockers = get_blockers(
        "optional_milestone_incomplete",
        definition,
    )

    assert blockers == []


# --------------------------------------------------
# Temporal assessment limitations: 3 tests
# --------------------------------------------------

def test_missing_activation_start_detected(
    definition,
):

    context = create_context()

    context.activation_started_at = None

    blockers = detect_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert len(blockers) == 1

    assert blockers[0].category == "missing_activation_start"

    assert blockers[0].verified is True


def test_missing_required_achievement_timestamp(
    definition,
):

    inputs = get_scenario_inputs(
        "fully_activated",
        definition,
    )

    assessments = inputs["assessments"]

    assessments[0] = assessments[0].model_copy(
        update={"achieved_at": None}
    )

    inputs["time_to_value"] = assess_time_to_value(
        inputs["context"],
        definition,
        assessments,
        ASSESSMENT_DATE,
    )

    blockers = detect_activation_blockers(
        **inputs
    )

    assert len(blockers) == 1

    assert (
        blockers[0].category
        == "missing_achievement_timestamp"
    )

    assert blockers[0].related_milestone_ids == ["M001"]


def test_missing_optional_timestamp_not_blocker(
    definition,
):

    inputs = get_scenario_inputs(
        "fully_activated",
        definition,
    )

    assessments = inputs["assessments"]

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

    blockers = detect_activation_blockers(
        **inputs
    )

    assert blockers == []


# --------------------------------------------------
# Upstream issues and dependencies: 5 tests
# --------------------------------------------------

def test_reported_upstream_issue_unverified(
    definition,
):

    context = create_context()

    context.known_blockers = [
        "Technical implementation owner not identified."
    ]

    blockers = detect_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert len(blockers) == 1

    assert blockers[0].category == "reported_onboarding_issue"

    assert blockers[0].verified is False

    assert blockers[0].severity == BlockerSeverity.UNASSESSED


def test_reported_dependency_unverified(
    definition,
):

    context = create_context()

    context.known_dependencies = [
        "Salesforce integration requested."
    ]

    blockers = detect_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert len(blockers) == 1

    assert blockers[0].category == "reported_dependency"

    assert blockers[0].verified is False

    assert blockers[0].severity == BlockerSeverity.UNASSESSED


def test_duplicate_upstream_issues_removed(
    definition,
):

    context = create_context()

    context.known_blockers = [
        "Implementation owner missing.",
        "Implementation owner missing.",
    ]

    blockers = detect_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert len(blockers) == 1


def test_upstream_source_references_preserved(
    definition,
):

    context = create_context()

    context.known_dependencies = [
        "Migration scope requires clarification."
    ]

    context.source_references = [
        "synthetic://migration",
        "synthetic://handoff",
    ]

    blockers = detect_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert set(blockers[0].source_references) == {
        "synthetic://migration",
        "synthetic://handoff",
    }


def test_combined_upstream_integration(
    definition,
):

    context = create_context()

    context.known_blockers = [
        "Implementation owner missing.",
        "Task due dates missing.",
        "Migration scope unknown.",
    ]

    context.known_dependencies = [
        "Integration requested.",
        "Migration requirements unclear.",
    ]

    evidence = create_analytics_evidence(
        data_source=1,
        dashboard=0,
        business_value=0,
        team_members=1,
    )

    blockers = detect_observations(
        definition,
        context,
        evidence,
    )

    assert len(blockers) == 7

    assert sum(
        item.verified
        for item in blockers
    ) == 2

    assert sum(
        not item.verified
        for item in blockers
    ) == 5


# --------------------------------------------------
# Governance and input consistency: 6 tests
# --------------------------------------------------

def test_all_blockers_require_human_review(
    definition,
):

    for name in generate_scenarios():

        blockers = get_blockers(
            name,
            definition,
        )

        assert all(
            item.requires_human_review is True
            for item in blockers
        )


def test_no_automatic_critical_severity(
    definition,
):

    for name in generate_scenarios():

        blockers = get_blockers(
            name,
            definition,
        )

        assert all(
            item.severity != BlockerSeverity.CRITICAL
            for item in blockers
        )


def test_inconsistent_activation_status_rejected(
    definition,
):

    inputs = get_scenario_inputs(
        "partially_activated",
        definition,
    )

    inputs["activation_status"] = (
        ActivationStatus.ACTIVATED
    )

    with pytest.raises(
        BlockerDetectionError,
        match="Activation status is inconsistent",
    ):

        detect_activation_blockers(
            **inputs
        )


def test_inconsistent_activation_start_rejected(
    definition,
):

    inputs = get_scenario_inputs(
        "fully_activated",
        definition,
    )

    inputs["context"].activation_started_at = None

    with pytest.raises(
        BlockerDetectionError,
        match="Activation start timestamp is inconsistent",
    ):

        detect_activation_blockers(
            **inputs
        )


def test_blocker_identifiers_unique_and_sorted(
    definition,
):

    for name in generate_scenarios():

        blockers = get_blockers(
            name,
            definition,
        )

        ids = [
            item.blocker_id
            for item in blockers
        ]

        assert len(ids) == len(set(ids))

        ordering = [
            (
                SEVERITY_ORDER[item.severity],
                item.blocker_id,
            )
            for item in blockers
        ]

        assert ordering == sorted(ordering)


def test_blocker_detection_deterministic_and_read_only(
    definition,
):

    inputs = get_scenario_inputs(
        "conflicting_evidence",
        definition,
    )

    context_before = inputs["context"].model_dump()

    assessments_before = [
        item.model_dump()
        for item in inputs["assessments"]
    ]

    first = detect_activation_blockers(
        **inputs
    )

    second = detect_activation_blockers(
        **inputs
    )

    assert [
        item.model_dump()
        for item in first
    ] == [
        item.model_dump()
        for item in second
    ]

    assert inputs["context"].model_dump() == context_before

    assert [
        item.model_dump()
        for item in inputs["assessments"]
    ] == assessments_before
