"""
Deterministic activation blocker detection.

Agent #5 - Customer Activation Agent V0.1.0

Identifies observed activation gaps, evidence quality
issues and reported dependencies.

An observed activation gap does not establish its
underlying cause.
"""

from collections import defaultdict

from agents.customer_activation.schemas import (
    ActivationBlocker,
    ActivationContext,
    ActivationDefinition,
    ActivationProgress,
    ActivationStatus,
    BlockerSeverity,
    MilestoneAssessment,
    MilestoneStatus,
    TimeToValueAssessment,
)

from agents.customer_activation.evidence_validator import (
    EvidenceValidationResult,
)

from agents.customer_activation.activation_status import (
    determine_activation_status,
)


class BlockerDetectionError(ValueError):
    """Inconsistent inputs for blocker detection."""


SEVERITY_ORDER = {
    BlockerSeverity.CRITICAL: 0,
    BlockerSeverity.HIGH: 1,
    BlockerSeverity.MEDIUM: 2,
    BlockerSeverity.LOW: 3,
    BlockerSeverity.UNASSESSED: 4,
}


def unique_strings(values: list[str]) -> list[str]:
    """
    Return unique, non-empty strings in sorted order.
    """

    return sorted({
        value.strip()
        for value in values
        if value.strip()
    })


