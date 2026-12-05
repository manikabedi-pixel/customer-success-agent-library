"""
Automated AI execution policy tests.

Agent #5 - Customer Activation Agent V0.1.0
"""

import pytest

from agents.customer_activation.workflow_inputs import (
    InputMode,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from agents.customer_activation.ai_execution_policy import (
    evaluate_ai_execution_policy,
)


@pytest.mark.parametrize(
    "input_mode,enabled,model_injected,"
    "expected_permission,expected_reason",
    [
        (
            InputMode.SYNTHETIC,
            False,
            False,
            False,
            "ai_not_requested",
        ),
        (
            InputMode.OPERATIONAL,
            False,
            True,
            False,
            "ai_not_requested",
        ),
        (
            InputMode.SYNTHETIC,
            True,
            True,
            True,
            "synthetic_test_execution",
        ),
        (
            InputMode.SYNTHETIC,
            True,
            False,
            False,
            "live_provider_restricted",
        ),
        (
            InputMode.OPERATIONAL,
            True,
            False,
            False,
            "operational_ai_restricted",
        ),
        (
            InputMode.OPERATIONAL,
            True,
            True,
            False,
            "operational_ai_restricted",
        ),
    ],
)
def test_ai_execution_policy(
    input_mode,
    enabled,
    model_injected,
    expected_permission,
    expected_reason,
):

    config = LLMConfig(
        enabled=enabled,
        model_name="synthetic-test-model",
    )

    decision = evaluate_ai_execution_policy(
        input_mode=input_mode,
        config=config,
        model_injected=model_injected,
    )

    assert decision.permitted == expected_permission

    assert decision.reason_code == expected_reason

    assert decision.rationale.strip()
