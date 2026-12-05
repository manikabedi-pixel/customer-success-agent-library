"""
Application-level AI validation tests.

Agent #5 - Customer Activation Agent V0.1.0

All advisory responses are synthetic.
No external API calls are performed.
"""

from copy import deepcopy
from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
    AIAnalysisStatus,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.prompts import (
    build_advisory_context,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)

from agents.customer_activation.ai_validation import (
    AIValidationError,
    MAX_TEXT_CHARACTERS,
    MAX_OUTPUT_CHARACTERS,
    prepare_grounded_advisory_context,
    get_allowed_references,
    validate_ai_analysis,
    validate_advisor_result,
)

from tests.customer_activation.test_prompts import (
    get_prompt_inputs,
)

from tests.customer_activation.test_blocker_detector import (
    get_scenario_inputs,
)

from tests.customer_activation.test_ai_activation_advisor import (
    valid_response,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def definition():

    return load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/analytics_activation_v1.json"
    )


def build_grounded_context(
    definition,
    scenario="delayed_activation",
):

    inputs = get_scenario_inputs(
        scenario,
        definition,
    )

    original = build_advisory_context(
        **get_prompt_inputs(
            definition,
            scenario=scenario,
        )
    )

    grounded = prepare_grounded_advisory_context(
        original,
        inputs["evidence_validation"],
    )

    return original, grounded


@pytest.fixture
def grounded_context(definition):

    _, grounded = build_grounded_context(
        definition
    )

    return grounded


@pytest.fixture
def response():

    payload = valid_response()

    payload["insights"][0].update({
        "evidence_ids": ["E002"],
        "source_references": [
            "synthetic_activation_context"
        ],
    })

    payload["recommendations"][0].update({
        "related_milestone_ids": ["M002"],
        "related_blocker_ids": ["BLK-GAP-M002"],
        "evidence_ids": ["E002"],
    })

    return payload


def validate_payload(payload, context):

    analysis = AIActivationAnalysis.model_validate(
        payload
    )

    return validate_ai_analysis(
        analysis,
        context,
    )


def assert_rejected(result, expected_code):

    assert result.valid is False

    assert result.analysis is None

    assert expected_code in {
        issue.code
        for issue in result.issues
    }


# --------------------------------------------------
# Evidence grounding: 10 tests
# --------------------------------------------------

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
def test_grounding_across_scenarios(
    definition,
    scenario,
    expected_count,
):

    _, grounded = build_grounded_context(
        definition,
        scenario,
    )

    references = get_allowed_references(
        grounded
    )

    assert len(
        references["evidence_ids"]
    ) == expected_count

    for collection in (
        "milestone_assessments",
        "blockers",
        "deterministic_recommendations",
    ):

        for item in grounded[collection]:

            assert set(
                item["evidence_ids"]
            ) <= references["evidence_ids"]


# --------------------------------------------------
# Grounding integrity: 5 tests
# --------------------------------------------------

def test_original_context_not_modified(
    definition,
):

    inputs = get_scenario_inputs(
        "conflicting_evidence",
        definition,
    )

    original = build_advisory_context(
        **get_prompt_inputs(
            definition,
            scenario="conflicting_evidence",
        )
    )

    snapshot = deepcopy(original)

    grounded = prepare_grounded_advisory_context(
        original,
        inputs["evidence_validation"],
    )

    assert original == snapshot

    assert grounded is not original

    assert "evidence_grounding" not in original


def test_deterministic_findings_preserved(
    definition,
):

    original, grounded = build_grounded_context(
        definition
    )

    for key in (
        "activation_status",
        "status_rationale",
        "activation_progress",
        "time_to_value",
        "activation_definition",
        "governance",
    ):

        assert grounded[key] == original[key]


def test_conflicting_identifiers_excluded(
    definition,
):

    _, grounded = build_grounded_context(
        definition,
        "conflicting_evidence",
    )

    references = get_allowed_references(
        grounded
    )

    assert "E002" not in references["evidence_ids"]

    assert "E005" not in references["evidence_ids"]

    assert (
        "BLK-CONFLICT-M002"
        in references["blocker_ids"]
    )


def test_missing_reference_catalogue_rejected(
    definition,
):

    inputs = get_scenario_inputs(
        "fully_activated",
        definition,
    )

    with pytest.raises(
        AIValidationError,
        match="Reference catalogue",
    ):

        prepare_grounded_advisory_context(
            {},
            inputs["evidence_validation"],
        )


def test_missing_grounding_policy_rejected(
    grounded_context,
):

    del grounded_context["evidence_grounding"]

    with pytest.raises(
        AIValidationError,
        match="Grounded evidence policy",
    ):

        get_allowed_references(
            grounded_context
        )


# --------------------------------------------------
# Reference validation: 7 tests
# --------------------------------------------------

def test_valid_grounded_analysis(
    response,
    grounded_context,
):

    result = validate_payload(
        response,
        grounded_context,
    )

    assert result.valid is True

    assert result.analysis is not None

    assert result.issue_count == 0


@pytest.mark.parametrize(
    "collection,field,value",
    [
        (
            "insights",
            "evidence_ids",
            ["E999"],
        ),
        (
            "insights",
            "source_references",
            ["synthetic://unknown-source"],
        ),
        (
            "recommendations",
            "related_milestone_ids",
            ["M999"],
        ),
        (
            "recommendations",
            "related_blocker_ids",
            ["BLK-UNKNOWN"],
        ),
    ],
)
def test_fabricated_reference_rejected(
    response,
    grounded_context,
    collection,
    field,
    value,
):

    response[collection][0][field] = value

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "unknown_reference",
    )