def detect_activation_blockers(
    context: ActivationContext,
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
    activation_status: ActivationStatus,
    evidence_validation: EvidenceValidationResult,
) -> list[ActivationBlocker]:
    """
    Identify evidence-supported activation gaps,
    measurement limitations and reported issues.

    No external actions are authorised.
    """

    expected_status = determine_activation_status(
        definition,
        assessments,
        progress,
        time_to_value,
    )

    if activation_status != expected_status.status:

        raise BlockerDetectionError(
            "Activation status is inconsistent "
            "with assessment inputs."
        )

    if (
        context.activation_started_at
        != time_to_value.activation_started_at
    ):

        raise BlockerDetectionError(
            "Activation start timestamp is inconsistent "
            "with Time-to-Value assessment."
        )

    blockers: list[ActivationBlocker] = []

    activated = (
        activation_status
        == ActivationStatus.ACTIVATED
    )

    overdue = (
        time_to_value.target_exceeded is True
        and not activated
    )

    required = [
        item
        for item in assessments
        if item.required
    ]

    incomplete_required = [
        item
        for item in required
        if item.status != MilestoneStatus.MET
    ]

    ambiguous_ids = set(
        evidence_validation.ambiguous_milestone_ids
    )

    # --------------------------------------------------
    # 1. Required milestone gaps
    # --------------------------------------------------

    for assessment in required:

        if assessment.status == MilestoneStatus.NOT_MET:

            blockers.append(
                ActivationBlocker(
                    blocker_id=(
                        f"BLK-GAP-{assessment.milestone_id}"
                    ),
                    category="required_milestone_incomplete",
                    description=(
                        f"Required milestone "
                        f"'{assessment.milestone_name}' "
                        "does not satisfy its configured "
                        "activation threshold. The underlying "
                        "cause has not been established."
                    ),
                    severity=(
                        BlockerSeverity.HIGH
                        if overdue
                        else BlockerSeverity.MEDIUM
                    ),
                    related_milestone_ids=[
                        assessment.milestone_id
                    ],
                    evidence_ids=unique_strings(
                        assessment.evidence_ids
                    ),
                    verified=True,
                )
            )

        elif assessment.status == MilestoneStatus.UNKNOWN:

            # Conflicts are handled separately to avoid
            # duplicate findings for the same evidence gap.

            if assessment.milestone_id in ambiguous_ids:

                continue

            blockers.append(
                ActivationBlocker(
                    blocker_id=(
                        f"BLK-EVIDENCE-"
                        f"{assessment.milestone_id}"
                    ),
                    category="missing_milestone_evidence",
                    description=(
                        f"Required milestone "
                        f"'{assessment.milestone_name}' "
                        "cannot be assessed using eligible "
                        "evidence. Missing evidence does not "
                        "establish customer inactivity."
                    ),
                    severity=(
                        BlockerSeverity.HIGH
                        if overdue
                        else BlockerSeverity.MEDIUM
                    ),
                    related_milestone_ids=[
                        assessment.milestone_id
                    ],
                    evidence_ids=unique_strings(
                        assessment.evidence_ids
                    ),
                    verified=True,
                )
            )

    # --------------------------------------------------
    # 2. Conflicting evidence
    # --------------------------------------------------

    for assessment in required:

        if assessment.milestone_id not in ambiguous_ids:

            continue

        blockers.append(
            ActivationBlocker(
                blocker_id=(
                    f"BLK-CONFLICT-"
                    f"{assessment.milestone_id}"
                ),
                category="conflicting_evidence",
                description=(
                    f"Conflicting observations prevent "
                    f"reliable assessment of required "
                    f"milestone "
                    f"'{assessment.milestone_name}'. "
                    "The observations require reconciliation."
                ),
                severity=(
                    BlockerSeverity.HIGH
                    if overdue
                    else BlockerSeverity.MEDIUM
                ),
                related_milestone_ids=[
                    assessment.milestone_id
                ],
                evidence_ids=unique_strings(
                    assessment.evidence_ids
                ),
                verified=True,
            )
        )

    # --------------------------------------------------
    # 3. Activation target exceeded
    # --------------------------------------------------

    if overdue:

        blockers.append(
            ActivationBlocker(
                blocker_id="BLK-DELAY-001",
                category="activation_delay",
                description=(
                    "The configured activation target "
                    f"of "
                    f"{definition.target_days_to_activation} "
                    "days has been exceeded without "
                    "confirmed activation. Investigation "
                    "is required to distinguish activation "
                    "delays from evidence limitations."
                ),
                severity=BlockerSeverity.HIGH,
                related_milestone_ids=unique_strings([
                    item.milestone_id
                    for item in incomplete_required
                ]),
                evidence_ids=unique_strings([
                    evidence_id
                    for item in incomplete_required
                    for evidence_id in item.evidence_ids
                ]),
                verified=True,
            )
        )

    # --------------------------------------------------
    # 4. Missing activation start timestamp
    # --------------------------------------------------

    if context.activation_started_at is None:

        blockers.append(
            ActivationBlocker(
                blocker_id="BLK-TIME-001",
                category="missing_activation_start",
                description=(
                    "Activation start timestamp is "
                    "unavailable. Elapsed activation time, "
                    "observed Time-to-Value and target "
                    "performance cannot be established."
                ),
                severity=BlockerSeverity.MEDIUM,
                source_references=unique_strings(
                    context.source_references
                ),
                verified=True,
            )
        )

    # --------------------------------------------------
    # 5. Missing achievement timestamps
    # --------------------------------------------------

    for assessment in required:

        if (
            assessment.status == MilestoneStatus.MET
            and assessment.achieved_at is None
        ):

            blockers.append(
                ActivationBlocker(
                    blocker_id=(
                        f"BLK-TIMESTAMP-"
                        f"{assessment.milestone_id}"
                    ),
                    category="missing_achievement_timestamp",
                    description=(
                        f"Required milestone "
                        f"'{assessment.milestone_name}' "
                        "is MET, but its achievement "
                        "timestamp is unavailable. "
                        "Temporal assessment is limited."
                    ),
                    severity=BlockerSeverity.MEDIUM,
                    related_milestone_ids=[
                        assessment.milestone_id
                    ],
                    evidence_ids=unique_strings(
                        assessment.evidence_ids
                    ),
                    verified=True,
                )
            )

    # --------------------------------------------------
    # 6. Evidence quality issues
    # --------------------------------------------------

    rejection_groups = defaultdict(list)

    for rejection in evidence_validation.rejected_evidence:

        # Identical duplicate records are already handled
        # by the validator and do not independently
        # establish an activation blocker.

        if rejection.reason_code == "duplicate_record":

            continue

        rejection_groups[
            rejection.reason_code
        ].append(rejection)

    for reason_code in sorted(rejection_groups):

        rejections = rejection_groups[reason_code]

        affected_keys = {
            item.evidence_key
            for item in rejections
        }

        related_ids = unique_strings([
            milestone.milestone_id
            for milestone in definition.milestones
            if milestone.evidence_key in affected_keys
        ])

        affected_required_ids = {
            item.milestone_id
            for item in required
            if item.status == MilestoneStatus.UNKNOWN
        }.intersection(related_ids)

        high_priority = (
            reason_code in {
                "customer_mismatch",
                "conflicting_identifier",
            }
            or (
                overdue
                and bool(affected_required_ids)
            )
        )

        blockers.append(
            ActivationBlocker(
                blocker_id=(
                    f"BLK-QUALITY-{reason_code.upper()}"
                ),
                category="evidence_quality",
                description=(
                    f"{len(rejections)} evidence record(s) "
                    "were rejected by the evidence validator. "
                    f"Reason: {reason_code}. "
                    "Rejected records were excluded from "
                    "activation milestone calculations."
                ),
                severity=(
                    BlockerSeverity.HIGH
                    if high_priority
                    else BlockerSeverity.MEDIUM
                ),
                related_milestone_ids=related_ids,
                evidence_ids=unique_strings([
                    item.evidence_id
                    for item in rejections
                ]),
                verified=True,
            )
        )

    # --------------------------------------------------
    # 7. Reported onboarding issues
    # --------------------------------------------------

    for index, issue in enumerate(
        unique_strings(context.known_blockers),
        start=1,
    ):

        blockers.append(
            ActivationBlocker(
                blocker_id=f"BLK-UPSTREAM-{index:03}",
                category="reported_onboarding_issue",
                description=(
                    f"Reported upstream issue: {issue}. "
                    "Its current relevance and causal "
                    "impact on activation require "
                    "human verification."
                ),
                severity=BlockerSeverity.UNASSESSED,
                source_references=unique_strings(
                    context.source_references
                ),
                verified=False,
            )
        )

    # --------------------------------------------------
    # 8. Reported dependencies
    # --------------------------------------------------

    for index, dependency in enumerate(
        unique_strings(context.known_dependencies),
        start=1,
    ):

        blockers.append(
            ActivationBlocker(
                blocker_id=f"BLK-DEPENDENCY-{index:03}",
                category="reported_dependency",
                description=(
                    f"Reported dependency: {dependency}. "
                    "Whether this dependency prevents "
                    "activation has not been established."
                ),
                severity=BlockerSeverity.UNASSESSED,
                source_references=unique_strings(
                    context.source_references
                ),
                verified=False,
            )
        )

    # Sort by severity, then stable identifier.

    return sorted(
        blockers,
        key=lambda item: (
            SEVERITY_ORDER[item.severity],
            item.blocker_id,
        ),
    )
