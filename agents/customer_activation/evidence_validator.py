"""
Deterministic product usage evidence validation.

Agent #5 — Customer Activation Agent V0.1.0

Validation establishes eligibility for assessment.
It does not independently authenticate evidence.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime

from agents.customer_activation.schemas import (
    ActivationContext,
    ActivationDefinition,
    ProductUsageEvidence,
    EvidenceType,
)


class EvidenceValidationError(ValueError):
    """Invalid evidence validation parameters."""


@dataclass
class EvidenceRejection:
    """Evidence excluded from milestone assessment."""

    evidence_id: str
    evidence_key: str
    reason_code: str
    description: str


@dataclass
class EvidenceConflict:
    """Contradictory observations requiring review."""

    evidence_key: str
    evidence_type: EvidenceType
    observed_at: datetime
    evidence_ids: list[str]
    observed_values: list[float]
    requires_human_review: bool = True


@dataclass
class EvidenceValidationResult:
    """Structured evidence validation result."""

    total_received: int = 0

    accepted_evidence: list[ProductUsageEvidence] = field(
        default_factory=list
    )

    rejected_evidence: list[EvidenceRejection] = field(
        default_factory=list
    )

    conflicts: list[EvidenceConflict] = field(
        default_factory=list
    )

    duplicate_evidence_ids: list[str] = field(
        default_factory=list
    )

    ambiguous_milestone_ids: list[str] = field(
        default_factory=list
    )

    warnings: list[str] = field(
        default_factory=list
    )

    @property
    def accepted_count(self) -> int:

        return len(self.accepted_evidence)

    @property
    def rejected_count(self) -> int:

        return len(self.rejected_evidence)

    @property
    def conflict_count(self) -> int:

        return len(self.conflicts)


def validate_assessment_window(
    context: ActivationContext,
    assessed_at: datetime,
) -> None:
    """
    Validate assessment chronology.
    """

    if (
        assessed_at.tzinfo is None
        or assessed_at.utcoffset() is None
    ):

        raise EvidenceValidationError(
            "Assessment timestamp must be timezone-aware."
        )

    if (
        context.activation_started_at is not None
        and context.activation_started_at > assessed_at
    ):

        raise EvidenceValidationError(
            "Activation start occurs after assessment."
        )


def reject(
    evidence: ProductUsageEvidence,
    reason_code: str,
    description: str,
) -> EvidenceRejection:

    return EvidenceRejection(
        evidence_id=evidence.evidence_id,
        evidence_key=evidence.evidence_key,
        reason_code=reason_code,
        description=description,
    )


def validate_single_evidence(
    evidence: ProductUsageEvidence,
    context: ActivationContext,
    definition: ActivationDefinition,
    assessed_at: datetime,
) -> EvidenceRejection | None:
    """
    Validate an individual evidence observation.
    """

    if evidence.deal_id != context.deal_id:

        return reject(
            evidence,
            "customer_mismatch",
            "Evidence belongs to another customer.",
        )

    if evidence.verified is not True:

        return reject(
            evidence,
            "unverified_evidence",
            "Evidence is not marked verified.",
        )

    if evidence.observed_at > assessed_at:

        return reject(
            evidence,
            "future_timestamp",
            "Observation occurs after assessment.",
        )

    if (
        context.activation_started_at is not None
        and evidence.observed_at
        < context.activation_started_at
    ):

        return reject(
            evidence,
            "before_activation_start",
            "Observation precedes activation start.",
        )

    matching_milestones = [
        milestone
        for milestone in definition.milestones
        if milestone.evidence_key
        == evidence.evidence_key
    ]

    if not matching_milestones:

        return reject(
            evidence,
            "unknown_evidence_key",
            "Evidence key does not match the "
            "activation definition.",
        )

    if not any(
        milestone.evidence_type
        == evidence.evidence_type
        for milestone in matching_milestones
    ):

        return reject(
            evidence,
            "evidence_type_mismatch",
            "Evidence type does not match the "
            "configured milestone.",
        )

    if (
        evidence.evidence_type
        == EvidenceType.MANUAL_CONFIRMATION
        and evidence.value not in {0, 1}
    ):

        return reject(
            evidence,
            "invalid_confirmation_value",
            "Manual confirmation must be zero or one.",
        )

    if (
        evidence.evidence_type
        == EvidenceType.PRODUCT_EVENT
        and (
            evidence.value < 0
            or not evidence.value.is_integer()
        )
    ):

        return reject(
            evidence,
            "invalid_event_count",
            "Product event count must be a "
            "nonnegative integer.",
        )

    return None


def resolve_duplicate_identifiers(
    evidence_items: list[ProductUsageEvidence],
    result: EvidenceValidationResult,
) -> list[ProductUsageEvidence]:
    """
    Deduplicate identical records.

    Reject every record sharing an identifier when
    their contents differ.
    """

    grouped = defaultdict(list)

    for item in evidence_items:

        grouped[item.evidence_id].append(item)

    unique_evidence = []

    for evidence_id, items in grouped.items():

        if len(items) == 1:

            unique_evidence.append(items[0])

            continue

        result.duplicate_evidence_ids.append(
            evidence_id
        )

        first = items[0]

        identical = all(
            item.model_dump() == first.model_dump()
            for item in items
        )

        if identical:

            unique_evidence.append(first)

            for item in items[1:]:

                result.rejected_evidence.append(
                    reject(
                        item,
                        "duplicate_record",
                        "Identical evidence record "
                        "has already been received.",
                    )
                )

        else:

            for item in items:

                result.rejected_evidence.append(
                    reject(
                        item,
                        "conflicting_identifier",
                        "Evidence identifier is shared "
                        "by nonidentical records.",
                    )
                )

            result.warnings.append(
                f"Conflicting records share evidence "
                f"identifier {evidence_id}."
            )

    return unique_evidence


def detect_conflicts(
    evidence_items: list[ProductUsageEvidence],
    definition: ActivationDefinition,
    result: EvidenceValidationResult,
) -> list[ProductUsageEvidence]:
    """
    Detect contradictory values for the same evidence
    key, type and observation timestamp.

    Conflicting milestones remain ambiguous.
    """

    grouped = defaultdict(list)

    for item in evidence_items:

        key = (
            item.evidence_key,
            item.evidence_type,
            item.observed_at,
        )

        grouped[key].append(item)

    conflicting_ids = set()

    for key, items in grouped.items():

        values = {
            item.value
            for item in items
        }

        if len(values) <= 1:
            continue

        evidence_key, evidence_type, observed_at = key

        evidence_ids = [
            item.evidence_id
            for item in items
        ]

        result.conflicts.append(
            EvidenceConflict(
                evidence_key=evidence_key,
                evidence_type=evidence_type,
                observed_at=observed_at,
                evidence_ids=evidence_ids,
                observed_values=sorted(values),
            )
        )

        conflicting_ids.update(evidence_ids)

        for milestone in definition.milestones:

            if (
                milestone.evidence_key == evidence_key
                and milestone.evidence_type
                == evidence_type
            ):

                if (
                    milestone.milestone_id
                    not in result.ambiguous_milestone_ids
                ):

                    result.ambiguous_milestone_ids.append(
                        milestone.milestone_id
                    )

        result.warnings.append(
            f"Conflicting observations detected "
            f"for {evidence_key}. Human review required."
        )

    return [
        item
        for item in evidence_items
        if item.evidence_id not in conflicting_ids
    ]


def validate_evidence(
    evidence_items: list[ProductUsageEvidence],
    context: ActivationContext,
    definition: ActivationDefinition,
    assessed_at: datetime,
) -> EvidenceValidationResult:
    """
    Validate evidence eligibility for activation assessment.
    """

    validate_assessment_window(
        context,
        assessed_at,
    )

    result = EvidenceValidationResult(
        total_received=len(evidence_items)
    )

    if context.activation_started_at is None:

        result.warnings.append(
            "Activation start is unknown. Lower "
            "temporal boundary cannot be validated."
        )

    eligible = []

    for item in evidence_items:

        rejection = validate_single_evidence(
            item,
            context,
            definition,
            assessed_at,
        )

        if rejection is not None:

            result.rejected_evidence.append(
                rejection
            )

        else:

            eligible.append(item)

    unique_evidence = resolve_duplicate_identifiers(
        eligible,
        result,
    )

    result.accepted_evidence = detect_conflicts(
        unique_evidence,
        definition,
        result,
    )

    if not result.accepted_evidence:

        result.warnings.append(
            "No eligible product usage evidence "
            "is available for assessment."
        )

    return result
