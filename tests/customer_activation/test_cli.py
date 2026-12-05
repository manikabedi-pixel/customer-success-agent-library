"""
Automated command-line integration tests.

Agent #5 - Customer Activation Agent V0.1.0

Uses isolated temporary output directories.
Does not depend on operational customer records.
"""

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationAssessment,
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

DELAYED_SCENARIO = (
    FIXTURE_DIR
    / "delayed_activation.json"
)


SCENARIOS = [
    ("fully_activated", "activated"),
    ("partially_activated", "in_progress"),
    ("delayed_activation", "at_risk"),
    ("not_started", "not_started"),
    ("missing_evidence", "not_assessable"),
    ("unverified_evidence", "not_assessable"),
    ("incorrect_customer", "not_assessable"),
    ("future_dated_evidence", "not_assessable"),
    ("conflicting_evidence", "in_progress"),
    ("optional_milestone_incomplete", "activated"),
]


def run_cli(arguments):

    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith((
            "ACTIVATION_",
            "OPENAI_",
            "LANGCHAIN_",
            "LANGSMITH_",
        ))
    }

    environment["LANGCHAIN_TRACING_V2"] = "false"

    environment["LANGSMITH_TRACING"] = "false"

    return subprocess.run(
        [
            sys.executable,
            "-m",
            "agents.customer_activation.cli",
            *[str(value) for value in arguments],
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )


def scenario_arguments(
    scenario,
    output_dir,
):

    return [
        "--scenario-file",
        FIXTURE_DIR / f"{scenario}.json",
        "--definition",
        DEFINITION_FILE,
        "--output-dir",
        output_dir,
        "--json-summary",
    ]


def parse_successful_execution(result):

    assert result.returncode == 0, result.stderr

    summary = json.loads(
        result.stdout
    )

    assert (
        summary["execution_status"]
        == "completed"
    )

    return summary


@pytest.mark.parametrize(
    "scenario,expected_status",
    SCENARIOS,
)
def test_cli_synthetic_scenario(
    scenario,
    expected_status,
    tmp_path,
):

    result = run_cli(
        scenario_arguments(
            scenario,
            tmp_path,
        )
    )

    summary = parse_successful_execution(
        result
    )

    assert summary["input_mode"] == "synthetic"

    assert (
        summary["activation_status"]
        == expected_status
    )

    assert (
        summary["execution_mode"]
        == "deterministic"
    )

    assert (
        summary["ai_analysis_status"]
        == "not_requested"
    )

    assert summary["requires_human_review"]

    assert not summary["action_authorized"]

    json_path = Path(
        summary["json_report"]
    )

    markdown_path = Path(
        summary["markdown_report"]
    )

    assert json_path.is_file()

    assert markdown_path.is_file()

    report = ActivationAssessment.model_validate_json(
        json_path.read_text(encoding="utf-8")
    )

    assert (
        report.activation_status.value
        == expected_status
    )

    assert (
        report.metadata.execution_id
        == summary["execution_id"]
    )

    assert markdown_path.read_text(
        encoding="utf-8"
    ).startswith(
        "# Customer Activation Assessment Report"
    )


def test_cli_help():

    result = run_cli(["--help"])

    assert result.returncode == 0

    assert "--scenario-file" in result.stdout

    assert "--deal-id" in result.stdout

    assert "--definition" in result.stdout


def test_cli_version():

    result = run_cli(["--version"])

    assert result.returncode == 0

    assert (
        "Customer Activation Agent"
        in result.stdout
    )


@pytest.mark.parametrize(
    "arguments",
    [
        [
            "--definition",
            DEFINITION_FILE,
        ],
        [
            "--scenario-file",
            DELAYED_SCENARIO,
            "--deal-id",
            "synthetic-test-deal",
            "--definition",
            DEFINITION_FILE,
        ],
        [
            "--scenario-file",
            DELAYED_SCENARIO,
        ],
        [
            "--deal-id",
            "synthetic-test-deal",
            "--definition",
            DEFINITION_FILE,
        ],
        [
            "--scenario-file",
            DELAYED_SCENARIO,
            "--definition",
            DEFINITION_FILE,
            "--evidence-file",
            "evidence.json",
        ],
    ],
)
def test_cli_invalid_arguments(
    arguments,
    tmp_path,
):

    output_dir = tmp_path / "reports"

    result = run_cli(
        arguments + [
            "--output-dir",
            output_dir,
        ]
    )

    assert result.returncode == 2

    assert result.stderr.strip()

    assert not result.stdout.strip()

    assert not output_dir.exists()


def test_cli_restricted_ai_fallback(
    tmp_path,
):

    result = run_cli(
        scenario_arguments(
            "delayed_activation",
            tmp_path,
        ) + [
            "--enable-ai",
        ]
    )

    summary = parse_successful_execution(
        result
    )

    assert (
        summary["activation_status"]
        == "at_risk"
    )

    assert (
        summary["execution_mode"]
        == "fallback"
    )

    assert (
        summary["ai_analysis_status"]
        == "unavailable"
    )

    assert summary["warning_count"] >= 1

    report = ActivationAssessment.model_validate_json(
        Path(
            summary["json_report"]
        ).read_text(encoding="utf-8")
    )

    assert report.ai_analysis is None

    assert any(
        "live_provider_restricted" in warning
        for warning in report.metadata.warnings
    )


def test_cli_operational_without_upstream_sources(
    tmp_path,
):

    evidence_file = (
        tmp_path
        / "evidence.json"
    )

    evidence_file.write_text(
        "[]",
        encoding="utf-8",
    )

    result = run_cli([
        "--deal-id",
        "synthetic-test-deal",
        "--definition",
        DEFINITION_FILE,
        "--evidence-file",
        evidence_file,
        "--upstream-output-dir",
        tmp_path / "upstream",
        "--output-dir",
        tmp_path / "reports",
        "--assessed-at",
        "2026-12-05T12:00:00Z",
        "--json-summary",
    ])

    summary = parse_successful_execution(
        result
    )

    assert summary["input_mode"] == "operational"

    assert (
        summary["activation_status"]
        == "not_assessable"
    )

    assert (
        summary["evidence_coverage_percentage"]
        == 0.0
    )

    assert (
        summary["execution_mode"]
        == "deterministic"
    )

    assert summary["warning_count"] >= 1


def test_cli_repeated_execution_isolation(
    tmp_path,
):

    arguments = scenario_arguments(
        "delayed_activation",
        tmp_path,
    )

    first = parse_successful_execution(
        run_cli(arguments)
    )

    first_path = Path(
        first["json_report"]
    )

    original = first_path.read_bytes()

    second = parse_successful_execution(
        run_cli(arguments)
    )

    assert (
        first["execution_id"]
        != second["execution_id"]
    )

    assert (
        first["json_report"]
        != second["json_report"]
    )

    assert first_path.read_bytes() == original

    assert (
        first["activation_status"]
        == second["activation_status"]
    )

    assert (
        first["completion_percentage"]
        == second["completion_percentage"]
    )

    assert len(
        list(tmp_path.glob(
            "*/activation_assessment.json"
        ))
    ) == 2
