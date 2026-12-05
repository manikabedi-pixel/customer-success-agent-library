"""
End-to-end mocked integration tests.

Agent #5 - Customer Activation Agent V0.1.0

The complete synthetic validation execution path
is exercised using simulated model responses.

No real provider is instantiated.
No external API requests are permitted.
"""

from copy import deepcopy
from unittest.mock import MagicMock

import pytest

from langchain_core.runnables import RunnableLambda

from agents.customer_activation.provider_output_schema import (
    ProviderActivationAnalysis,
)

from agents.customer_activation import (
    synthetic_live_validation as harness,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
)


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):

    restricted_variables = (
        "OPENAI_BASE_URL",
        "OPENAI_API_BASE",
        "OPENAI_PROXY",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    )

    for name in restricted_variables:

        monkeypatch.delenv(
            name,
            raising=False,
        )

    monkeypatch.setenv(
        "ACTIVATION_AI_ENABLED",
        "false",
    )

    monkeypatch.setenv(
        "ACTIVATION_LLM_PROVIDER",
        "openai",
    )

    monkeypatch.setenv(
        "ACTIVATION_LLM_MODEL",
        "gpt-4.1-mini",
    )

    monkeypatch.setenv(
        "ACTIVATION_LLM_TIMEOUT_SECONDS",
        "30",
    )

    monkeypatch.setenv(
        "ACTIVATION_LLM_MAX_RETRIES",
        "0",
    )

    monkeypatch.setenv(
        "ACTIVATION_LLM_MAX_TOKENS",
        "2000",
    )

    monkeypatch.setenv(
        "OPENAI_API_KEY",
        "synthetic-test-key-not-real",
    )

    monkeypatch.setenv(
        "LANGSMITH_TRACING",
        "false",
    )

    monkeypatch.setenv(
        "LANGCHAIN_TRACING_V2",
        "false",
    )


@pytest.fixture(autouse=True)
def provider_factory(monkeypatch):

    factory = MagicMock(
        side_effect=AssertionError(
            "Real provider creation is prohibited."
        )
    )

    monkeypatch.setattr(
        harness,
        "create_chat_model",
        factory,
    )

    return factory


@pytest.fixture
def reviewed_request():

    inputs = harness.build_reviewed_inputs()

    payload = harness.build_reviewed_payload(
        inputs
    )

    preview = harness.build_request_preview(
        payload
    )

    fingerprint = harness.fingerprint_document(
        preview
    )

    return inputs, preview, fingerprint


@pytest.fixture
def valid_analysis():

    return {
        "summary": (
            "The fictional activation assessment is "
            "overdue and one required milestone "
            "remains incomplete."
        ),
        "insights": [
            {
                "insight_id": "AI-INS-001",
                "category": "activation_risk",
                "description": (
                    "A required milestone remains "
                    "incomplete beyond the target."
                ),
                "rationale": (
                    "The deterministic assessment "
                    "identifies an overdue milestone."
                ),
                "evidence_ids": [
                    "EVD-003"
                ],
                "source_references": [],
                "uncertainty": (
                    "The underlying cause is unknown."
                ),
                "verified": False,
                "requires_human_review": True,
            }
        ],
        "recommendations": [
            {
                "recommendation_id": "AI-REC-001",
                "title": (
                    "Investigate incomplete milestone"
                ),
                "description": (
                    "Ask the responsible team to "
                    "review the outstanding milestone."
                ),
                "rationale": (
                    "Completion is required for "
                    "customer activation."
                ),
                "priority": "high",
                "related_blocker_ids": [
                    "BLK-002"
                ],
                "related_milestone_ids": [
                    "MIL-003"
                ],
                "evidence_ids": [
                    "EVD-003"
                ],
                "suggested_owner": (
                    "Customer Success Manager"
                ),
                "source": "llm",
                "requires_human_review": True,
                "action_authorized": False,
            }
        ],
        "clarification_questions": [
            "What is preventing completion "
            "of the required milestone?"
        ],
        "limitations": [
            "The underlying cause cannot be "
            "established from the restricted evidence."
        ],
    }


