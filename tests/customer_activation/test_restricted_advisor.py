"""
Restricted advisory execution regression tests.

Agent #5 - Customer Activation Agent V0.1.0

All model responses are simulated locally.
"""

from copy import deepcopy
from unittest.mock import MagicMock, patch

import pytest

from langchain_core.runnables import RunnableLambda

from agents.customer_activation.workflow_inputs import (
    load_synthetic_workflow_inputs,
    InputMode,
)

from agents.customer_activation.workflow import (
    run_activation_workflow,
    run_deterministic_assessment,
    prepare_workflow_advisory_context,
)

from agents.customer_activation.outbound_context import (
    project_outbound_context,
)

from agents.customer_activation.restricted_advisor import (
    run_restricted_advisory,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from tests.customer_activation.test_ai_activation_advisor import (
    valid_response,
)


@pytest.fixture(autouse=True)
def prevent_live_provider_factory():

    with patch(
        "agents.customer_activation."
        "ai_activation_advisor.create_chat_model",
        side_effect=AssertionError(
            "Live provider factory must not be invoked."
        ),
    ) as factory:

        yield

        factory.assert_not_called()


@pytest.fixture
def inputs():

    return load_synthetic_workflow_inputs(
        "tests/customer_activation/fixtures/crm/crm_delayed_activation.json",
        "configs/customer_activation/crm_activation_v1.json",
    )


@pytest.fixture
def grounded(inputs):

    result = run_deterministic_assessment(inputs)

    return prepare_workflow_advisory_context(
        inputs,
        result,
    )


@pytest.fixture
def config():

    return LLMConfig(
        enabled=True,
        model_name="synthetic-test-model",
    )


@pytest.fixture
def response(grounded):

    mapping = project_outbound_context(
        grounded
    ).reference_mapping

    payload = valid_response()

    evidence_alias = mapping.encode(
        "evidence_ids",
        "CRM-E003",
    )

    payload["insights"][0]["evidence_ids"] = [
        evidence_alias
    ]

    payload["insights"][0]["source_references"] = []

    payload["recommendations"][0].update({
        "evidence_ids": [
            evidence_alias
        ],
        "related_milestone_ids": [
            mapping.encode(
                "milestone_ids",
                "M003",
            )
        ],
        "related_blocker_ids": [
            mapping.encode(
                "blocker_ids",
                "BLK-GAP-M003",
            )
        ],
    })

    return payload


def mock_model(payload, captured=None):

    def respond(prompt):

        if captured is not None:

            captured.extend(
                prompt.to_messages()
            )

        return deepcopy(payload)

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(respond)
    )

    return model


def test_valid_aliases_resolved(
    grounded,
    config,
    response,
):

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "completed"

    assert result.analysis is not None

    assert result.analysis.insights[0].evidence_ids == [
        "CRM-E003"
    ]

    recommendation = result.analysis.recommendations[0]

    assert recommendation.related_milestone_ids == [
        "M003"
    ]

    assert recommendation.related_blocker_ids == [
        "BLK-GAP-M003"
    ]


def test_actual_model_messages_are_restricted(
    inputs,
    config,
    response,
):

    modified = inputs.model_copy(deep=True)

    sentinel = "PRIVATE_MESSAGE_SENTINEL_123456"

    modified.context.customer_goals.append(
        sentinel
    )

    modified.context.onboarding_summary = (
        sentinel
    )

    captured = []

    report = run_activation_workflow(
        modified,
        llm_config=config,
        model=mock_model(
            response,
            captured,
        ),
    )

    assert report.metadata.ai_analysis_status.value == (
        "completed"
    )

    assert captured

    transmitted = "\n".join(
        str(message.content)
        for message in captured
    )

    assert sentinel not in transmitted

    assert modified.context.customer_name not in (
        transmitted
    )

    assert modified.context.deal_id not in (
        transmitted
    )

    assert "CRM-E003" not in transmitted

    assert "synthetic_crm_context" not in transmitted

    assert "outbound_context_version" in transmitted


@pytest.mark.parametrize(
    "invalid_reference",
    [
        "CRM-E003",
        "EVD-999999",
        "MIL-001",
    ],
)
def test_invalid_evidence_alias_rejected(
    grounded,
    config,
    response,
    invalid_reference,
):

    response["insights"][0]["evidence_ids"] = [
        invalid_reference
    ]

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "validation_failed"

    assert result.analysis is None


def test_duplicate_alias_rejected(
    grounded,
    config,
    response,
):

    aliases = response["insights"][0][
        "evidence_ids"
    ]

    aliases.append(aliases[0])

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "validation_failed"

    assert result.analysis is None


