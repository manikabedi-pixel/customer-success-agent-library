"""
Deterministic Time-to-Value assessment.

Agent #5 - Customer Activation Agent V0.1.0

Observed activation is used as a proxy for Time-to-Value.
Actual business value may require additional confirmation.
"""

from datetime import datetime, timezone

from agents.customer_activation.schemas import (
    ActivationContext,
    ActivationDefinition,
    MilestoneAssessment,
    MilestoneStatus,
    TimeToValueAssessment,
)

from agents.customer_activation.activation_progress import (
    validate_assessment_consistency,
)


SECONDS_PER_DAY = 86400


class TimeToValueError(ValueError):
    """Invalid temporal information for activation assessment."""


def validate_timestamp(
    timestamp: datetime,
    field_name: str,
) -> None:
    """
    Require timezone-aware timestamps.
    """

    if (
        timestamp.tzinfo is None
        or timestamp.utcoffset() is None
    ):

        raise TimeToValueError(
            f"{field_name} must be timezone-aware."
        )


def calculate_duration_days(
    started_at: datetime,
    ended_at: datetime,
) -> float:
    """
    Calculate elapsed days using UTC timestamps.

    Fractional days are preserved for target comparison.
    """

    validate_timestamp(
        started_at,
        "Start timestamp",
    )

    validate_timestamp(
        ended_at,
        "End timestamp",
    )

    start_utc = started_at.astimezone(
        timezone.utc
    )

    end_utc = ended_at.astimezone(
        timezone.utc
    )

    if end_utc < start_utc:

        raise TimeToValueError(
            "End timestamp cannot precede start timestamp."
        )

    duration = end_utc - start_utc

    return (
        duration.total_seconds()
        / SECONDS_PER_DAY
    )


def validate_milestone_timestamps(
    assessments: list[MilestoneAssessment],
    activation_started_at: datetime | None,
    assessed_at: datetime,
) -> None:
    """
    Validate milestone achievement timestamps against
    the known activation assessment window.
    """

    validate_timestamp(
        assessed_at,
        "Assessment timestamp",
    )

    if activation_started_at is not None:

        calculate_duration_days(
            activation_started_at,
            assessed_at,
        )

    for assessment in assessments:

        achieved_at = assessment.achieved_at

        if achieved_at is None:

            continue

        validate_timestamp(
            achieved_at,
            f"Milestone {assessment.milestone_id}",
        )

        if assessment.status != MilestoneStatus.MET:

            raise TimeToValueError(
                f"Non-MET milestone has an achievement "
                f"timestamp: {assessment.milestone_id}"
            )

        if (
            achieved_at.astimezone(timezone.utc)
            > assessed_at.astimezone(timezone.utc)
        ):

            raise TimeToValueError(
                f"Milestone achievement occurs after "
                f"assessment: {assessment.milestone_id}"
            )

        if activation_started_at is not None:

            if (
                achieved_at.astimezone(timezone.utc)
                < activation_started_at.astimezone(
                    timezone.utc
                )
            ):

                raise TimeToValueError(
                    f"Milestone achievement precedes "
                    f"activation start: "
                    f"{assessment.milestone_id}"
                )


def get_observed_activation_timestamp(
    assessments: list[MilestoneAssessment],
) -> datetime | None:
    """
    Return the latest required milestone achievement
    timestamp when all required milestones are MET.

    Optional milestones do not determine activation time.
    """

    required = [
        item
        for item in assessments
        if item.required
    ]

    if not required:

        return None

    if any(
        item.status != MilestoneStatus.MET
        for item in required
    ):

        return None

    if any(
        item.achieved_at is None
        for item in required
    ):

        return None

    timestamps = [
        item.achieved_at
        for item in required
        if item.achieved_at is not None
    ]

    return max(
        timestamps,
        key=lambda value: value.astimezone(
            timezone.utc
        ),
    )


def assess_time_to_value(
    context: ActivationContext,
    definition: ActivationDefinition,
    assessments: list[MilestoneAssessment],
    assessed_at: datetime,
) -> TimeToValueAssessment:
    """
    Calculate elapsed activation time, observed
    Time-to-Value and target assessment.
    """

    validate_assessment_consistency(
        definition,
        assessments,
    )

    started_at = context.activation_started_at

    target_days = definition.target_days_to_activation

    validate_milestone_timestamps(
        assessments,
        started_at,
        assessed_at,
    )

    common_fields = {
        "activation_started_at": started_at,
        "assessed_at": assessed_at,
        "target_days_to_activation": target_days,
    }

    if started_at is None:

        return TimeToValueAssessment(
            **common_fields,
            rationale=(
                "Activation start timestamp is unknown. "
                "Elapsed time, observed Time-to-Value "
                "and target performance cannot be "
                "established."
            ),
        )

    elapsed_days = calculate_duration_days(
        started_at,
        assessed_at,
    )

    required = [
        item
        for item in assessments
        if item.required
    ]

    all_required_met = (
        bool(required)
        and all(
            item.status == MilestoneStatus.MET
            for item in required
        )
    )

    activated_at = get_observed_activation_timestamp(
        assessments
    )

    if all_required_met:

        if activated_at is None:

            return TimeToValueAssessment(
                **common_fields,
                elapsed_days=round(
                    elapsed_days,
                    2,
                ),
                rationale=(
                    "All required milestones are MET, "
                    "but achievement timestamps are "
                    "incomplete. Observed Time-to-Value "
                    "and target performance cannot "
                    "be established."
                ),
            )

        actual_days = calculate_duration_days(
            started_at,
            activated_at,
        )

        target_exceeded = actual_days > target_days

        return TimeToValueAssessment(
            **common_fields,
            activated_at=activated_at,
            elapsed_days=round(
                elapsed_days,
                2,
            ),
            actual_time_to_value_days=round(
                actual_days,
                2,
            ),
            target_exceeded=target_exceeded,
            rationale=(
                "All required activation milestones "
                "are MET. Observed Time-to-Value is "
                "calculated from activation start to "
                "the latest required milestone "
                "achievement timestamp. This is an "
                "evidence-based activation proxy, "
                "not independent proof of first "
                "business value."
            ),
        )

    target_exceeded = elapsed_days > target_days

    return TimeToValueAssessment(
        **common_fields,
        elapsed_days=round(
            elapsed_days,
            2,
        ),
        target_exceeded=target_exceeded,
        rationale=(
            "Activation has not been confirmed because "
            "one or more required milestones are "
            "NOT_MET or UNKNOWN. Observed Time-to-Value "
            "remains unknown. Target assessment is "
            "based on elapsed time without confirmed "
            "activation."
        ),
    )
