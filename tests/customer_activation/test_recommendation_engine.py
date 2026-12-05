"""
Tests for deterministic activation recommendations.

Agent #5 - Customer Activation Agent V0.1.0
"""

from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationBlocker,
    ActivationStatus,
    BlockerSeverity,
    RecommendationPriority,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.blocker_detector import (
    detect_activation_blockers,
)

from agents.customer_activation.recommendation_engine import (
    RecommendationEngineError,
    PRIORITY_ORDER,
    create_blocker_recommendation,
    generate_activation_recommendations,
)

from tests.customer_activation.test_blocker_detector import (
    build_inputs,
    get_scenario_inputs,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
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


def build_recommendation_inputs(inputs):

    blockers = detect_activation_blockers(
        **inputs
    )

    return {
        "definition": inputs["definition"],
        "assessments": inputs["assessments"],
        "progress": inputs["progress"],
        "time_to_value": inputs["time_to_value"],
        "activation_status": inputs["activation_status"],
        "blockers": blockers,
    }


def get_recommendation_inputs(name, definition):

    inputs = get_scenario_inputs(
        name,
        definition,
    )

    return build_recommendation_inputs(
        inputs
    )


def get_recommendations(name, definition):

    return generate_activation_recommendations(
        **get_recommendation_inputs(
            name,
            definition,
        )
    )


def recommend_observations(
    definition,
    context,
    evidence,
):

    inputs = build_inputs(
        definition,
        context,
        evidence,
    )

    return generate_activation_recommendations(
        **build_recommendation_inputs(inputs)
    )


# --------------------------------------------------
# Original synthetic scenarios: 10 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,expected_count",
    [
        ("fully_activated", 1),
        ("partially_activated", 2),
        ("delayed_activation", 3),
        ("not_started", 3),
        ("missing_evidence", 3),
        ("unverified_evidence", 4),
        ("incorrect_customer", 4),
        ("future_dated_evidence", 4),
        ("conflicting_evidence", 1),
        ("optional_milestone_incomplete", 2),
    ],
)
def test_scenario_recommendation_counts(
    definition,
    scenario,
    expected_count,
):

    recommendations = get_recommendations(
        scenario,
        definition,
    )

    assert len(recommendations) == expected_count


# --------------------------------------------------
# Recommendation mapping and ownership: 6 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,blocker_id,title,owner",
    [
        (
            "partially_activated",
            "BLK-GAP-M002",
            "Investigate incomplete required milestone",
            "Customer Success Manager",
        ),
        (
            "missing_evidence",
            "BLK-EVIDENCE-M001",
            "Obtain eligible milestone evidence",
            "Product Analytics",
        ),
        (
            "conflicting_evidence",
            "BLK-CONFLICT-M002",
            "Reconcile conflicting product observations",
            "Product Analytics",
        ),
        (
            "incorrect_customer",
            "BLK-QUALITY-CUSTOMER_MISMATCH",
            "Validate customer-to-telemetry mapping",
            "Data Engineering",
        ),
        (
            "future_dated_evidence",
            "BLK-QUALITY-FUTURE_TIMESTAMP",
            "Investigate future-dated observations",
            "Data Engineering",
        ),
        (
            "unverified_evidence",
            "BLK-QUALITY-UNVERIFIED_EVIDENCE",
            "Establish product evidence verification",
            "Product Analytics",
        ),
    ],
)
def test_recommendation_mapping(
    definition,
    scenario,
    blocker_id,
    title,
    owner,
):

    recommendations = get_recommendations(
        scenario,
        definition,
    )

    recommendation = next(
        item
        for item in recommendations
        if blocker_id in item.related_blocker_ids
    )

    assert recommendation.title == title

    assert recommendation.suggested_owner == owner


# --------------------------------------------------
# Activated customer recommendations: 5 tests
# --------------------------------------------------

def test_activated_customer_follow_up(
    definition,
):

    recommendations = get_recommendations(
        "fully_activated",
        definition,
    )

    assert len(recommendations) == 1

    assert (
        recommendations[0].recommendation_id
        == "REC-ACTIVATED-001"
    )

    assert (
        recommendations[0].priority
        == RecommendationPriority.LOW
    )


