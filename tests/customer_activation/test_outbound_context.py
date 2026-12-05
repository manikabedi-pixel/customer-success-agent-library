"""
Privacy regression tests for outbound AI context.

Agent #5 - Customer Activation Agent V0.1.0
"""

from copy import deepcopy

import pytest

from pydantic import ValidationError

from agents.customer_activation.workflow_inputs import (
    load_synthetic_workflow_inputs,
)

from agents.customer_activation.workflow import (
    run_deterministic_assessment,
    prepare_workflow_advisory_context,
)

from agents.customer_activation.outbound_context import (
    OutboundAdvisoryContext,
    OutboundContextError,
    project_outbound_context,
)

from agents.customer_activation.prompts import (
    serialize_advisory_context,
)

from agents.customer_activation.reference_mapping import (
    ReferenceMappingError,
)


@pytest.fixture
def grounded():

    inputs = load_synthetic_workflow_inputs(
        "tests/customer_activation/fixtures/crm/crm_delayed_activation.json",
        "configs/customer_activation/crm_activation_v1.json",
    )

    result = run_deterministic_assessment(inputs)

    return prepare_workflow_advisory_context(
        inputs,
        result,
    )


def test_business_metrics_preserved(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    assert outbound["activation_status"] == "at_risk"

    assert outbound["activation_progress"][
        "completion_percentage"
    ] == 33.33

    assert outbound["activation_progress"][
        "evidence_coverage_percentage"
    ] == 100.0

    assert outbound["time_to_value"][
        "elapsed_days"
    ] == 30.0

    assert outbound["time_to_value"][
        "target_days_to_activation"
    ] == 21


def test_projection_does_not_modify_local_context(
    grounded,
):

    snapshot = deepcopy(grounded)

    project_outbound_context(grounded)

    assert grounded == snapshot


@pytest.mark.parametrize(
    "field",
    [
        "customer_context",
        "activation_definition",
        "status_rationale",
        "assessment_limitations",
    ],
)
def test_unrestricted_top_level_fields_excluded(
    grounded,
    field,
):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    assert field not in outbound


def test_original_identifiers_excluded(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    serialized = serialize_advisory_context(
        outbound
    )

    assert "CRM-E001" not in serialized

    assert "CRM-E003" not in serialized

    assert "synthetic_crm_context" not in serialized

    assert "BLK-GAP-M003" not in serialized


def test_sensitive_text_exclusion(grounded):

    modified = deepcopy(grounded)

    sentinel = "PRIVATE_SENTINEL_987654"

    modified["customer_context"][
        "customer_goals"
    ].append(sentinel)

    modified["customer_context"][
        "onboarding_summary"
    ] = sentinel

    modified["customer_context"][
        "reported_dependencies"
    ].append(sentinel)

    modified["customer_context"][
        "reported_onboarding_issues"
    ].append(sentinel)

    modified["activation_definition"][
        "product_name"
    ] = sentinel

    modified["activation_definition"][
        "milestones"
    ][0]["description"] = sentinel

    modified["milestone_assessments"][0][
        "rationale"
    ] = sentinel

    modified["blockers"][0][
        "description"
    ] = sentinel

    modified["deterministic_recommendations"][0][
        "description"
    ] = sentinel

    modified["reference_catalogue"][
        "source_references"
    ].append(sentinel)

    modified["unexpected_private_field"] = sentinel

    baseline = project_outbound_context(
        grounded
    ).model_facing_context()

    outbound = project_outbound_context(
        modified
    ).model_facing_context()

    assert sentinel not in serialize_advisory_context(
        outbound
    )

    assert outbound == baseline


def test_source_paths_excluded(grounded):

    modified = deepcopy(grounded)

    path = "/private/fictional-deal-123/report.json"

    modified["reference_catalogue"][
        "source_references"
    ].append(path)

    modified["blockers"][0][
        "source_references"
    ].append(path)

    outbound = project_outbound_context(
        modified
    ).model_facing_context()

    assert path not in serialize_advisory_context(
        outbound
    )

    assert outbound["reference_catalogue"][
        "source_references"
    ] == []


def test_absolute_timestamps_excluded(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    time_to_value = outbound["time_to_value"]

    for field in (
        "activation_started_at",
        "activated_at",
        "assessed_at",
        "rationale",
    ):

        assert field not in time_to_value


def test_unknown_outbound_field_rejected(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    outbound["private_field"] = "PRIVATE"

    with pytest.raises(ValidationError):

        OutboundAdvisoryContext.model_validate(
            outbound
        )


def test_unknown_nested_field_rejected(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    outbound["milestone_assessments"][0][
        "private_field"
    ] = "PRIVATE"

    with pytest.raises(ValidationError):

        OutboundAdvisoryContext.model_validate(
            outbound
        )


def test_unknown_blocker_category_rejected(grounded):

    modified = deepcopy(grounded)

    modified["blockers"][0][
        "category"
    ] = "PRIVATE_UNRECOGNISED_CATEGORY"

    with pytest.raises(OutboundContextError):

        project_outbound_context(modified)


def test_invalid_percentage_rejected(grounded):

    modified = deepcopy(grounded)

    modified["activation_progress"][
        "completion_percentage"
    ] = 101.0

    with pytest.raises(OutboundContextError):

        project_outbound_context(modified)


def test_nonfinite_threshold_rejected(grounded):

    modified = deepcopy(grounded)

    modified["activation_definition"][
        "milestones"
    ][0]["threshold"] = float("nan")

    with pytest.raises(OutboundContextError):

        project_outbound_context(modified)


def test_missing_reference_catalogue_rejected(
    grounded,
):

    modified = deepcopy(grounded)

    del modified["reference_catalogue"]

    with pytest.raises(OutboundContextError):

        project_outbound_context(modified)


def test_governance_preserved(grounded):

    outbound = project_outbound_context(
        grounded
    ).model_facing_context()

    governance = outbound["governance"]

    assert governance[
        "deterministic_assessment_authoritative"
    ] is True

    assert governance[
        "ai_insights_verified"
    ] is False

    assert governance[
        "requires_human_review"
    ] is True

    assert governance[
        "action_authorized"
    ] is False


@pytest.mark.parametrize(
    "scenario,expected_count",
    [
        ("fully_activated", 4),
        ("partially_activated", 4),
        ("delayed_activation", 4),
        ("not_started", 4),
        ("missing_evidence", 0),
        ("unverified_evidence", 0),
        ("incorrect_customer", 0),
        ("future_dated_evidence", 0),
        ("conflicting_evidence", 3),
        ("optional_milestone_incomplete", 4),
    ],
)
def test_evidence_eligibility_preserved(
    scenario,
    expected_count,
):

    inputs = load_synthetic_workflow_inputs(
        f"tests/customer_activation/fixtures/{scenario}.json",
        "configs/customer_activation/analytics_activation_v1.json",
    )

    result = run_deterministic_assessment(inputs)

    grounded = prepare_workflow_advisory_context(
        inputs,
        result,
    )

    projection = project_outbound_context(
        grounded
    )

    outbound = projection.model_facing_context()

    aliases = set(
        outbound["reference_catalogue"][
            "evidence_ids"
        ]
    )

    assert len(aliases) == expected_count

    for collection in (
        "milestone_assessments",
        "blockers",
        "deterministic_recommendations",
    ):

        for item in outbound[collection]:

            assert set(
                item["evidence_ids"]
            ).issubset(aliases)

    if scenario == "conflicting_evidence":

        for excluded in ("E002", "E005"):

            with pytest.raises(ReferenceMappingError):

                projection.reference_mapping.encode(
                    "evidence_ids",
                    excluded,
                )