def test_source_reference_rejected(
    grounded,
    config,
    response,
):

    response["insights"][0]["source_references"] = [
        "synthetic_crm_context"
    ]

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "validation_failed"

    assert result.analysis is None


def test_original_milestone_identifier_rejected(
    grounded,
    config,
    response,
):

    response["recommendations"][0][
        "related_milestone_ids"
    ] = ["M003"]

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "validation_failed"

    assert result.analysis is None


def test_original_blocker_identifier_rejected(
    grounded,
    config,
    response,
):

    response["recommendations"][0][
        "related_blocker_ids"
    ] = ["BLK-GAP-M003"]

    result = run_restricted_advisory(
        grounded,
        config,
        mock_model(response),
    )

    assert result.status.value == "validation_failed"

    assert result.analysis is None


def test_malformed_outbound_context_prevents_invocation(
    grounded,
    config,
):

    modified = deepcopy(grounded)

    del modified["reference_catalogue"]

    model = MagicMock()

    result = run_restricted_advisory(
        modified,
        config,
        model,
    )

    assert result.status.value == "validation_failed"

    model.with_structured_output.assert_not_called()


def test_disabled_advisor_prevents_invocation(
    grounded,
):

    model = MagicMock()

    result = run_restricted_advisory(
        grounded,
        LLMConfig(enabled=False),
        model,
    )

    assert result.status.value == "not_requested"

    model.with_structured_output.assert_not_called()


def test_live_provider_remains_restricted(
    grounded,
    config,
):

    result = run_restricted_advisory(
        grounded,
        config,
        model=None,
    )

    assert result.status.value == "unavailable"

    assert result.analysis is None


def test_operational_workflow_remains_restricted(
    inputs,
    config,
):

    operational = inputs.model_copy(
        update={
            "input_mode": InputMode.OPERATIONAL,
        }
    )

    model = MagicMock()

    report = run_activation_workflow(
        operational,
        llm_config=config,
        model=model,
    )

    assert report.metadata.ai_analysis_status.value == (
        "unavailable"
    )

    assert report.ai_analysis is None

    model.with_structured_output.assert_not_called()


def test_deterministic_findings_preserved(
    inputs,
    config,
    response,
):

    baseline = run_activation_workflow(inputs)

    hybrid = run_activation_workflow(
        inputs,
        llm_config=config,
        model=mock_model(response),
    )

    assert hybrid.metadata.execution_mode.value == (
        "hybrid"
    )

    excluded = {
        "metadata",
        "ai_analysis",
    }

    assert baseline.model_dump(
        exclude=excluded
    ) == hybrid.model_dump(
        exclude=excluded
    )


def test_invalid_response_preserves_deterministic_report(
    inputs,
    config,
    response,
):

    baseline = run_activation_workflow(inputs)

    response["insights"][0]["evidence_ids"] = [
        "CRM-E003"
    ]

    fallback = run_activation_workflow(
        inputs,
        llm_config=config,
        model=mock_model(response),
    )

    assert fallback.metadata.execution_mode.value == (
        "fallback"
    )

    assert fallback.ai_analysis is None

    excluded = {
        "metadata",
        "ai_analysis",
    }

    assert baseline.model_dump(
        exclude=excluded
    ) == fallback.model_dump(
        exclude=excluded
    )


def test_model_failure_preserves_deterministic_report(
    inputs,
    config,
):

    baseline = run_activation_workflow(inputs)

    def fail(prompt):

        raise RuntimeError(
            "SIMULATED_PROVIDER_FAILURE"
        )

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(fail)
    )

    fallback = run_activation_workflow(
        inputs,
        llm_config=config,
        model=model,
    )

    assert fallback.metadata.execution_mode.value == (
        "fallback"
    )

    assert fallback.ai_analysis is None

    excluded = {
        "metadata",
        "ai_analysis",
    }

    assert baseline.model_dump(
        exclude=excluded
    ) == fallback.model_dump(
        exclude=excluded
    )


def test_human_governance_preserved(
    inputs,
    config,
    response,
):

    report = run_activation_workflow(
        inputs,
        llm_config=config,
        model=mock_model(response),
    )

    assert report.ai_analysis is not None

    assert report.requires_human_review is True

    assert report.action_authorized is False

    for insight in report.ai_analysis.insights:

        assert insight.verified is False

        assert insight.requires_human_review is True

    for recommendation in (
        report.ai_analysis.recommendations
    ):

        assert recommendation.requires_human_review is True

        assert recommendation.action_authorized is False
