"""
Deterministic activation recommendation engine.

Agent #5 - Customer Activation Agent V0.1.0

Transforms activation findings into structured,
traceable recommendations for human review.

Recommendations do not authorise external actions.
"""

from dataclasses import dataclass

from agents.customer_activation.schemas import (
    ActivationBlocker,
    ActivationDefinition,
    ActivationProgress,
    ActivationRecommendation,
    ActivationStatus,
    BlockerSeverity,
    MilestoneAssessment,
    MilestoneStatus,
    RecommendationPriority,
    TimeToValueAssessment,
)

from agents.customer_activation.activation_status import (
    determine_activation_status,
)


class RecommendationEngineError(ValueError):
    """Invalid or inconsistent recommendation inputs."""


@dataclass(frozen=True)
class RecommendationTemplate:
    title: str
    description: str
    suggested_owner: str


PRIORITY_BY_SEVERITY = {
    BlockerSeverity.CRITICAL: RecommendationPriority.HIGH,
    BlockerSeverity.HIGH: RecommendationPriority.HIGH,
    BlockerSeverity.MEDIUM: RecommendationPriority.MEDIUM,
    BlockerSeverity.LOW: RecommendationPriority.LOW,
    BlockerSeverity.UNASSESSED: RecommendationPriority.MEDIUM,
}


PRIORITY_ORDER = {
    RecommendationPriority.HIGH: 0,
    RecommendationPriority.MEDIUM: 1,
    RecommendationPriority.LOW: 2,
}


BLOCKER_TEMPLATES = {
    "required_milestone_incomplete": RecommendationTemplate(
        title="Investigate incomplete required milestone",
        description=(
            "Review the milestone requirements with the "
            "customer-facing team. Establish the reason "
            "the configured threshold remains unmet and "
            "propose an appropriate completion plan."
        ),
        suggested_owner="Customer Success Manager",
    ),

    "missing_milestone_evidence": RecommendationTemplate(
        title="Obtain eligible milestone evidence",
        description=(
            "Review telemetry availability and obtain "
            "eligible observations for the required "
            "milestone. Do not infer customer inactivity "
            "from missing evidence."
        ),
        suggested_owner="Product Analytics",
    ),

    "conflicting_evidence": RecommendationTemplate(
        title="Reconcile conflicting product observations",
        description=(
            "Investigate contradictory observations, "
            "review their source records and reconcile "
            "the evidence before confirming milestone "
            "achievement."
        ),
        suggested_owner="Product Analytics",
    ),

    "activation_delay": RecommendationTemplate(
        title="Review activation recovery priorities",
        description=(
            "Review the remaining required milestones, "
            "evidence gaps and reported dependencies. "
            "Propose a recovery plan with appropriate "
            "owners and target dates for human approval."
        ),
        suggested_owner="Customer Success Manager",
    ),

    "missing_activation_start": RecommendationTemplate(
        title="Establish activation start timestamp",
        description=(
            "Confirm the activation start timestamp "
            "using an appropriate source. Do not "
            "substitute an unrelated sales or onboarding "
            "date without verification."
        ),
        suggested_owner="Onboarding Lead",
    ),

    "missing_achievement_timestamp": RecommendationTemplate(
        title="Establish milestone achievement timestamp",
        description=(
            "Review the supporting product observations "
            "and establish the milestone achievement "
            "timestamp where reliable evidence permits."
        ),
        suggested_owner="Product Analytics",
    ),

    "evidence_quality": RecommendationTemplate(
        title="Investigate rejected product evidence",
        description=(
            "Review the evidence rejection reason and "
            "resolve the underlying data quality issue "
            "before using the affected observations."
        ),
        suggested_owner="Data Engineering",
    ),

    "reported_onboarding_issue": RecommendationTemplate(
        title="Verify reported onboarding issue",
        description=(
            "Confirm whether the reported issue remains "
            "unresolved and whether it affects activation. "
            "Do not treat the issue as an established "
            "cause of activation failure."
        ),
        suggested_owner="Onboarding Lead",
    ),

    "reported_dependency": RecommendationTemplate(
        title="Verify reported activation dependency",
        description=(
            "Confirm the dependency scope, current "
            "status and relevance to required activation "
            "milestones before proposing remediation."
        ),
        suggested_owner="Implementation Lead",
    ),
}