def test_late_activation_review(definition):

    recommendations = recommend_observations(
        definition,
        create_context(days_since_start=30),
        create_analytics_evidence(),
    )

    assert len(recommendations) == 2

    historical = next(
        item
        for item in recommendations
        if item.recommendation_id
        == "REC-ACTIVATED-LATE-001"
    )

    assert (
        historical.priority
        == RecommendationPriority.MEDIUM
    )

    assert "historical delay" in historical.rationale


def test_optional_milestone_adoption_review(
    definition,
):

    recommendations = get_recommendations(
        "optional_milestone_incomplete",
        definition,
    )

    optional = next(
        item
        for item in recommendations
        if item.recommendation_id
        == "REC-OPTIONAL-M004"
    )

    assert optional.related_milestone_ids == ["M004"]

    assert optional.related_blocker_ids == []

    assert optional.priority == RecommendationPriority.LOW

    assert "not required for activation" in optional.rationale


def test_unknown_optional_milestone_preserves_uncertainty(
    definition,
):

    recommendations = recommend_observations(
        definition,
        create_context(),
        create_analytics_evidence()[:3],
    )

    optional = next(
        item
        for item in recommendations
        if item.recommendation_id
        == "REC-OPTIONAL-M004"
    )

    assert "unknown" in optional.rationale.lower()

    assert "does not establish" in optional.rationale


def test_incomplete_activation_has_no_activation_follow_up(
    definition,
):

    recommendations = get_recommendations(
        "partially_activated",
        definition,
    )

    assert not any(
        item.recommendation_id.startswith(
            "REC-ACTIVATED-"
        )
        for item in recommendations
    )


# --------------------------------------------------
# Evidence traceability: 4 tests
# --------------------------------------------------

def test_blocker_reference_integrity(definition):

    for name in generate_scenarios():

        inputs = get_recommendation_inputs(
            name,
            definition,
        )

        recommendations = (
            generate_activation_recommendations(
                **inputs
            )
        )

        valid_ids = {
            item.blocker_id
            for item in inputs["blockers"]
        }

        assert all(
            set(item.related_blocker_ids)
            <= valid_ids
            for item in recommendations
        )


def test_milestone_reference_integrity(definition):

    valid_ids = {
        item.milestone_id
        for item in definition.milestones
    }

    for name in generate_scenarios():

        recommendations = get_recommendations(
            name,
            definition,
        )

        assert all(
            set(item.related_milestone_ids)
            <= valid_ids
            for item in recommendations
        )


def test_conflicting_evidence_references_preserved(
    definition,
):

    recommendations = get_recommendations(
        "conflicting_evidence",
        definition,
    )

    assert len(recommendations) == 1

    recommendation = recommendations[0]

    assert recommendation.related_blocker_ids == [
        "BLK-CONFLICT-M002"
    ]

    assert recommendation.related_milestone_ids == [
        "M002"
    ]

    assert set(recommendation.evidence_ids) == {
        "E002",
        "E005",
    }


def test_activation_follow_up_evidence_preserved(
    definition,
):

    recommendations = get_recommendations(
        "fully_activated",
        definition,
    )

    assert set(
        recommendations[0].evidence_ids
    ) == {
        "E001",
        "E002",
        "E003",
    }


# --------------------------------------------------
# Priority assignment: 5 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "severity,expected_priority",
    [
        (
            BlockerSeverity.CRITICAL,
            RecommendationPriority.HIGH,
        ),
        (
            BlockerSeverity.HIGH,
            RecommendationPriority.HIGH,
        ),
        (
            BlockerSeverity.MEDIUM,
            RecommendationPriority.MEDIUM,
        ),
        (
            BlockerSeverity.LOW,
            RecommendationPriority.LOW,
        ),
        (
            BlockerSeverity.UNASSESSED,
            RecommendationPriority.MEDIUM,
        ),
    ],
)
def test_priority_mapping(
    severity,
    expected_priority,
):

    blocker = ActivationBlocker(
        blocker_id="BLK-TEST-001",
        category="reported_onboarding_issue",
        description="Synthetic finding for priority testing.",
        severity=severity,
        verified=False,
    )

    recommendation = create_blocker_recommendation(
        blocker,
        [],
    )

    assert recommendation.priority == expected_priority


# --------------------------------------------------
# Input consistency: 3 tests
# --------------------------------------------------

