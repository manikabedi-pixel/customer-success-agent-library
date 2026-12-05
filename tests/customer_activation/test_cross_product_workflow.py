"""
Cross-product activation workflow tests.

Verifies that the same activation engine supports
different product-specific activation definitions.
"""

from pathlib import Path

import pytest

from agents.customer_activation.workflow_inputs import (
    load_synthetic_workflow_inputs,
)

from agents.customer_activation.workflow import (
    run_activation_workflow,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

FIXTURE_DIR = (
    PROJECT_ROOT
    / "tests/customer_activation/fixtures/crm"
)

DEFINITION_FILE = (
    PROJECT_ROOT
    / "configs/customer_activation/crm_activation_v1.json"
)


@pytest.mark.parametrize(
    "scenario,status,completion,coverage,ttv",
    [
        (
            "crm_fully_activated",
            "activated",
            100.0,
            100.0,
            6.0,
        ),
        (
            "crm_partially_activated",
            "in_progress",
            33.33,
            100.0,
            None,
        ),
        (
            "crm_delayed_activation",
            "at_risk",
            33.33,
            100.0,
            None,
        ),
        (
            "crm_not_started",
            "not_started",
            0.0,
            100.0,
            None,
        ),
        (
            "crm_missing_evidence",
            "not_assessable",
            0.0,
            0.0,
            None,
        ),
        (
            "crm_optional_incomplete",
            "activated",
            83.33,
            100.0,
            6.0,
        ),
    ],
)
def test_crm_activation_workflow(
    scenario,
    status,
    completion,
    coverage,
    ttv,
):

    inputs = load_synthetic_workflow_inputs(
        FIXTURE_DIR / f"{scenario}.json",
        DEFINITION_FILE,
    )

    report = run_activation_workflow(inputs)

    assert report.activation_status.value == status

    assert (
        report.activation_definition_id
        == "crm_activation"
    )

    assert (
        report.progress.completion_percentage
        == completion
    )

    assert (
        report.progress.evidence_coverage_percentage
        == coverage
    )

    assert (
        report.time_to_value.actual_time_to_value_days
        == ttv
    )

    assert (
        report.time_to_value.target_days_to_activation
        == 21
    )

    assert report.requires_human_review

    assert not report.action_authorized

    assert report.ai_analysis is None


def test_crm_optional_milestone_does_not_delay_activation():

    fully_activated = run_activation_workflow(
        load_synthetic_workflow_inputs(
            FIXTURE_DIR / "crm_fully_activated.json",
            DEFINITION_FILE,
        )
    )

    optional_incomplete = run_activation_workflow(
        load_synthetic_workflow_inputs(
            FIXTURE_DIR / "crm_optional_incomplete.json",
            DEFINITION_FILE,
        )
    )

    assert (
        fully_activated.activation_status
        == optional_incomplete.activation_status
    )

    assert (
        fully_activated.time_to_value.activated_at
        == optional_incomplete.time_to_value.activated_at
    )

    assert (
        fully_activated.progress.completion_percentage
        > optional_incomplete.progress.completion_percentage
    )


def test_crm_overdue_activation():

    report = run_activation_workflow(
        load_synthetic_workflow_inputs(
            FIXTURE_DIR / "crm_delayed_activation.json",
            DEFINITION_FILE,
        )
    )

    assert report.activation_status.value == "at_risk"

    assert report.time_to_value.elapsed_days == 30.0

    assert report.time_to_value.target_exceeded is True

    assert report.time_to_value.actual_time_to_value_days is None

    assert any(
        blocker.category == "activation_delay"
        for blocker in report.blockers
    )