EVIDENCE_QUALITY_TEMPLATES = {
    "customer_mismatch": RecommendationTemplate(
        title="Validate customer-to-telemetry mapping",
        description=(
            "Review customer identifiers and telemetry "
            "association rules. Confirm that observations "
            "belong to the assessed customer before "
            "including them in activation calculations."
        ),
        suggested_owner="Data Engineering",
    ),

    "unverified_evidence": RecommendationTemplate(
        title="Establish product evidence verification",
        description=(
            "Review the evidence verification process "
            "and establish whether the observations "
            "can be accepted. Do not simply change "
            "verification flags without supporting checks."
        ),
        suggested_owner="Product Analytics",
    ),

    "future_timestamp": RecommendationTemplate(
        title="Investigate future-dated observations",
        description=(
            "Review source timestamps, timezone handling "
            "and clock configuration. Obtain corrected "
            "observations from an appropriate source."
        ),
        suggested_owner="Data Engineering",
    ),

    "conflicting_identifier": RecommendationTemplate(
        title="Investigate conflicting evidence identifiers",
        description=(
            "Review evidence identifier generation and "
            "source records. Establish the correct "
            "record identity before reassessment."
        ),
        suggested_owner="Data Engineering",
    ),

    "evidence_type_mismatch": RecommendationTemplate(
        title="Review product evidence type mapping",
        description=(
            "Compare the supplied evidence type with "
            "the configured milestone requirements "
            "and verify the telemetry mapping."
        ),
        suggested_owner="Product Analytics",
    ),

    "unknown_evidence_key": RecommendationTemplate(
        title="Review product evidence key configuration",
        description=(
            "Confirm whether the supplied evidence key "
            "belongs to the configured activation "
            "definition. Review product event mapping "
            "before modifying the definition."
        ),
        suggested_owner="Product Analytics",
    ),

    "before_activation_start": RecommendationTemplate(
        title="Review activation evidence time window",
        description=(
            "Confirm the activation start timestamp "
            "and the relevance of historical observations "
            "before including them in the assessment."
        ),
        suggested_owner="Product Analytics",
    ),

    "invalid_confirmation_value": RecommendationTemplate(
        title="Validate manual confirmation values",
        description=(
            "Review the confirmation source and obtain "
            "a valid observation consistent with the "
            "configured binary confirmation contract."
        ),
        suggested_owner="Customer Success Manager",
    ),

    "invalid_event_count": RecommendationTemplate(
        title="Validate product event count values",
        description=(
            "Review event aggregation and numeric "
            "validation. Obtain valid event counts "
            "before repeating the assessment."
        ),
        suggested_owner="Data Engineering",
    ),
}


def unique_strings(values: list[str]) -> list[str]:
    """Return sorted, unique, non-empty strings."""

    return sorted({
        value.strip()
        for value in values
        if value.strip()
    })


def validate_recommendation_inputs(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
    activation_status: ActivationStatus,
    blockers: list[ActivationBlocker],
) -> None:
    """
    Validate assessment consistency and blocker references.
    """

    expected_status = determine_activation_status(
        definition,
        assessments,
        progress,
        time_to_value,
    )

    if activation_status != expected_status.status:

        raise RecommendationEngineError(
            "Activation status is inconsistent "
            "with assessment inputs."
        )

    blocker_ids = [
        item.blocker_id
        for item in blockers
    ]

    if len(blocker_ids) != len(set(blocker_ids)):

        raise RecommendationEngineError(
            "Duplicate blocker identifiers detected."
        )

    valid_milestone_ids = {
        item.milestone_id
        for item in definition.milestones
    }

    for blocker in blockers:

        unknown_ids = set(
            blocker.related_milestone_ids
        ) - valid_milestone_ids

        if unknown_ids:

            raise RecommendationEngineError(
                f"Blocker {blocker.blocker_id} references "
                f"unknown milestones: {sorted(unknown_ids)}"
            )


