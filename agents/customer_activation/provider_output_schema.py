"""
Provider-facing structured output contracts for
the Customer Activation Advisory Assistant.

These models strengthen LLM output requirements
without changing the internal assessment schema.

Provider output remains subject to application-level
validation, reference validation and human review.
"""

from typing import Literal

from pydantic import Field

from agents.customer_activation.schemas import (
    AIActivationInsight,
    AIActivationAnalysis,
    ActivationRecommendation,
)


class ProviderActivationInsight(AIActivationInsight):
    """
    An AI-generated insight requiring an explicit
    statement of uncertainty.
    """

    uncertainty: str = Field(
        min_length=1,
        description=(
            "Required explicit uncertainty statement. "
            "Explain what the supplied assessment "
            "does not establish, including relevant "
            "unknown causes or missing contextual "
            "information. Do not omit this field "
            "or return null."
        ),
    )


class ProviderActivationRecommendation(
    ActivationRecommendation
):
    """
    An AI-generated recommendation requiring
    explicit LLM provenance.
    """

    source: Literal["llm"] = Field(
        description=(
            "Required provenance field. "
            "AI-generated recommendations must "
            "explicitly identify their source as llm."
        ),
    )


class ProviderActivationAnalysis(AIActivationAnalysis):
    """
    Provider-facing advisory output contract.

    The deterministic activation assessment remains
    authoritative. All generated insights remain
    unverified and recommendations require human review.
    """

    insights: list[ProviderActivationInsight] = Field(
        default_factory=list,
    )

    recommendations: list[
        ProviderActivationRecommendation
    ] = Field(
        default_factory=list,
    )


def convert_provider_analysis(
    analysis: ProviderActivationAnalysis,
) -> AIActivationAnalysis:
    """
    Convert validated provider output into the existing
    internal advisory representation.

    Conversion does not establish evidence grounding
    or authorize any external action.
    """

    validated = ProviderActivationAnalysis.model_validate(
        analysis.model_dump()
    )

    return AIActivationAnalysis.model_validate(
        validated.model_dump()
    )
