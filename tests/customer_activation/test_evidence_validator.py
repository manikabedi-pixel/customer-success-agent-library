
"""
Tests for deterministic product usage evidence validation.
"""

from datetime import timedelta

import pytest

from agents.customer_activation.schemas import (
    ActivationContext,
    EvidenceType,
    ProductUsageEvidence,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.evidence_validator import (
    EvidenceValidationError,
    validate_evidence,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    ASSESSMENT_DATE,
    create_context,
    create_analytics_evidence,
    generate_scenarios,
)


@pytest.fixture
def definition():

    return load_activation_definition(
        "configs/customer_activation/analytics_activation_v1.json"
    )


def assess_scenario(name, definition):

    scenario = generate_scenarios()[name]

    context = ActivationContext.model_validate(
        scenario["context"]
    )

    evidence = [
        ProductUsageEvidence.model_validate(item)
        for item in scenario["evidence"]
    ]

    return validate_evidence(
        evidence,
        context,
        definition,
        ASSESSMENT_DATE,
    )


def test_valid_evidence(definition):

    result = assess_scenario(
        "fully_activated", definition
    )

    assert result.total_received == 4
    assert result.accepted_count == 4
    assert result.rejected_count == 0


def test_partial_activation_evidence(definition):

    result = assess_scenario(
        "partially_activated", definition
    )

    assert result.accepted_count == 4


def test_zero_value_is_valid_evidence(definition):

    result = assess_scenario(
        "not_started", definition
    )

    assert result.accepted_count == 4

    assert all(
        item.value == 0
        for item in result.accepted_evidence
    )


def test_missing_evidence(definition):

    result = assess_scenario(
        "missing_evidence", definition
    )

    assert result.total_received == 0
    assert result.accepted_count == 0

    assert result.warnings


def test_unverified_evidence(definition):

    result = assess_scenario(
        "unverified_evidence", definition
    )

    assert result.accepted_count == 0
    assert result.rejected_count == 4

    assert all(
        item.reason_code == "unverified_evidence"
        for item in result.rejected_evidence
    )


def test_wrong_customer(definition):

    result = assess_scenario(
        "incorrect_customer", definition
    )

    assert result.accepted_count == 0
    assert result.rejected_count == 4

    assert all(
        item.reason_code == "customer_mismatch"
        for item in result.rejected_evidence
    )


def test_future_timestamp(definition):

    result = assess_scenario(
        "future_dated_evidence", definition
    )

    assert result.accepted_count == 0
    assert result.rejected_count == 4

    assert all(
        item.reason_code == "future_timestamp"
        for item in result.rejected_evidence
    )


def test_conflicting_observations(definition):

    result = assess_scenario(
        "conflicting_evidence", definition
    )

    assert result.total_received == 5
    assert result.accepted_count == 3
    assert result.conflict_count == 1

    assert result.ambiguous_milestone_ids == [
        "M002"
    ]

    assert result.conflicts[0].observed_values == [
        0, 1
    ]


def test_optional_milestone_evidence(definition):

    result = assess_scenario(
        "optional_milestone_incomplete",
        definition,
    )

    assert result.accepted_count == 4


def test_evidence_before_activation(definition):

    context = create_context()

    evidence = create_analytics_evidence()

    evidence[0].observed_at = (
        context.activation_started_at
        - timedelta(days=1)
    )

    result = validate_evidence(
        evidence,
        context,
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "before_activation_start"
    )


def test_unknown_evidence_key(definition):

    evidence = create_analytics_evidence()

    evidence[0].evidence_key = "unknown_event"

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "unknown_evidence_key"
    )


def test_evidence_type_mismatch(definition):

    evidence = create_analytics_evidence()

    evidence[0].evidence_type = (
        EvidenceType.PRODUCT_METRIC
    )

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "evidence_type_mismatch"
    )


def test_identical_duplicate_record(definition):

    evidence = create_analytics_evidence()

    evidence.append(
        evidence[0].model_copy(deep=True)
    )

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.total_received == 5
    assert result.accepted_count == 4
    assert result.rejected_count == 1

    assert result.duplicate_evidence_ids == [
        "E001"
    ]

    assert (
        result.rejected_evidence[0].reason_code
        == "duplicate_record"
    )


def test_conflicting_duplicate_identifier(definition):

    evidence = create_analytics_evidence()

    duplicate = evidence[0].model_copy(deep=True)

    duplicate.value = 0

    evidence.append(duplicate)

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3
    assert result.rejected_count == 2

    assert all(
        item.reason_code == "conflicting_identifier"
        for item in result.rejected_evidence
    )


def test_invalid_manual_confirmation(definition):

    evidence = create_analytics_evidence()

    evidence[2].value = 2

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "invalid_confirmation_value"
    )


def test_negative_event_count(definition):

    evidence = create_analytics_evidence()

    evidence[0].value = -1

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "invalid_event_count"
    )


def test_fractional_event_count(definition):

    evidence = create_analytics_evidence()

    evidence[0].value = 1.5

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 3

    assert (
        result.rejected_evidence[0].reason_code
        == "invalid_event_count"
    )


def test_unknown_activation_start(definition):

    context = create_context()

    context.activation_started_at = None

    result = validate_evidence(
        create_analytics_evidence(),
        context,
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 4

    assert any(
        "Activation start is unknown" in warning
        for warning in result.warnings
    )


def test_naive_assessment_timestamp(definition):

    with pytest.raises(EvidenceValidationError):

        validate_evidence(
            create_analytics_evidence(),
            create_context(),
            definition,
            ASSESSMENT_DATE.replace(tzinfo=None),
        )


def test_activation_start_after_assessment(definition):

    context = create_context()

    context.activation_started_at = (
        ASSESSMENT_DATE + timedelta(days=1)
    )

    with pytest.raises(EvidenceValidationError):

        validate_evidence(
            create_analytics_evidence(),
            context,
            definition,
            ASSESSMENT_DATE,
        )


def test_different_timestamps_not_conflicting(definition):

    evidence = create_analytics_evidence()

    additional = evidence[0].model_copy(deep=True)

    additional.evidence_id = "E005"

    additional.value = 0

    additional.observed_at -= timedelta(days=1)

    evidence.append(additional)

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 5
    assert result.conflict_count == 0


def test_validation_does_not_modify_input(definition):

    evidence = create_analytics_evidence()

    before = [
        item.model_dump()
        for item in evidence
    ]

    validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    after = [
        item.model_dump()
        for item in evidence
    ]

    assert before == after


def test_mixed_valid_and_invalid_evidence(definition):

    evidence = create_analytics_evidence()

    evidence[0].verified = False

    evidence[1].deal_id = "another_customer"

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.total_received == 4
    assert result.accepted_count == 2
    assert result.rejected_count == 2


def test_assessment_timestamp_boundary(definition):

    evidence = create_analytics_evidence()

    evidence[0].observed_at = ASSESSMENT_DATE

    result = validate_evidence(
        evidence,
        create_context(),
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 4


def test_activation_start_boundary(definition):

    context = create_context()

    evidence = create_analytics_evidence()

    evidence[0].observed_at = (
        context.activation_started_at
    )

    result = validate_evidence(
        evidence,
        context,
        definition,
        ASSESSMENT_DATE,
    )

    assert result.accepted_count == 4