def configure_mock_provider(
    provider_factory,
    response=None,
    failure=None,
):

    model = MagicMock()

    invocation = MagicMock()

    def simulate_response(prompt):

        invocation(prompt)

        if failure is not None:

            raise failure

        return {
            "raw": None,
            "parsed": response,
            "parsing_error": None,
        }

    model.with_structured_output.return_value = (
        RunnableLambda(
            simulate_response
        )
    )

    provider_factory.side_effect = None

    provider_factory.return_value = model

    return model, invocation


def execute_reviewed_request(
    reviewed_request,
):

    inputs, preview, fingerprint = (
        reviewed_request
    )

    return harness.execute_validation(
        inputs=inputs,
        request_preview=preview,
        approved_fingerprint=fingerprint,
    )


def test_successful_hybrid_execution(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    parsed = AIActivationAnalysis.model_validate(
        valid_analysis
    )

    model, invocation = configure_mock_provider(
        provider_factory,
        response=parsed,
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert (
        result["validation_status"]
        == "completed"
    )

    assert (
        result["model_invocation_attempts"]
        == 1
    )

    assert (
        result["deterministic_assessment_unchanged"]
        is True
    )

    assessment = result["assessment"]

    assert (
        assessment["activation_status"]
        == "at_risk"
    )

    assert (
        assessment["metadata"]["execution_mode"]
        == "hybrid"
    )

    assert (
        assessment["metadata"]["ai_analysis_status"]
        == "completed"
    )

    assert assessment["ai_analysis"] is not None

    provider_factory.assert_called_once()

    invocation.assert_called_once()

    model.with_structured_output.assert_called_once_with(
        ProviderActivationAnalysis,
        method="function_calling",
        strict=False,
        include_raw=True,
    )


def test_reference_aliases_are_resolved_locally(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            valid_analysis
        ),
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    analysis = result["assessment"]["ai_analysis"]

    assert analysis is not None

    insight = analysis["insights"][0]

    recommendation = analysis[
        "recommendations"
    ][0]

    assert insight["evidence_ids"] == [
        "CRM-E003"
    ]

    assert recommendation[
        "related_milestone_ids"
    ] == [
        "M003"
    ]

    assert recommendation[
        "related_blocker_ids"
    ] == [
        "BLK-GAP-M003"
    ]

    assert insight["source_references"] == []


def test_unknown_evidence_reference_causes_fallback(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    invalid = deepcopy(
        valid_analysis
    )

    invalid["insights"][0]["evidence_ids"] = [
        "EVD-999"
    ]

    _, invocation = configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            invalid
        ),
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert (
        result["validation_status"]
        == "fallback"
    )

    assessment = result["assessment"]

    assert assessment["ai_analysis"] is None

    assert (
        assessment["metadata"]["execution_mode"]
        == "fallback"
    )

    assert (
        assessment["metadata"]["ai_analysis_status"]
        == "validation_failed"
    )

    assert (
        result["deterministic_assessment_unchanged"]
        is True
    )

    invocation.assert_called_once()


def test_provider_failure_causes_fallback(
    reviewed_request,
    provider_factory,
):

    _, invocation = configure_mock_provider(
        provider_factory,
        failure=RuntimeError(
            "Simulated provider failure."
        ),
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert (
        result["validation_status"]
        == "fallback"
    )

    assert (
        result["assessment"]["ai_analysis"]
        is None
    )

    assert (
        result["assessment"]["metadata"][
            "ai_analysis_status"
        ]
        == "unavailable"
    )

    assert (
        result["deterministic_assessment_unchanged"]
        is True
    )

    assert (
        result["model_invocation_attempts"]
        == 1
    )

    invocation.assert_called_once()


def test_missing_usage_metadata_is_handled(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            valid_analysis
        ),
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert (
        result["validation_status"]
        == "completed"
    )

    assert (
        result["usage_metadata_available"]
        is False
    )

    assert result["usage_metadata"] == {}


def test_available_usage_metadata_is_reported(
    reviewed_request,
    valid_analysis,
    provider_factory,
    monkeypatch,
):

    configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            valid_analysis
        ),
    )

    usage_handler = (
        harness.UsageMetadataCallbackHandler()
    )

    simulated_usage = {
        "synthetic-test-model": {
            "input_tokens": 1500,
            "output_tokens": 400,
            "total_tokens": 1900,
        }
    }

    usage_handler.usage_metadata.update(
        simulated_usage
    )

    monkeypatch.setattr(
        harness,
        "UsageMetadataCallbackHandler",
        lambda: usage_handler,
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert (
        result["usage_metadata_available"]
        is True
    )

    assert (
        result["usage_metadata"]
        == simulated_usage
    )


def test_governance_is_preserved(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            valid_analysis
        ),
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert result["requires_human_review"] is True

    assert result["action_authorized"] is False

    assessment = result["assessment"]

    assert assessment["requires_human_review"] is True

    assert assessment["action_authorized"] is False

    for insight in assessment["ai_analysis"]["insights"]:

        assert insight["verified"] is False

        assert insight["requires_human_review"] is True

    for recommendation in assessment[
        "ai_analysis"
    ]["recommendations"]:

        assert recommendation[
            "requires_human_review"
        ] is True

        assert recommendation[
            "action_authorized"
        ] is False


def test_wrong_approval_prevents_provider_creation(
    reviewed_request,
    provider_factory,
):

    inputs, preview, _ = reviewed_request

    with pytest.raises(
        harness.SyntheticValidationError,
        match="approval mismatch",
    ):

        harness.execute_validation(
            inputs=inputs,
            request_preview=preview,
            approved_fingerprint="invalid",
        )

    provider_factory.assert_not_called()


@pytest.mark.parametrize(
    "variable_name,invalid_value",
    [
        (
            "ACTIVATION_AI_ENABLED",
            "true",
        ),
        (
            "ACTIVATION_LLM_MODEL",
            "unapproved-model",
        ),
        (
            "ACTIVATION_LLM_TIMEOUT_SECONDS",
            "60",
        ),
        (
            "ACTIVATION_LLM_MAX_RETRIES",
            "1",
        ),
        (
            "ACTIVATION_LLM_MAX_TOKENS",
            "4000",
        ),
    ],
)
def test_configuration_mismatch_blocks_execution(
    reviewed_request,
    provider_factory,
    monkeypatch,
    variable_name,
    invalid_value,
):

    monkeypatch.setenv(
        variable_name,
        invalid_value,
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="configuration differs",
    ):

        execute_reviewed_request(
            reviewed_request
        )

    provider_factory.assert_not_called()


def test_missing_credentials_block_execution(
    reviewed_request,
    provider_factory,
    monkeypatch,
):

    monkeypatch.delenv(
        "OPENAI_API_KEY",
        raising=False,
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="configuration differs",
    ):

        execute_reviewed_request(
            reviewed_request
        )

    provider_factory.assert_not_called()


def test_custom_endpoint_blocks_execution(
    reviewed_request,
    provider_factory,
    monkeypatch,
):

    monkeypatch.setenv(
        "OPENAI_BASE_URL",
        "https://example.invalid",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Custom endpoint or proxy",
    ):

        execute_reviewed_request(
            reviewed_request
        )

    provider_factory.assert_not_called()


def test_inputs_remain_unchanged(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    inputs, _, _ = reviewed_request

    before = inputs.model_dump(
        mode="json"
    )

    configure_mock_provider(
        provider_factory,
        response=AIActivationAnalysis.model_validate(
            valid_analysis
        ),
    )

    execute_reviewed_request(
        reviewed_request
    )

    after = inputs.model_dump(
        mode="json"
    )

    assert before == after


# PROVIDER OUTPUT CONTRACT INTEGRATION TESTS


def assert_provider_contract_fallback(result):

    assert result["validation_status"] == "fallback"

    assert result["model_invocation_attempts"] == 1

    assert (
        result["deterministic_assessment_unchanged"]
        is True
    )

    assert result["requires_human_review"] is True

    assert result["action_authorized"] is False

    assessment = result["assessment"]

    assert assessment["activation_status"] == "at_risk"

    assert (
        assessment["progress"]["completion_percentage"]
        == pytest.approx(33.33)
    )

    assert (
        assessment["progress"]["evidence_coverage_percentage"]
        == 100.0
    )

    assert assessment["ai_analysis"] is None

    assert assessment["requires_human_review"] is True

    assert assessment["action_authorized"] is False

    assert (
        assessment["metadata"]["execution_mode"]
        == "fallback"
    )

    assert (
        assessment["metadata"]["ai_analysis_status"]
        == "validation_failed"
    )


@pytest.mark.parametrize(
    "invalid_case",
    [
        "missing_uncertainty",
        "null_uncertainty",
        "empty_uncertainty",
        "whitespace_uncertainty",
        "missing_source",
        "incorrect_source",
    ],
)
def test_provider_contract_rejects_invalid_output(
    invalid_case,
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    invalid = deepcopy(valid_analysis)

    if invalid_case == "missing_uncertainty":

        invalid["insights"][0].pop("uncertainty")

    elif invalid_case == "null_uncertainty":

        invalid["insights"][0]["uncertainty"] = None

    elif invalid_case == "empty_uncertainty":

        invalid["insights"][0]["uncertainty"] = ""

    elif invalid_case == "whitespace_uncertainty":

        invalid["insights"][0]["uncertainty"] = "   "

    elif invalid_case == "missing_source":

        invalid["recommendations"][0].pop("source")

    elif invalid_case == "incorrect_source":

        invalid["recommendations"][0]["source"] = (
            "deterministic"
        )

    else:

        raise AssertionError("Unknown test case.")

    _, invocation = configure_mock_provider(
        provider_factory,
        response=invalid,
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert_provider_contract_fallback(result)

    provider_factory.assert_called_once()

    invocation.assert_called_once()


def test_provider_parsing_failure_is_validation_failure(
    reviewed_request,
    provider_factory,
):

    model = MagicMock()

    invocation = MagicMock()

    def simulate_parsing_failure(prompt):

        invocation(prompt)

        return {
            "raw": None,
            "parsed": None,
            "parsing_error": ValueError(
                "SYNTHETIC_RAW_ERROR_MUST_NOT_LEAK"
            ),
        }

    model.with_structured_output.return_value = (
        RunnableLambda(simulate_parsing_failure)
    )

    provider_factory.side_effect = None

    provider_factory.return_value = model

    result = execute_reviewed_request(
        reviewed_request
    )

    assert_provider_contract_fallback(result)

    assert (
        "SYNTHETIC_RAW_ERROR_MUST_NOT_LEAK"
        not in str(result)
    )

    provider_factory.assert_called_once()

    invocation.assert_called_once()


def test_valid_provider_schema_completes_hybrid_workflow(
    reviewed_request,
    valid_analysis,
    provider_factory,
):

    parsed = ProviderActivationAnalysis.model_validate(
        valid_analysis
    )

    model, invocation = configure_mock_provider(
        provider_factory,
        response=parsed,
    )

    result = execute_reviewed_request(
        reviewed_request
    )

    assert result["validation_status"] == "completed"

    assert result["model_invocation_attempts"] == 1

    assert (
        result["deterministic_assessment_unchanged"]
        is True
    )

    assert result["requires_human_review"] is True

    assert result["action_authorized"] is False

    assessment = result["assessment"]

    assert assessment["activation_status"] == "at_risk"

    assert (
        assessment["metadata"]["execution_mode"]
        == "hybrid"
    )

    assert (
        assessment["metadata"]["ai_analysis_status"]
        == "completed"
    )

    analysis = assessment["ai_analysis"]

    assert analysis is not None

    assert len(analysis["insights"]) == 1

    assert len(analysis["recommendations"]) == 1

    insight = analysis["insights"][0]

    recommendation = analysis["recommendations"][0]

    assert insight["uncertainty"].strip()

    assert insight["verified"] is False

    assert insight["requires_human_review"] is True

    assert insight["evidence_ids"] == ["CRM-E003"]

    assert recommendation["source"] == "llm"

    assert recommendation["requires_human_review"] is True

    assert recommendation["action_authorized"] is False

    assert recommendation["related_milestone_ids"] == [
        "M003"
    ]

    assert recommendation["evidence_ids"] == [
        "CRM-E003"
    ]

    provider_factory.assert_called_once()

    invocation.assert_called_once()

    model.with_structured_output.assert_called_once_with(
        ProviderActivationAnalysis,
        method="function_calling",
        strict=False,
        include_raw=True,
    )
