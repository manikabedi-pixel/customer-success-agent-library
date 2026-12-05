"""
LangChain structured activation advisory workflow.

Agent #5 - Customer Activation Agent V0.1.0

The AI advisor interprets an existing deterministic
assessment. It cannot replace activation findings
or authorise external actions.

Application-level evidence validation is performed
by a separate validation layer.
"""

from dataclasses import dataclass, field

from langchain_core.language_models.chat_models import (
    BaseChatModel,
)

from langchain_core.exceptions import OutputParserException

from langchain_core.tracers.context import tracing_v2_enabled

from langsmith import tracing_context

from pydantic import ValidationError

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
    AIAnalysisStatus,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
    LLMConfigurationError,
    LLMUnavailableError,
    create_chat_model,
)

from agents.customer_activation.prompts import (
    PROMPT_VERSION,
    PromptContextError,
    create_activation_prompt,
    serialize_advisory_context,
)


class AIAdvisorError(RuntimeError):
    """AI advisory workflow failure."""


class AIAdvisorValidationError(ValueError):
    """Invalid AI advisory output."""


@dataclass
class AIAdvisorResult:
    """
    Result of an AI advisory attempt.

    Successful structural validation does not
    establish factual or causal correctness.
    """

    status: AIAnalysisStatus

    analysis: AIActivationAnalysis | None = None

    model_provider: str | None = None

    model_name: str | None = None

    prompt_version: str = PROMPT_VERSION

    warnings: list[str] = field(
        default_factory=list
    )

    @property
    def successful(self) -> bool:

        return (
            self.status == AIAnalysisStatus.COMPLETED
            and self.analysis is not None
        )


from agents.customer_activation.provider_output_schema import (
    ProviderActivationAnalysis,
    convert_provider_analysis,
)


def create_advisory_chain(
    model: BaseChatModel,
):
    """
    Compose a LangChain prompt and structured model.

    No model invocation is performed here.
    """

    prompt = create_activation_prompt()

    structured_model = model.with_structured_output(
        ProviderActivationAnalysis
    )

    return prompt | structured_model


def validate_structured_analysis(
    raw_output: object,
) -> AIActivationAnalysis:
    """
    Validate the structural AI output contract.

    Evidence-reference and semantic checks are
    handled by the application validation layer.
    """

    try:

        if isinstance(
            raw_output,
            AIActivationAnalysis,
        ):

            provider_analysis = (
                ProviderActivationAnalysis.model_validate(
                    raw_output.model_dump()
                )
            )

        else:

            provider_analysis = (
                ProviderActivationAnalysis.model_validate(
                    raw_output
                )
            )

        analysis = convert_provider_analysis(
            provider_analysis
        )

    except ValidationError:

        raise AIAdvisorValidationError(
            "AI output does not satisfy the "
            "structured advisory schema."
        ) from None

    if not analysis.summary.strip():

        raise AIAdvisorValidationError(
            "AI advisory summary is empty."
        )

    for recommendation in analysis.recommendations:

        if recommendation.source != "llm":

            raise AIAdvisorValidationError(
                "AI recommendation source must be llm."
            )

        if recommendation.action_authorized:

            raise AIAdvisorValidationError(
                "AI recommendations cannot "
                "authorise external actions."
            )

        if not recommendation.requires_human_review:

            raise AIAdvisorValidationError(
                "AI recommendations require human review."
            )

    for insight in analysis.insights:

        if insight.verified:

            raise AIAdvisorValidationError(
                "AI-generated insights cannot "
                "be marked as verified."
            )

        if not insight.requires_human_review:

            raise AIAdvisorValidationError(
                "AI insights require human review."
            )

    return analysis


def run_ai_activation_advisor(
    advisory_context: dict,
    config: LLMConfig,
    model: BaseChatModel | None = None,
) -> AIAdvisorResult:
    """
    Execute the optional LangChain advisory workflow.

    A supplied model supports isolated testing.

    The deterministic assessment is not modified.
    """

    if not config.enabled:

        return AIAdvisorResult(
            status=AIAnalysisStatus.NOT_REQUESTED,
        )

    metadata = {
        "model_provider": config.provider.value,
        "model_name": config.model_name,
    }

    # Validate context before creating or invoking
    # a language model.

    try:

        serialized_context = serialize_advisory_context(
            advisory_context
        )

    except PromptContextError:

        return AIAdvisorResult(
            status=AIAnalysisStatus.VALIDATION_FAILED,
            warnings=[
                "AI advisory context validation failed."
            ],
            **metadata,
        )

    # DEVELOPMENT_LIVE_PROVIDER_GUARD
    # Only explicitly injected test models are permitted.
    # Live provider construction remains disabled pending
    # outbound context and data protection review.

    if model is None:

        return AIAdvisorResult(
            status=AIAnalysisStatus.UNAVAILABLE,
            warnings=[
                "Live provider execution is temporarily restricted."
            ],
            **metadata,
        )

    # Construct and invoke the LangChain chain.

    try:

        with tracing_context(enabled=False):

            chain = create_advisory_chain(
                model
            )

            raw_output = chain.invoke(
                {
                    "assessment_json": serialized_context
                }
            )

    except (
        OutputParserException,
        ValidationError,
    ):

        return AIAdvisorResult(
            status=AIAnalysisStatus.VALIDATION_FAILED,
            warnings=[
                "Model output could not be parsed "
                "into the required advisory schema."
            ],
            **metadata,
        )

    except Exception:

        # Do not expose raw provider exceptions,
        # which may contain sensitive information.

        return AIAdvisorResult(
            status=AIAnalysisStatus.UNAVAILABLE,
            warnings=[
                "AI advisory model invocation failed."
            ],
            **metadata,
        )

    # Independently validate the returned object.

    try:

        analysis = validate_structured_analysis(
            raw_output
        )

    except AIAdvisorValidationError:

        return AIAdvisorResult(
            status=AIAnalysisStatus.VALIDATION_FAILED,
            warnings=[
                "Structured AI advisory validation failed."
            ],
            **metadata,
        )

    return AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=analysis,
        **metadata,
    )
