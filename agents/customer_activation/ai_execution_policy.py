"""
AI execution policy.

Agent #5 - Customer Activation Agent V0.1.0

Development policy:
- AI disabled by default.
- Operational AI execution restricted.
- Synthetic mock-model execution permitted.
- Live provider execution temporarily blocked.
"""

from dataclasses import dataclass

from agents.customer_activation.workflow_inputs import (
    InputMode,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)


@dataclass(frozen=True)
class AIExecutionDecision:

    permitted: bool

    reason_code: str

    rationale: str


def evaluate_ai_execution_policy(
    input_mode: InputMode,
    config: LLMConfig,
    model_injected: bool = False,
) -> AIExecutionDecision:
    """
    Evaluate the development AI execution policy.

    Injected models are intended for trusted local
    testing. Injection alone does not prove that
    a model cannot make network requests.
    """

    if not config.enabled:

        return AIExecutionDecision(
            permitted=False,
            reason_code="ai_not_requested",
            rationale="AI advisory execution was not requested.",
        )

    if input_mode != InputMode.SYNTHETIC:

        return AIExecutionDecision(
            permitted=False,
            reason_code="operational_ai_restricted",
            rationale=(
                "Operational AI execution is restricted "
                "by the current data protection policy."
            ),
        )

    if not model_injected:

        return AIExecutionDecision(
            permitted=False,
            reason_code="live_provider_restricted",
            rationale=(
                "Live provider execution is temporarily "
                "restricted pending outbound context review."
            ),
        )

    return AIExecutionDecision(
        permitted=True,
        reason_code="synthetic_test_execution",
        rationale=(
            "Synthetic advisory execution using an "
            "injected test model is permitted."
        ),
    )
