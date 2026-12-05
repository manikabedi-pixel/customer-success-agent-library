"""
Automated workflow input tests.

Agent #5 - Customer Activation Agent V0.1.0
"""

import json

from pathlib import Path

import pytest

from agents.customer_activation.workflow_inputs import (
    InputMode,
    WorkflowInputError,
    load_synthetic_workflow_inputs,
    load_operational_workflow_inputs,
    load_product_usage_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

FIXTURE_DIR = (
    PROJECT_ROOT
    / "tests/customer_activation/fixtures"
)

DEFINITION_FILE = (
    PROJECT_ROOT
    / "configs/customer_activation/analytics_activation_v1.json"
)


SCENARIOS = [
    ("fully_activated", 4),
    ("partially_activated", 4),
    ("delayed_activation", 4),
    ("not_started", 4),
    ("missing_evidence", 0),
    ("unverified_evidence", 4),
    ("incorrect_customer", 4),
    ("future_dated_evidence", 4),
    ("conflicting_evidence", 5),
    ("optional_milestone_incomplete", 4),
]


@pytest.fixture
def scenario_document():

    return json.loads(
        (
            FIXTURE_DIR
            / "delayed_activation.json"
        ).read_text(encoding="utf-8")
    )


def write_document(path, document):

    path.write_text(
        json.dumps(document),
        encoding="utf-8",
    )

    return path


@pytest.mark.parametrize(
    "scenario,expected_count",
    SCENARIOS,
)
def test_load_synthetic_scenario(
    scenario,
    expected_count,
):

    inputs = load_synthetic_workflow_inputs(
        FIXTURE_DIR / f"{scenario}.json",
        DEFINITION_FILE,
    )

    assert inputs.input_mode == InputMode.SYNTHETIC

    assert len(inputs.evidence) == expected_count

    assert inputs.assessed_at.utcoffset() is not None

    assert inputs.execution_id

    assert (
        "expected_activation_status"
        not in inputs.model_dump()
    )


def test_missing_evidence_file(tmp_path):

    with pytest.raises(WorkflowInputError):

        load_product_usage_evidence(
            tmp_path / "missing.json"
        )


def test_malformed_json(tmp_path):

    path = tmp_path / "malformed.json"

    path.write_text(
        "{invalid json",
        encoding="utf-8",
    )

    with pytest.raises(WorkflowInputError):

        load_product_usage_evidence(path)


def test_invalid_evidence_collection(tmp_path):

    path = write_document(
        tmp_path / "evidence.json",
        {"evidence": []},
    )

    with pytest.raises(WorkflowInputError):

        load_product_usage_evidence(path)


def test_invalid_evidence_record(tmp_path):

    path = write_document(
        tmp_path / "evidence.json",
        [{"unexpected": "value"}],
    )

    with pytest.raises(WorkflowInputError):

        load_product_usage_evidence(path)


def test_missing_synthetic_marker(
    tmp_path,
    scenario_document,
):

    scenario_document.pop("synthetic", None)

    path = write_document(
        tmp_path / "scenario.json",
        scenario_document,
    )

    with pytest.raises(WorkflowInputError):

        load_synthetic_workflow_inputs(
            path,
            DEFINITION_FILE,
        )


def test_definition_mismatch(
    tmp_path,
    scenario_document,
):

    scenario_document[
        "activation_definition_id"
    ] = "unknown_definition"

    path = write_document(
        tmp_path / "scenario.json",
        scenario_document,
    )

    with pytest.raises(WorkflowInputError):

        load_synthetic_workflow_inputs(
            path,
            DEFINITION_FILE,
        )


def test_definition_version_mismatch(
    tmp_path,
    scenario_document,
):

    scenario_document[
        "activation_definition_version"
    ] = "999"

    path = write_document(
        tmp_path / "scenario.json",
        scenario_document,
    )

    with pytest.raises(WorkflowInputError):

        load_synthetic_workflow_inputs(
            path,
            DEFINITION_FILE,
        )


def test_invalid_assessment_timestamp(
    tmp_path,
    scenario_document,
):

    scenario_document[
        "assessed_at"
    ] = "invalid-timestamp"

    path = write_document(
        tmp_path / "scenario.json",
        scenario_document,
    )

    with pytest.raises(WorkflowInputError):

        load_synthetic_workflow_inputs(
            path,
            DEFINITION_FILE,
        )


def test_expected_outcome_isolation(
    tmp_path,
    scenario_document,
):

    original = load_synthetic_workflow_inputs(
        FIXTURE_DIR / "delayed_activation.json",
        DEFINITION_FILE,
    )

    scenario_document[
        "expected_activation_status"
    ] = "activated"

    path = write_document(
        tmp_path / "modified.json",
        scenario_document,
    )

    modified = load_synthetic_workflow_inputs(
        path,
        DEFINITION_FILE,
    )

    assert original.model_dump(
        exclude={"execution_id"}
    ) == modified.model_dump(
        exclude={"execution_id"}
    )


def test_operational_inputs_without_upstream_sources(
    tmp_path,
):

    evidence_file = write_document(
        tmp_path / "evidence.json",
        [],
    )

    inputs = load_operational_workflow_inputs(
        deal_id="synthetic-test-deal",
        definition_file=DEFINITION_FILE,
        evidence_file=evidence_file,
        upstream_output_dir=tmp_path / "upstream",
    )

    assert inputs.input_mode == InputMode.OPERATIONAL

    assert inputs.context.deal_id == "synthetic-test-deal"

    assert inputs.evidence == []

    assert inputs.context.activation_started_at is None

    assert inputs.context.onboarding_completed_at is None

    assert inputs.source_warnings