def test_inconsistent_status_rejected(definition):

    inputs = get_recommendation_inputs(
        "partially_activated",
        definition,
    )

    inputs["activation_status"] = (
        ActivationStatus.ACTIVATED
    )

    with pytest.raises(
        RecommendationEngineError,
        match="Activation status is inconsistent",
    ):

        generate_activation_recommendations(
            **inputs
        )


def test_duplicate_blocker_identifiers_rejected(
    definition,
):

    inputs = get_recommendation_inputs(
        "partially_activated",
        definition,
    )

    inputs["blockers"].append(
        inputs["blockers"][0].model_copy(
            deep=True
        )
    )

    with pytest.raises(
        RecommendationEngineError,
        match="Duplicate blocker identifiers",
    ):

        generate_activation_recommendations(
            **inputs
        )


def test_unknown_milestone_reference_rejected(
    definition,
):

    inputs = get_recommendation_inputs(
        "partially_activated",
        definition,
    )

    inputs["blockers"][0] = (
        inputs["blockers"][0].model_copy(
            update={
                "related_milestone_ids": ["M999"]
            }
        )
    )

    with pytest.raises(
        RecommendationEngineError,
        match="unknown milestones",
    ):

        generate_activation_recommendations(
            **inputs
        )


# --------------------------------------------------
# Governance and determinism: 7 tests
# --------------------------------------------------

def test_all_recommendations_require_human_review(
    definition,
):

    for name in generate_scenarios():

        recommendations = get_recommendations(
            name,
            definition,
        )

        assert all(
            item.requires_human_review is True
            for item in recommendations
        )


def test_no_external_action_authorized(definition):

    for name in generate_scenarios():

        recommendations = get_recommendations(
            name,
            definition,
        )

        assert all(
            item.action_authorized is False
            for item in recommendations
        )


def test_all_recommendations_deterministic_source(
    definition,
):

    for name in generate_scenarios():

        recommendations = get_recommendations(
            name,
            definition,
        )

        assert all(
            item.source == "deterministic"
            for item in recommendations
        )


def test_reported_issues_preserve_uncertainty(
    definition,
):

    context = create_context()

    context.known_blockers = [
        "Implementation owner not identified."
    ]

    context.known_dependencies = [
        "Salesforce integration requested."
    ]

    recommendations = recommend_observations(
        definition,
        context,
        create_analytics_evidence(),
    )

    assert len(recommendations) == 3

    reported = [
        item
        for item in recommendations
        if "verification and investigation"
        in item.rationale
    ]

    assert len(reported) == 2


def test_unknown_category_safe_fallback():

    blocker = ActivationBlocker(
        blocker_id="BLK-UNKNOWN-001",
        category="unrecognised_category",
        description="Unclassified synthetic finding.",
        verified=False,
    )

    recommendation = create_blocker_recommendation(
        blocker,
        [],
    )

    assert (
        recommendation.title
        == "Review reported activation finding"
    )

    assert recommendation.requires_human_review is True

    assert recommendation.action_authorized is False


def test_unique_identifiers_and_priority_order(
    definition,
):

    for name in generate_scenarios():

        recommendations = get_recommendations(
            name,
            definition,
        )

        ids = [
            item.recommendation_id
            for item in recommendations
        ]

        assert len(ids) == len(set(ids))

        ordering = [
            (
                PRIORITY_ORDER[item.priority],
                item.recommendation_id,
            )
            for item in recommendations
        ]

        assert ordering == sorted(ordering)


def test_recommendations_repeatable_and_read_only(
    definition,
):

    inputs = get_recommendation_inputs(
        "incorrect_customer",
        definition,
    )

    blockers_before = [
        item.model_dump()
        for item in inputs["blockers"]
    ]

    assessments_before = [
        item.model_dump()
        for item in inputs["assessments"]
    ]

    first = generate_activation_recommendations(
        **inputs
    )

    second = generate_activation_recommendations(
        **inputs
    )

    assert [
        item.model_dump()
        for item in first
    ] == [
        item.model_dump()
        for item in second
    ]

    assert [
        item.model_dump()
        for item in inputs["blockers"]
    ] == blockers_before

    assert [
        item.model_dump()
        for item in inputs["assessments"]
    ] == assessments_before
