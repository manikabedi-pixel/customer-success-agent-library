"""
Offline regression tests for the stricter
provider-facing advisory output contract.
"""

from copy import deepcopy

import pytest

from pydantic import ValidationError

from langchain_core.utils.function_calling import (
    convert_to_openai_tool,
)

from agents.customer_activation.schemas import (
    AIActivationInsight,
    AIActivationAnalysis,
)

from agents.customer_activation.provider_output_schema import (
    ProviderActivationInsight,
    ProviderActivationRecommendation,
    ProviderActivationAnalysis,
    convert_provider_analysis,
)


@pytest.fixture
def valid_insight():

    return {
        "insight_id": "AI-INS-001",
        "category": "activation_risk",
        "description": (
            "A required milestone remains incomplete."
        ),
        "rationale": (
            "The supplied assessment identifies "
            "an incomplete required milestone."
        ),
        "evidence_ids": ["EVD-003"],
        "source_references": [],
        "uncertainty": (
            "The underlying cause of the incomplete "
            "milestone is not established."
        ),
        "verified": False,
        "requires_human_review": True,
    }


@pytest.fixture
def valid_recommendation():

    return {
        "recommendation_id": "AI-REC-001",
        "title": "Investigate incomplete milestone",
        "description": (
            "Confirm the outstanding prerequisites."
        ),
        "rationale": (
            "A required activation milestone "
            "remains incomplete."
        ),
        "priority": "high",
        "related_blocker_ids": ["BLK-002"],
        "related_milestone_ids": ["MIL-003"],
        "evidence_ids": ["EVD-003"],
        "suggested_owner": "Customer Success Manager",
        "source": "llm",
        "requires_human_review": True,
        "action_authorized": False,
    }


def test_valid_provider_insight(valid_insight):

    insight = ProviderActivationInsight.model_validate(
        valid_insight
    )

    assert insight.uncertainty

    assert insight.verified is False

    assert insight.requires_human_review is True


def test_missing_uncertainty_rejected(valid_insight):

    document = deepcopy(valid_insight)

    document.pop("uncertainty")

    with pytest.raises(ValidationError):

        ProviderActivationInsight.model_validate(
            document
        )


@pytest.mark.parametrize(
    "uncertainty",
    [
        None,
        "",
        " ",
        "\n\t",
    ],
)
def test_invalid_uncertainty_rejected(
    valid_insight,
    uncertainty,
):

    document = deepcopy(valid_insight)

    document["uncertainty"] = uncertainty

    with pytest.raises(ValidationError):

        ProviderActivationInsight.model_validate(
            document
        )


def test_valid_provider_recommendation(
    valid_recommendation,
):

    recommendation = (
        ProviderActivationRecommendation.model_validate(
            valid_recommendation
        )
    )

    assert recommendation.source == "llm"

    assert recommendation.action_authorized is False

    assert recommendation.requires_human_review is True


def test_missing_recommendation_source_rejected(
    valid_recommendation,
):

    document = deepcopy(valid_recommendation)

    document.pop("source")

    with pytest.raises(ValidationError):

        ProviderActivationRecommendation.model_validate(
            document
        )


@pytest.mark.parametrize(
    "source",
    [
        "deterministic",
        "",
        None,
    ],
)
def test_invalid_recommendation_source_rejected(
    valid_recommendation,
    source,
):

    document = deepcopy(valid_recommendation)

    document["source"] = source

    with pytest.raises(ValidationError):

        ProviderActivationRecommendation.model_validate(
            document
        )


def test_provider_analysis_conversion(
    valid_insight,
    valid_recommendation,
):

    provider_analysis = (
        ProviderActivationAnalysis.model_validate(
            {
                "summary": "Required milestone incomplete.",
                "insights": [valid_insight],
                "recommendations": [
                    valid_recommendation
                ],
                "clarification_questions": [
                    "What prerequisites remain outstanding?"
                ],
                "limitations": [
                    "Underlying cause is not established."
                ],
            }
        )
    )

    internal_analysis = convert_provider_analysis(
        provider_analysis
    )

    assert type(internal_analysis) is AIActivationAnalysis

    assert (
        internal_analysis.model_dump()
        == provider_analysis.model_dump()
    )

    assert (
        internal_analysis.insights[0].uncertainty
        == valid_insight["uncertainty"]
    )

    assert (
        internal_analysis.recommendations[0].source
        == "llm"
    )


def test_internal_schema_remains_compatible(
    valid_insight,
):

    document = deepcopy(valid_insight)

    document.pop("uncertainty")

    insight = AIActivationInsight.model_validate(
        document
    )

    assert insight.uncertainty is None


def test_converted_function_schema_requires_uncertainty():

    tool = convert_to_openai_tool(
        ProviderActivationAnalysis,
        strict=False,
    )

    schema = tool["function"]["parameters"]

    insight_schema = schema[
        "properties"
    ]["insights"]["items"]

    assert (
        "uncertainty"
        in insight_schema["required"]
    )

    assert (
        insight_schema["properties"]["uncertainty"]["type"]
        == "string"
    )

    assert (
        insight_schema["properties"]["uncertainty"]["minLength"]
        == 1
    )


def test_converted_function_schema_requires_llm_source():

    tool = convert_to_openai_tool(
        ProviderActivationAnalysis,
        strict=False,
    )

    schema = tool["function"]["parameters"]

    recommendation_schema = schema[
        "properties"
    ]["recommendations"]["items"]

    assert (
        "source"
        in recommendation_schema["required"]
    )

    assert (
        recommendation_schema["properties"]["source"]["const"]
        == "llm"
    )


def test_provider_schema_rejects_verified_insight(
    valid_insight,
):

    document = deepcopy(valid_insight)

    document["verified"] = True

    with pytest.raises(ValidationError):

        ProviderActivationInsight.model_validate(
            document
        )


def test_provider_schema_rejects_authorized_action(
    valid_recommendation,
):

    document = deepcopy(valid_recommendation)

    document["action_authorized"] = True

    with pytest.raises(ValidationError):

        ProviderActivationRecommendation.model_validate(
            document
        )
