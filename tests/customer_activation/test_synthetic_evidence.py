"""
Tests for reproducible synthetic activation scenarios.

Agent #5 — Customer Activation Agent V0.1.0
"""

import json

from datetime import datetime

from agents.customer_activation.schemas import (
    ActivationContext,
    ProductUsageEvidence,
)

from tests.customer_activation.fixtures.generate_synthetic_evidence import (
    DEAL_ID,
    ASSESSMENT_DATE,
    generate_scenarios,
    write_scenarios,
)


def test_all_scenarios_generated():

    scenarios = generate_scenarios()

    assert len(scenarios) == 10


def test_all_scenarios_are_synthetic():

    for scenario in generate_scenarios().values():

        assert scenario["synthetic"] is True


def test_context_schema_validation():

    for scenario in generate_scenarios().values():

        context = ActivationContext.model_validate(
            scenario["context"]
        )

        assert context.deal_id == DEAL_ID


def test_evidence_schema_validation():

    for scenario in generate_scenarios().values():

        for item in scenario["evidence"]:

            evidence = ProductUsageEvidence.model_validate(
                item
            )

            assert evidence.evidence_id


def test_fully_activated_evidence():

    scenario = generate_scenarios()[
        "fully_activated"
    ]

    assert len(scenario["evidence"]) == 4

    assert all(
        item["verified"]
        for item in scenario["evidence"]
    )

    assert (
        scenario["expected_activation_status"]
        == "activated"
    )


def test_missing_evidence_scenario():

    scenario = generate_scenarios()[
        "missing_evidence"
    ]

    assert scenario["evidence"] == []

    assert (
        scenario["expected_activation_status"]
        == "not_assessable"
    )


def test_unverified_evidence_scenario():

    scenario = generate_scenarios()[
        "unverified_evidence"
    ]

    assert all(
        not item["verified"]
        for item in scenario["evidence"]
    )


def test_incorrect_customer_scenario():

    scenario = generate_scenarios()[
        "incorrect_customer"
    ]

    assert all(
        item["deal_id"] != DEAL_ID
        for item in scenario["evidence"]
    )


def test_future_dated_evidence_scenario():

    scenario = generate_scenarios()[
        "future_dated_evidence"
    ]

    for item in scenario["evidence"]:

        observed_at = datetime.fromisoformat(
            item["observed_at"]
        )

        assert observed_at > ASSESSMENT_DATE


def test_conflicting_evidence_scenario():

    scenario = generate_scenarios()[
        "conflicting_evidence"
    ]

    dashboard_evidence = [
        item
        for item in scenario["evidence"]
        if item["evidence_key"] == "dashboard_published"
    ]

    assert len(dashboard_evidence) == 2

    assert {
        item["value"]
        for item in dashboard_evidence
    } == {0, 1}

    assert (
        dashboard_evidence[0]["observed_at"]
        == dashboard_evidence[1]["observed_at"]
    )


def test_optional_milestone_incomplete():

    scenario = generate_scenarios()[
        "optional_milestone_incomplete"
    ]

    optional_evidence = next(
        item
        for item in scenario["evidence"]
        if item["evidence_key"]
        == "additional_team_members_invited"
    )

    assert optional_evidence["value"] == 0

    assert (
        scenario["expected_activation_status"]
        == "activated"
    )


def test_delayed_activation_scenario():

    scenario = generate_scenarios()[
        "delayed_activation"
    ]

    context = ActivationContext.model_validate(
        scenario["context"]
    )

    elapsed = (
        ASSESSMENT_DATE
        - context.activation_started_at
    ).days

    assert elapsed == 21

    assert (
        scenario["expected_activation_status"]
        == "at_risk"
    )


def test_scenarios_are_reproducible():

    assert generate_scenarios() == generate_scenarios()


def test_write_scenario_files(tmp_path):

    files = write_scenarios(tmp_path)

    assert len(files) == 10

    assert all(
        path.exists()
        for path in files
    )


def test_generated_json_is_valid(tmp_path):

    files = write_scenarios(tmp_path)

    for path in files:

        scenario = json.loads(
            path.read_text(encoding="utf-8")
        )

        assert scenario["synthetic"] is True

        assert "context" in scenario

        assert "evidence" in scenario
