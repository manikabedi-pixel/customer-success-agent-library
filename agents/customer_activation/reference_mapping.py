"""
Controlled reference alias mapping.

Agent #5 - Customer Activation Agent V0.1.0

Original identifiers remain local.

Only generated aliases are intended for inclusion
in the restricted model-facing payload.
"""

from dataclasses import dataclass, field

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
)

from agents.customer_activation.ai_validation import (
    get_allowed_references,
)


class ReferenceMappingError(ValueError):
    """Invalid or unknown advisory reference."""


REFERENCE_PREFIXES = {
    "milestone_ids": "MIL",
    "evidence_ids": "EVD",
    "blocker_ids": "BLK",
    "deterministic_recommendation_ids": "REC",
}


@dataclass
class ReferenceMapping:

    original_to_alias: dict[str, dict[str, str]] = field(
        default_factory=dict,
        repr=False,
    )

    alias_to_original: dict[str, dict[str, str]] = field(
        default_factory=dict,
        repr=False,
    )

    def encode(
        self,
        category: str,
        original: str,
    ) -> str:

        try:

            return self.original_to_alias[
                category
            ][original]

        except KeyError:

            raise ReferenceMappingError(
                "Unknown local reference."
            ) from None

    def decode(
        self,
        category: str,
        alias: str,
    ) -> str:

        try:

            return self.alias_to_original[
                category
            ][alias]

        except KeyError:

            raise ReferenceMappingError(
                "Unknown outbound reference alias."
            ) from None

    def encode_many(
        self,
        category: str,
        originals: list[str],
    ) -> list[str]:

        return [
            self.encode(category, original)
            for original in originals
        ]

    def decode_many(
        self,
        category: str,
        aliases: list[str],
    ) -> list[str]:

        return [
            self.decode(category, alias)
            for alias in aliases
        ]

    def outbound_catalogue(self) -> dict:

        catalogue = {
            category: sorted(
                self.alias_to_original.get(
                    category,
                    {},
                )
            )
            for category in REFERENCE_PREFIXES
        }

        catalogue["source_references"] = []

        return catalogue


def build_reference_mapping(
    grounded_context: dict,
) -> ReferenceMapping:
    """
    Generate aliases from the existing grounded
    reference catalogue.

    Original source references are never mapped.
    """

    allowed = get_allowed_references(
        grounded_context
    )

    mapping = ReferenceMapping()

    for category, prefix in REFERENCE_PREFIXES.items():

        originals = sorted(
            allowed[category]
        )

        forward = {
            original: f"{prefix}-{index:03d}"
            for index, original in enumerate(
                originals,
                start=1,
            )
        }

        reverse = {
            alias: original
            for original, alias in forward.items()
        }

        mapping.original_to_alias[
            category
        ] = forward

        mapping.alias_to_original[
            category
        ] = reverse

    return mapping


def resolve_analysis_references(
    analysis: AIActivationAnalysis,
    mapping: ReferenceMapping,
) -> AIActivationAnalysis:
    """
    Resolve structured AI aliases to original
    local assessment references.

    Unknown aliases cause the entire analysis
    to be rejected by the calling workflow.

    Natural-language fields are not rewritten.
    """

    document = analysis.model_dump()

    for insight in document["insights"]:

        if insight["source_references"]:

            raise ReferenceMappingError(
                "Source references are not permitted "
                "in restricted advisory output."
            )

        insight["evidence_ids"] = (
            mapping.decode_many(
                "evidence_ids",
                insight["evidence_ids"],
            )
        )

    for recommendation in document["recommendations"]:

        recommendation["evidence_ids"] = (
            mapping.decode_many(
                "evidence_ids",
                recommendation["evidence_ids"],
            )
        )

        recommendation["related_milestone_ids"] = (
            mapping.decode_many(
                "milestone_ids",
                recommendation["related_milestone_ids"],
            )
        )

        recommendation["related_blocker_ids"] = (
            mapping.decode_many(
                "blocker_ids",
                recommendation["related_blocker_ids"],
            )
        )

    return AIActivationAnalysis.model_validate(
        document
    )