def get_recommendation_template(
    blocker: ActivationBlocker,
) -> RecommendationTemplate:
    """
    Select an appropriate recommendation template.

    Evidence quality templates use the rejection code
    encoded in the deterministic blocker identifier.
    """

    if blocker.category == "evidence_quality":

        prefix = "BLK-QUALITY-"

        if blocker.blocker_id.startswith(prefix):

            reason_code = blocker.blocker_id[
                len(prefix):
            ].lower()

            if reason_code in EVIDENCE_QUALITY_TEMPLATES:

                return EVIDENCE_QUALITY_TEMPLATES[
                    reason_code
                ]

    if blocker.category in BLOCKER_TEMPLATES:

        return BLOCKER_TEMPLATES[
            blocker.category
        ]

    return RecommendationTemplate(
        title="Review reported activation finding",
        description=(
            "Review the finding and its supporting "
            "information. Establish its relevance "
            "before proposing corrective action."
        ),
        suggested_owner="Customer Success Manager",
    )


def create_blocker_recommendation(
    blocker: ActivationBlocker,
    assessments: list[MilestoneAssessment],
) -> ActivationRecommendation:
    """
    Create a traceable recommendation from one blocker.
    """

    template = get_recommendation_template(
        blocker
    )

    milestone_names = unique_strings([
        item.milestone_name
        for item in assessments
        if item.milestone_id
        in blocker.related_milestone_ids
    ])

    description = template.description

    if milestone_names:

        description += (
            " Related milestones: "
            + "; ".join(milestone_names)
            + "."
        )

    rationale = blocker.description

    if not blocker.verified:

        rationale += (
            " This recommendation is for verification "
            "and investigation, not confirmed remediation."
        )

    return ActivationRecommendation(
        recommendation_id=(
            f"REC-{blocker.blocker_id}"
        ),
        title=template.title,
        description=description,
        rationale=rationale,
        priority=PRIORITY_BY_SEVERITY[
            blocker.severity
        ],
        related_blocker_ids=[
            blocker.blocker_id
        ],
        related_milestone_ids=unique_strings(
            blocker.related_milestone_ids
        ),
        evidence_ids=unique_strings(
            blocker.evidence_ids
        ),
        suggested_owner=template.suggested_owner,
        source="deterministic",
        requires_human_review=True,
        action_authorized=False,
    )


def create_activation_follow_up(
    assessments: list[MilestoneAssessment],
) -> ActivationRecommendation:
    """
    Recommend human review of the activation outcome.
    """

    required = [
        item
        for item in assessments
        if item.required
    ]

    return ActivationRecommendation(
        recommendation_id="REC-ACTIVATED-001",
        title="Review activation outcome and adoption priorities",
        description=(
            "Review the achieved activation milestones "
            "with the customer-facing team. Confirm "
            "their relevance to customer objectives "
            "and propose subsequent adoption priorities."
        ),
        rationale=(
            "All required activation milestones "
            "satisfy their configured criteria. "
            "Activation does not independently "
            "establish sustained adoption or full "
            "business value."
        ),
        priority=RecommendationPriority.LOW,
        related_milestone_ids=unique_strings([
            item.milestone_id
            for item in required
        ]),
        evidence_ids=unique_strings([
            evidence_id
            for item in required
            for evidence_id in item.evidence_ids
        ]),
        suggested_owner="Customer Success Manager",
        source="deterministic",
        requires_human_review=True,
        action_authorized=False,
    )


