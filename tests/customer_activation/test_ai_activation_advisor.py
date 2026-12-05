"""
Tests for the LangChain activation advisory workflow.

Agent #5 - Customer Activation Agent V0.1.0

All model responses are simulated.
"""

import copy

from unittest.mock import MagicMock, patch

import pytest

from langchain_core.runnables import RunnableLambda

from langchain_core.exceptions import OutputParserException

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
    AIAnalysisStatus,
)

from agents.customer_activation.llm_provider import (
    load_llm_config,
    LLMUnavailableError,
)

from agents.customer_activation.prompts import (
    PROMPT_VERSION,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorValidationError,
    run_ai_activation_advisor,
    validate_structured_analysis,
)


@pytest.fixture
def config():

    return load_llm_config({
        "ACTIVATION_AI_ENABLED": "true",
        "ACTIVATION_LLM_MODEL": "synthetic-test-model",
    })


@pytest.fixture
def context():

    return {
        "activation_status": "in_progress",
        "assessment_authority": "deterministic_engine",
    }


def valid_response():

    return {
        "summary": (
            "The remaining activation gaps "
            "require investigation."
        ),

        "insights": [
            {
                "insight_id": "AI-INS-001",
                "category": "potential_dependency",
                "description": (
                    "A reported dependency may "
                    "require clarification."
                ),
                "rationale": (
                    "The relationship has not "
                    "been established."
                ),
                "uncertainty": (
                    "Additional evidence is required."
                ),
                "verified": False,
                "requires_human_review": True,
            }
        ],

        "recommendations": [
            {
                "recommendation_id": "AI-REC-001",
                "title": "Investigate activation gap",
                "description": (
                    "Review remaining milestone requirements."
                ),
                "rationale": (
                    "The underlying cause remains unknown."
                ),
                "priority": "medium",
                "source": "llm",
                "requires_human_review": True,
                "action_authorized": False,
            }
        ],

        "clarification_questions": [
            "What prevents milestone completion?"
        ],

        "limitations": [
            "Underlying causes are not established."
        ],
    }


def mock_model_returning(response):

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(
            lambda prompt_value: response
        )
    )

    return model


# --------------------------------------------------
# Successful advisory generation: 5 tests
# --------------------------------------------------

def test_successful_structured_model_response(
    context,
    config,
):

    analysis = AIActivationAnalysis.model_validate(
        valid_response()
    )

    model = mock_model_returning(analysis)

    result = run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    assert result.status == AIAnalysisStatus.COMPLETED

    assert result.successful is True

    assert result.analysis is not None

    assert result.analysis == analysis


def test_successful_dictionary_response(
    context,
    config,
):

    result = run_ai_activation_advisor(
        context,
        config,
        model=mock_model_returning(
            valid_response()
        ),
    )

    assert isinstance(
        result.analysis,
        AIActivationAnalysis,
    )

    assert result.successful


from agents.customer_activation.provider_output_schema import (
    ProviderActivationAnalysis,
)


def test_structured_schema_passed_to_model(
    context,
    config,
):

    model = mock_model_returning(
        valid_response()
    )

    run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    model.with_structured_output.assert_called_once_with(
        ProviderActivationAnalysis
    )


def test_actual_langchain_message_composition(
    context,
    config,
):

    received_messages = []

    def response(prompt_value):

        received_messages.extend(
            prompt_value.to_messages()
        )

        return valid_response()

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(response)
    )

    result = run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    assert result.successful

    assert len(received_messages) == 2

    assert received_messages[0].type == "system"

    assert received_messages[1].type == "human"

    assert (
        '"activation_status":"in_progress"'
        in received_messages[1].content
    )


def test_advisory_execution_metadata(
    context,
    config,
):

    result = run_ai_activation_advisor(
        context,
        config,
        model=mock_model_returning(
            valid_response()
        ),
    )

    assert result.model_provider == "openai"

    assert result.model_name == "synthetic-test-model"

    assert result.prompt_version == PROMPT_VERSION

    assert result.warnings == []


# --------------------------------------------------
# Failure isolation: 6 tests
# --------------------------------------------------

def test_disabled_ai_does_not_invoke_model(
    context,
):

    model = MagicMock()

    result = run_ai_activation_advisor(
        context,
        load_llm_config({}),
        model=model,
    )

    assert result.status == AIAnalysisStatus.NOT_REQUESTED

    assert result.analysis is None

    assert not result.successful

    model.with_structured_output.assert_not_called()


def test_missing_credentials_returns_unavailable(
    context,
    config,
):

    result = run_ai_activation_advisor(
        context,
        config,
    )

    assert result.status == AIAnalysisStatus.UNAVAILABLE

    assert result.analysis is None


def test_provider_initialisation_failure(
    context,
    config,
):

    with patch(
        "agents.customer_activation.ai_activation_advisor.create_chat_model",
        side_effect=LLMUnavailableError(
            "Synthetic provider failure."
        ),
    ):

        result = run_ai_activation_advisor(
            context,
            config,
        )

    assert result.status == AIAnalysisStatus.UNAVAILABLE

    assert result.analysis is None


def test_model_invocation_failure(
    context,
    config,
):

    def fail(prompt_value):

        raise RuntimeError(
            "Sensitive synthetic provider detail."
        )

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(fail)
    )

    result = run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    assert result.status == AIAnalysisStatus.UNAVAILABLE

    assert result.analysis is None

    assert (
        "Sensitive synthetic provider detail"
        not in str(result.warnings)
    )


def test_parser_failure(
    context,
    config,
):

    def fail(prompt_value):

        raise OutputParserException(
            "Synthetic parser failure."
        )

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(fail)
    )

    result = run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None


def test_oversized_context_rejected_before_invocation(
    config,
):

    model = MagicMock()

    result = run_ai_activation_advisor(
        {"description": "x" * 30000},
        config,
        model=model,
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    model.with_structured_output.assert_not_called()


# --------------------------------------------------
# Structured output validation: 6 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"unexpected_field": "invalid"},
        {"summary": ""},
        {"summary": "   "},
    ],
)
def test_invalid_structured_output(
    context,
    config,
    response,
):

    result = run_ai_activation_advisor(
        context,
        config,
        model=mock_model_returning(response),
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None

    assert result.successful is False


def test_incorrect_recommendation_source():

    response = valid_response()

    response["recommendations"][0]["source"] = (
        "deterministic"
    )

    with pytest.raises(
        AIAdvisorValidationError,
        match="AI output does not satisfy the structured advisory schema",
    ):

        validate_structured_analysis(response)


# --------------------------------------------------
# Governance and isolation: 3 tests
# --------------------------------------------------

def test_external_action_authorisation_rejected(
    context,
    config,
):

    response = valid_response()

    response["recommendations"][0][
        "action_authorized"
    ] = True

    result = run_ai_activation_advisor(
        context,
        config,
        model=mock_model_returning(response),
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None


def test_verified_ai_insight_rejected(
    context,
    config,
):

    response = valid_response()

    response["insights"][0]["verified"] = True

    result = run_ai_activation_advisor(
        context,
        config,
        model=mock_model_returning(response),
    )

    assert (
        result.status
        == AIAnalysisStatus.VALIDATION_FAILED
    )

    assert result.analysis is None


def test_single_invocation_and_context_preservation(
    context,
    config,
):

    original = copy.deepcopy(context)

    invocation_count = 0

    def response(prompt_value):

        nonlocal invocation_count

        invocation_count += 1

        return valid_response()

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(response)
    )

    result = run_ai_activation_advisor(
        context,
        config,
        model=model,
    )

    assert result.successful

    assert invocation_count == 1

    assert context == original
