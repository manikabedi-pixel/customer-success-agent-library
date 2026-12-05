"""
Activation definition loading and validation.

Agent #5 — Customer Activation Agent

Activation criteria are supplied through versioned JSON
configuration files rather than hardcoded into the agent.
"""

import json
from pathlib import Path

from pydantic import ValidationError

from agents.customer_activation.schemas import (
    ActivationDefinition,
    ActivationMilestone,
)


class ActivationDefinitionError(ValueError):
    """
    Raised when an activation definition cannot be
    loaded or validated.
    """


def load_activation_definition(
    file_path: str | Path,
) -> ActivationDefinition:
    """
    Load and validate an activation definition from JSON.

    Raises:
        ActivationDefinitionError:
            If the file cannot be read, contains invalid
            JSON, or violates the activation schema.
    """

    path = Path(file_path)

    try:
        raw_content = path.read_text(
            encoding="utf-8"
        )

    except (OSError, UnicodeError) as exc:

        raise ActivationDefinitionError(
            f"Unable to read activation definition: {path}"
        ) from exc

    try:
        raw_definition = json.loads(raw_content)

    except json.JSONDecodeError as exc:

        raise ActivationDefinitionError(
            f"Invalid JSON in activation definition: {path}"
        ) from exc

    return validate_activation_definition(
        raw_definition
    )


def validate_activation_definition(
    raw_definition: object,
) -> ActivationDefinition:
    """
    Validate raw activation configuration against the
    Pydantic activation definition schema.
    """

    try:
        return ActivationDefinition.model_validate(
            raw_definition
        )

    except ValidationError as exc:

        raise ActivationDefinitionError(
            f"Activation definition validation failed: {exc}"
        ) from exc


def get_required_milestones(
    definition: ActivationDefinition,
) -> list[ActivationMilestone]:
    """
    Return milestones required to establish activation.
    """

    return [
        milestone
        for milestone in definition.milestones
        if milestone.required
    ]


def get_optional_milestones(
    definition: ActivationDefinition,
) -> list[ActivationMilestone]:
    """
    Return milestones that contribute to progress but
    are not required to establish activation.
    """

    return [
        milestone
        for milestone in definition.milestones
        if not milestone.required
    ]


def get_milestone_by_id(
    definition: ActivationDefinition,
    milestone_id: str,
) -> ActivationMilestone | None:
    """
    Retrieve a milestone by its identifier.

    Returns None if the milestone does not exist.
    """

    for milestone in definition.milestones:

        if milestone.milestone_id == milestone_id:

            return milestone

    return None


def calculate_total_milestone_weight(
    definition: ActivationDefinition,
) -> float:
    """
    Calculate the combined weight of all milestones.
    """

    return sum(
        milestone.weight
        for milestone in definition.milestones
    )


def calculate_required_milestone_weight(
    definition: ActivationDefinition,
) -> float:
    """
    Calculate the combined weight of required milestones.
    """

    return sum(
        milestone.weight
        for milestone in get_required_milestones(
            definition
        )
    )