def create_late_activation_review(
    assessments: list[MilestoneAssessment],
    time_to_value: TimeToValueAssessment,
) -> ActivationRecommendation:
    """
    Recommend retrospective review of late activation.
    """

    required = [
        item
        for item in assessments
        if item.required
    ]

    return ActivationRecommendation(
        recommendation_id="REC-ACTIVATED-LATE-001",
        title="Review historical activation delays",
        description=(
            "Review the activation timeline and "
            "investigate factors that may have "
            "contributed to the missed target. "
            "Identify potential improvements to "
            "future onboarding and activation plans."
        ),
        rationale=(
            "Observed activation exceeded the "
            f"configured target of "
            f"{time_to_value.target_days_to_activation} "
            "days. The customer is now activated, "
            "and the underlying causes of the "
            "historical delay are not established."
        ),
        priority=RecommendationPriority.MEDIUM,
        related_milestone_ids=unique_strings([
            item.milestone_id
            for item in required
        ]),
        evidence_ids=unique_strings([
            evidence_id
            for item in required
            for evidence_id in item.evidence_ids
        ]),
        suggested_owner="Onboarding Lead",
        source="deterministic",
        requires_human_review=True,
        action_authorized=False,
    )


def create_optional_adoption_review(
    assessment: MilestoneAssessment,
) -> ActivationRecommendation:
    """
    Review an incomplete or unknown optional milestone.
    """

    if assessment.status == MilestoneStatus.UNKNOWN:

        description = (
            f"Establish whether optional milestone "
            f"'{assessment.milestone_name}' has been "
            "achieved and whether it is relevant to "
            "the customer's adoption objectives."
        )

        rationale = (
            "The optional milestone outcome is "
            "unknown. Missing evidence does not "
            "establish that the activity is incomplete."
        )

    else:

        description = (
            f"Review whether completing optional "
            f"milestone '{assessment.milestone_name}' "
            "would support the customer's adoption "
            "objectives."
        )

        rationale = (
            "The optional milestone does not satisfy "
            "its configured threshold, but it is "
            "not required for activation."
        )

    return ActivationRecommendation(
        recommendation_id=(
            f"REC-OPTIONAL-{assessment.milestone_id}"
        ),
        title="Evaluate optional adoption opportunity",
        description=description,
        rationale=rationale,
        priority=RecommendationPriority.LOW,
        related_milestone_ids=[
            assessment.milestone_id
        ],
        evidence_ids=unique_strings(
            assessment.evidence_ids
        ),
        suggested_owner="Customer Success Manager",
        source="deterministic",
        requires_human_review=True,
        action_authorized=False,
    )


def generate_activation_recommendations(
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    progress: ActivationProgress,
    time_to_value: TimeToValueAssessment,
    activation_status: ActivationStatus,
    blockers: list[ActivationBlocker],
) -> list[ActivationRecommendation]:
    """
    Generate deterministic activation recommendations.

    All recommendations require human review.
    No external actions are authorised.
    """

    validate_recommendation_inputs(
        definition,
        assessments,
        progress,
        time_to_value,
        activation_status,
        blockers,
    )

    recommendations = [
        create_blocker_recommendation(
            blocker,
            assessments,
        )
        for blocker in blockers
    ]

    if activation_status == ActivationStatus.ACTIVATED:

        recommendations.append(
            create_activation_follow_up(
                assessments
            )
        )

        if time_to_value.target_exceeded is True:

            recommendations.append(
                create_late_activation_review(
                    assessments,
                    time_to_value,
                )
            )

        for assessment in assessments:

            if (
                not assessment.required
                and assessment.status != MilestoneStatus.MET
            ):

                recommendations.append(
                    create_optional_adoption_review(
                        assessment
                    )
                )

    recommendation_ids = [
        item.recommendation_id
        for item in recommendations
    ]

    if len(recommendation_ids) != len(
        set(recommendation_ids)
    ):

        raise RecommendationEngineError(
            "Duplicate recommendation identifiers generated."
        )

    return sorted(
        recommendations,
        key=lambda item: (
            PRIORITY_ORDER[item.priority],
            item.recommendation_id,
        ),
    )
