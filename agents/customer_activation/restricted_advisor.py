"""
Restricted AI advisory execution.

Agent #5 - Customer Activation Agent V0.1.0

Coordinates outbound projection, advisory execution,
alias validation, local reference resolution and
authoritative application validation.

Does not authorise live provider execution.
"""

from pydantic import ValidationError

from langchain_core.language_models.chat_models import (
    BaseChatModel,
)

from agents.customer_activation.schemas import (
    AIAnalysisStatus,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
    run_ai_activation_advisor,
)

from agents.customer_activation.outbound_context import (
    OutboundContextError,
    project_outbound_context,
)

from agents.customer_activation.reference_mapping import (
    ReferenceMappingError,
    resolve_analysis_references,
)

from agents.customer_activation.ai_validation import (
    validate_advisor_result,
)


def failed_advisory_result(
    candidate: AIAdvisorResult,
    warning: str,
) -> AIAdvisorResult:

    return AIAdvisorResult(
        status=AIAnalysisStatus.VALIDATION_FAILED,
        model_provider=candidate.model_provider,
        model_name=candidate.model_name,
        prompt_version=candidate.prompt_version,
        warnings=[
            *candidate.warnings,
            warning,
        ],
    )


def run_restricted_advisory(
    grounded_context: dict,
    config: LLMConfig,
    model: BaseChatModel | None = None,
) -> AIAdvisorResult:
    """
    Execute advisory intelligence using a restricted
    outbound payload.

    The original grounded context remains local.
    """

    if not config.enabled:

        return AIAdvisorResult(
            status=AIAnalysisStatus.NOT_REQUESTED,
        )

    if model is None:

        return AIAdvisorResult(
            status=AIAnalysisStatus.UNAVAILABLE,
            model_provider=config.provider.value,
            model_name=config.model_name,
            warnings=[
                "Live provider execution remains restricted."
            ],
        )

    try:

        projection = project_outbound_context(
            grounded_context
        )

        outbound_context = (
            projection.model_facing_context()
        )

    except OutboundContextError:

        return AIAdvisorResult(
            status=AIAnalysisStatus.VALIDATION_FAILED,
            model_provider=config.provider.value,
            model_name=config.model_name,
            warnings=[
                "Restricted outbound context "
                "could not be prepared."
            ],
        )

    candidate = run_ai_activation_advisor(
        advisory_context=outbound_context,
        config=config,
        model=model,
    )

    if candidate.status != AIAnalysisStatus.COMPLETED:

        return candidate

    # First validate the model response against
    # the aliases actually exposed to the model.

    alias_validated = validate_advisor_result(
        candidate,
        outbound_context,
    )

    if (
        alias_validated.status
        != AIAnalysisStatus.COMPLETED
    ):

        return alias_validated

    if alias_validated.analysis is None:

        return failed_advisory_result(
            alias_validated,
            "Validated advisory analysis is unavailable.",
        )

    # Restore original identifiers locally.

    try:

        resolved_analysis = resolve_analysis_references(
            alias_validated.analysis,
            projection.reference_mapping,
        )

    except (
        ReferenceMappingError,
        ValidationError,
    ):

        return failed_advisory_result(
            alias_validated,
            "AI reference resolution failed.",
        )

    resolved_candidate = AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=resolved_analysis,
        model_provider=alias_validated.model_provider,
        model_name=alias_validated.model_name,
        prompt_version=alias_validated.prompt_version,
        warnings=list(alias_validated.warnings),
    )

    # Validate again using the original local
    # grounded reference catalogue.

    return validate_advisor_result(
        resolved_candidate,
        grounded_context,
    )