def test_duplicate_evidence_reference_rejected(
    response,
    grounded_context,
):

    response["recommendations"][0][
        "evidence_ids"
    ] = ["E002", "E002"]

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "duplicate_reference",
    )


def test_rejected_customer_evidence_not_citable(
    definition,
):

    _, grounded = build_grounded_context(
        definition,
        "incorrect_customer",
    )

    payload = valid_response()

    payload["insights"][0]["evidence_ids"] = [
        "E002"
    ]

    result = validate_payload(
        payload,
        grounded,
    )

    assert_rejected(
        result,
        "unknown_reference",
    )


# --------------------------------------------------
# Identifier validation: 5 tests
# --------------------------------------------------

def test_duplicate_insight_identifier(
    response,
    grounded_context,
):

    response["insights"].append(
        deepcopy(response["insights"][0])
    )

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "duplicate_identifier",
    )


def test_duplicate_recommendation_identifier(
    response,
    grounded_context,
):

    response["recommendations"].append(
        deepcopy(response["recommendations"][0])
    )

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "duplicate_identifier",
    )


@pytest.mark.parametrize(
    "collection,field,value",
    [
        (
            "insights",
            "insight_id",
            "INS-001",
        ),
        (
            "recommendations",
            "recommendation_id",
            "REC-001",
        ),
        (
            "insights",
            "insight_id",
            "AI-INS-invalid identifier",
        ),
    ],
)
def test_invalid_identifier_namespace(
    response,
    grounded_context,
    collection,
    field,
    value,
):

    response[collection][0][field] = value

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "invalid_identifier",
    )


# --------------------------------------------------
# Uncertainty and output restrictions: 6 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "uncertainty",
    [
        None,
        "",
        "   ",
    ],
)
def test_missing_uncertainty_rejected(
    response,
    grounded_context,
    uncertainty,
):

    response["insights"][0][
        "uncertainty"
    ] = uncertainty

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "missing_uncertainty",
    )


def test_excessive_collection_size(
    response,
    grounded_context,
):

    response["clarification_questions"] = [
        f"Question {index}?"
        for index in range(11)
    ]

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "collection_limit_exceeded",
    )


def test_excessive_text_length(
    response,
    grounded_context,
):

    response["insights"][0]["description"] = (
        "x" * (MAX_TEXT_CHARACTERS + 1)
    )

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "text_limit_exceeded",
    )


def test_excessive_total_output_size(
    response,
    grounded_context,
):

    response["summary"] = (
        "x" * (MAX_OUTPUT_CHARACTERS + 1)
    )

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "output_limit_exceeded",
    )


# --------------------------------------------------
# Governance validation: 3 tests
# --------------------------------------------------

def test_incorrect_recommendation_source(
    response,
    grounded_context,
):

    response["recommendations"][0][
        "source"
    ] = "deterministic"

    result = validate_payload(
        response,
        grounded_context,
    )

    assert_rejected(
        result,
        "governance_violation",
    )


def test_verified_ai_insight_rejected(
    response,
    grounded_context,
):

    analysis = AIActivationAnalysis.model_validate(
        response
    )

    # Simulate an invalid object created through
    # a model_copy update that bypasses validation.

    analysis.insights[0] = (
        analysis.insights[0].model_copy(
            update={"verified": True}
        )
    )

    result = validate_ai_analysis(
        analysis,
        grounded_context,
    )

    assert_rejected(
        result,
        "invalid_schema",
    )


def test_action_authorisation_rejected(
    response,
    grounded_context,
):

    analysis = AIActivationAnalysis.model_validate(
        response
    )

    analysis.recommendations[0] = (
        analysis.recommendations[0].model_copy(
            update={"action_authorized": True}
        )
    )

    result = validate_ai_analysis(
        analysis,
        grounded_context,
    )

    assert_rejected(
        result,
        "invalid_schema",
    )


# --------------------------------------------------
# Advisory result handling: 4 tests
# --------------------------------------------------

def test_valid_advisor_result_retained(
    response,
    grounded_context,
):

    candidate = AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=AIActivationAnalysis.model_validate(
            response
        ),
        model_provider="openai",
        model_name="synthetic-test-model",
    )

    result = validate_advisor_result(
        candidate,
        grounded_context,
    )

    assert result.status == AIAnalysisStatus.COMPLETED

    assert result.successful

    assert result.analysis == candidate.analysis

    assert result.model_provider == "openai"

    assert result.model_name == "synthetic-test-model"


def test_invalid_advisor_result_discarded(
    response,
    grounded_context,
):

    response["insights"][0]["evidence_ids"] = [
        "E999"
    ]

    candidate = AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=AIActivationAnalysis.model_validate(
            response
        ),
        model_provider="openai",
        model_name="synthetic-test-model",
    )

    original = deepcopy(grounded_context)

    result = validate_advisor_result(
        candidate,
        grounded_context,
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None

    assert result.successful is False

    assert result.model_name == "synthetic-test-model"

    assert any(
        "unknown_reference" in warning
        for warning in result.warnings
    )

    assert grounded_context == original

    assert candidate.analysis is not None


def test_completed_result_without_analysis(
    grounded_context,
):

    candidate = AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=None,
    )

    result = validate_advisor_result(
        candidate,
        grounded_context,
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None


def test_unavailable_advisor_result_preserved(
    grounded_context,
):

    candidate = AIAdvisorResult(
        status=AIAnalysisStatus.UNAVAILABLE,
        warnings=[
            "Synthetic provider unavailable."
        ],
    )

    result = validate_advisor_result(
        candidate,
        grounded_context,
    )

    assert result.status == AIAnalysisStatus.UNAVAILABLE

    assert result.analysis is None

    assert result.warnings == candidate.warnings
