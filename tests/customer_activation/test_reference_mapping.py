"""
Regression tests for controlled reference mapping.

Agent #5 - Customer Activation Agent V0.1.0
"""

from copy import deepcopy

import pytest

from agents.customer_activation.workflow_inputs import (
    load_synthetic_workflow_inputs,
)

from agents.customer_activation.workflow import (
    run_deterministic_assessment,
    prepare_workflow_advisory_context,
)

from agents.customer_activation.reference_mapping import (
    build_reference_mapping,
    ReferenceMappingError,
    resolve_analysis_references,
)

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
)

from tests.customer_activation.test_ai_activation_advisor import (
    valid_response,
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


@pytest.fixture
def mapping(grounded):

    return build_reference_mapping(grounded)


def test_reference_roundtrip(mapping):

    for category, references in (
        mapping.original_to_alias.items()
    ):

        for original, alias in references.items():

            assert mapping.encode(
                category,
                original,
            ) == alias

            assert mapping.decode(
                category,
                alias,
            ) == original


def test_mapping_is_deterministic(grounded):

    first = build_reference_mapping(grounded)

    second = build_reference_mapping(
        deepcopy(grounded)
    )

    assert first.original_to_alias == (
        second.original_to_alias
    )


def test_mapping_does_not_modify_context(grounded):

    snapshot = deepcopy(grounded)

    build_reference_mapping(grounded)

    assert grounded == snapshot


def test_source_references_excluded(mapping):

    assert mapping.outbound_catalogue()[
        "source_references"
    ] == []

    assert "source_references" not in (
        mapping.original_to_alias
    )


@pytest.mark.parametrize(
    "category,prefix",
    [
        ("milestone_ids", "MIL-"),
        ("evidence_ids", "EVD-"),
        ("blocker_ids", "BLK-"),
        (
            "deterministic_recommendation_ids",
            "REC-",
        ),
    ],
)
def test_alias_namespaces(
    mapping,
    category,
    prefix,
):

    for alias in mapping.outbound_catalogue()[
        category
    ]:

        assert alias.startswith(prefix)


def test_unknown_original_rejected(mapping):

    with pytest.raises(ReferenceMappingError):

        mapping.encode(
            "evidence_ids",
            "UNKNOWN-ORIGINAL",
        )


def test_unknown_alias_rejected(mapping):

    with pytest.raises(ReferenceMappingError):

        mapping.decode(
            "evidence_ids",
            "EVD-999999",
        )


def test_cross_category_alias_rejected(mapping):

    with pytest.raises(ReferenceMappingError):

        mapping.decode(
            "evidence_ids",
            "MIL-001",
        )


def test_original_identifier_not_valid_alias(mapping):

    with pytest.raises(ReferenceMappingError):

        mapping.decode(
            "evidence_ids",
            "CRM-E003",
        )


def test_aliases_resolved_without_mutating_analysis(
    mapping,
):

    response = valid_response()

    alias = mapping.encode(
        "evidence_ids",
        "CRM-E003",
    )

    response["insights"][0]["evidence_ids"] = [
        alias
    ]

    response["insights"][0]["source_references"] = []

    analysis = AIActivationAnalysis.model_validate(
        response
    )

    snapshot = analysis.model_dump()

    resolved = resolve_analysis_references(
        analysis,
        mapping,
    )

    assert resolved.insights[0].evidence_ids == [
        "CRM-E003"
    ]

    assert analysis.model_dump() == snapshot


def test_source_reference_resolution_rejected(
    mapping,
):

    response = valid_response()

    response["insights"][0]["source_references"] = [
        "private-source-reference"
    ]

    analysis = AIActivationAnalysis.model_validate(
        response
    )

    with pytest.raises(ReferenceMappingError):

        resolve_analysis_references(
            analysis,
            mapping,
        )
