"""
Tests for activation definition loading and validation.
"""

import json
from pathlib import Path

import pytest

from agents.customer_activation.activation_definition import (
    ActivationDefinitionError,
    calculate_required_milestone_weight,
    calculate_total_milestone_weight,
    get_milestone_by_id,
    get_optional_milestones,
    get_required_milestones,
    load_activation_definition,
    validate_activation_definition,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = (
    PROJECT_ROOT
    / "configs"
    / "customer_activation"
)


@pytest.fixture
def raw_definition():

    return {
        "activation_definition_id": "test_activation",
        "version": "1.0",
        "product_name": "Test Product",
        "target_days_to_activation": 14,
        "milestones": [
            {
                "milestone_id": "M001",
                "name": "Create dashboard",
                "required": True,
                "evidence_type": "product_event",
                "evidence_key": "dashboard_created",
                "weight": 2,
            },
            {
                "milestone_id": "M002",
                "name": "Invite team",
                "required": False,
                "evidence_type": "product_metric",
                "evidence_key": "team_members_invited",
                "weight": 1,
            },
        ],
    }


@pytest.fixture
def definition(raw_definition):

    return validate_activation_definition(
        raw_definition
    )


def test_validate_activation_definition(
    raw_definition,
):

    definition = validate_activation_definition(
        raw_definition
    )

    assert definition.product_name == "Test Product"

    assert len(definition.milestones) == 2


def test_load_valid_json(
    tmp_path,
    raw_definition,
):

    path = tmp_path / "activation.json"

    path.write_text(
        json.dumps(raw_definition),
        encoding="utf-8",
    )

    definition = load_activation_definition(path)

    assert (
        definition.activation_definition_id
        == "test_activation"
    )


def test_missing_file(tmp_path):

    path = tmp_path / "missing.json"

    with pytest.raises(
        ActivationDefinitionError,
        match="Unable to read",
    ):

        load_activation_definition(path)


def test_invalid_json(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_text(
        "{ invalid json }",
        encoding="utf-8",
    )

    with pytest.raises(
        ActivationDefinitionError,
        match="Invalid JSON",
    ):

        load_activation_definition(path)


def test_invalid_schema(
    tmp_path,
    raw_definition,
):

    raw_definition[
        "target_days_to_activation"
    ] = -10

    path = tmp_path / "invalid_schema.json"

    path.write_text(
        json.dumps(raw_definition),
        encoding="utf-8",
    )

    with pytest.raises(
        ActivationDefinitionError,
        match="validation failed",
    ):

        load_activation_definition(path)


def test_non_object_definition():

    with pytest.raises(
        ActivationDefinitionError
    ):

        validate_activation_definition([])


def test_required_milestones(definition):

    milestones = get_required_milestones(
        definition
    )

    assert len(milestones) == 1

    assert milestones[0].milestone_id == "M001"


def test_optional_milestones(definition):

    milestones = get_optional_milestones(
        definition
    )

    assert len(milestones) == 1

    assert milestones[0].milestone_id == "M002"


def test_get_milestone_by_id(definition):

    milestone = get_milestone_by_id(
        definition,
        "M001",
    )

    assert milestone is not None

    assert milestone.name == "Create dashboard"


def test_unknown_milestone_id(definition):

    milestone = get_milestone_by_id(
        definition,
        "UNKNOWN",
    )

    assert milestone is None


def test_total_milestone_weight(definition):

    assert calculate_total_milestone_weight(
        definition
    ) == 3


def test_required_milestone_weight(definition):

    assert calculate_required_milestone_weight(
        definition
    ) == 2


def test_analytics_configuration():

    definition = load_activation_definition(
        CONFIG_DIR / "analytics_activation_v1.json"
    )

    assert definition.product_category == "analytics"

    assert definition.target_days_to_activation == 14

    assert len(definition.milestones) == 4

    assert len(
        get_required_milestones(definition)
    ) == 3

    assert calculate_total_milestone_weight(
        definition
    ) == 7


def test_crm_configuration():

    definition = load_activation_definition(
        CONFIG_DIR / "crm_activation_v1.json"
    )

    assert definition.product_category == "crm"

    assert definition.target_days_to_activation == 21

    assert len(definition.milestones) == 4

    assert len(
        get_required_milestones(definition)
    ) == 3

    assert calculate_total_milestone_weight(
        definition
    ) == 6


def test_product_independent_configuration():

    analytics = load_activation_definition(
        CONFIG_DIR / "analytics_activation_v1.json"
    )

    crm = load_activation_definition(
        CONFIG_DIR / "crm_activation_v1.json"
    )

    assert type(analytics) is type(crm)

    assert (
        analytics.activation_definition_id
        != crm.activation_definition_id
    )

    assert (
        analytics.target_days_to_activation
        != crm.target_days_to_activation
    )