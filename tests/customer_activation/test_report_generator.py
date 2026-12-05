"""
Automated structured report generation tests.

Agent #5 - Customer Activation Agent V0.1.0

No external API calls are performed.
"""

from copy import deepcopy
from datetime import timedelta
from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    ActivationAssessment,
    ActivationStatus,
    AIActivationAnalysis,
    AIAnalysisStatus,
    ExecutionMode,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)

from agents.customer_activation.report_generator import (
    ReportGenerationError,
    generate_activation_report,
    serialize_activation_report,
    write_json_report,
)

from tests.customer_activation.test_prompts import (
    get_prompt_inputs,
)

from tests.customer_activation.test_ai_validation import (
    build_grounded_context,
)

from tests.customer_activation.test_ai_activation_advisor import (
    valid_response,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def definition():

    return load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/analytics_activation_v1.json"
    )


def get_report_inputs(
    definition,
    scenario="delayed_activation",
):

    inputs = get_prompt_inputs(
        definition,
        scenario=scenario,
    )

    inputs["assessed_at"] = (
        inputs["time_to_value"].assessed_at
    )

    inputs["execution_id"] = (
        f"synthetic-{scenario}"
    )

    return inputs


def create_report(
    definition,
    scenario="delayed_activation",
    **kwargs,
):

    inputs = get_report_inputs(
        definition,
        scenario,
    )

    inputs.update(kwargs)

    return generate_activation_report(
        **inputs
    )


def create_ai_candidate(
    evidence_id="E002",
):

    response = valid_response()

    response["insights"][0]["evidence_ids"] = [
        evidence_id
    ]

    return AIAdvisorResult(
        status=AIAnalysisStatus.COMPLETED,
        analysis=AIActivationAnalysis.model_validate(
            response
        ),
        model_provider="openai",
        model_name="synthetic-test-model",
    )


# --------------------------------------------------
# Synthetic assessment scenarios: 10 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "scenario,expected_status,completion",
    [
        ("fully_activated", "activated", 100.0),
        ("partially_activated", "in_progress", 14.29),
        ("delayed_activation", "at_risk", 14.29),
        ("not_started", "not_started", 0.0),
        ("missing_evidence", "not_assessable", 0.0),
        ("unverified_evidence", "not_assessable", 0.0),
        ("incorrect_customer", "not_assessable", 0.0),
        ("future_dated_evidence", "not_assessable", 0.0),
        ("conflicting_evidence", "in_progress", 71.43),
        ("optional_milestone_incomplete", "activated", 85.71),
    ],
)
def test_report_across_synthetic_scenarios(
    definition,
    scenario,
    expected_status,
    completion,
):

    report = create_report(
        definition,
        scenario,
    )

    assert report.activation_status.value == (
        expected_status
    )

    assert report.progress.completion_percentage == (
        completion
    )

    assert report.metadata.execution_mode == (
        ExecutionMode.DETERMINISTIC
    )

    assert report.metadata.ai_analysis_status == (
        AIAnalysisStatus.NOT_REQUESTED
    )

    assert report.ai_analysis is None

    assert report.requires_human_review is True

    assert report.action_authorized is False


# --------------------------------------------------
# AI execution modes: 4 tests
# --------------------------------------------------

def test_valid_hybrid_report(definition):

    _, grounded = build_grounded_context(
        definition
    )

    report = create_report(
        definition,
        advisor_result=create_ai_candidate(),
        grounded_context=grounded,
    )

    assert report.metadata.execution_mode == (
        ExecutionMode.HYBRID
    )

    assert report.metadata.ai_analysis_status == (
        AIAnalysisStatus.COMPLETED
    )

    assert report.ai_analysis is not None

    assert report.metadata.model_name == (
        "synthetic-test-model"
    )

    assert all(
        item.source == "deterministic"
        for item in report.recommendations
    )


def test_unavailable_model_fallback(definition):

    report = create_report(
        definition,
        advisor_result=AIAdvisorResult(
            status=AIAnalysisStatus.UNAVAILABLE,
            warnings=["Synthetic provider unavailable."],
        ),
    )

    assert report.metadata.execution_mode == (
        ExecutionMode.FALLBACK
    )

    assert report.ai_analysis is None

    assert report.activation_status == (
        ActivationStatus.AT_RISK
    )

    assert (
        "Synthetic provider unavailable."
        in report.metadata.warnings
    )


def test_invalid_ai_reference_fallback(definition):

    _, grounded = build_grounded_context(
        definition
    )

    report = create_report(
        definition,
        advisor_result=create_ai_candidate("E999"),
        grounded_context=grounded,
    )

    assert report.metadata.execution_mode == (
        ExecutionMode.FALLBACK
    )

    assert report.metadata.ai_analysis_status == (
        AIAnalysisStatus.VALIDATION_FAILED
    )

    assert report.ai_analysis is None

    assert any(
        "unknown_reference" in warning
        for warning in report.metadata.warnings
    )


def test_missing_grounded_context_fallback(
    definition,
):

    report = create_report(
        definition,
        advisor_result=create_ai_candidate(),
    )

    assert report.metadata.execution_mode == (
        ExecutionMode.FALLBACK
    )

    assert report.metadata.ai_analysis_status == (
        AIAnalysisStatus.VALIDATION_FAILED
    )

    assert report.ai_analysis is None


# --------------------------------------------------
# Input consistency: 5 tests
# --------------------------------------------------

def test_inconsistent_activation_status(definition):

    inputs = get_report_inputs(definition)

    inputs["activation_status"] = (
        ActivationStatus.ACTIVATED
    )

    with pytest.raises(
        ReportGenerationError,
        match="Activation status is inconsistent",
    ):

        generate_activation_report(**inputs)


def test_inconsistent_assessment_timestamp(
    definition,
):

    inputs = get_report_inputs(definition)

    inputs["assessed_at"] += timedelta(days=1)

    with pytest.raises(
        ReportGenerationError,
        match="Assessment timestamps are inconsistent",
    ):

        generate_activation_report(**inputs)


def test_naive_assessment_timestamp(definition):

    inputs = get_report_inputs(definition)

    inputs["assessed_at"] = (
        inputs["assessed_at"].replace(tzinfo=None)
    )

    with pytest.raises(
        ReportGenerationError,
        match="timezone-aware",
    ):

        generate_activation_report(**inputs)


def test_duplicate_blocker_identifier(definition):

    inputs = get_report_inputs(definition)

    inputs["blockers"].append(
        deepcopy(inputs["blockers"][0])
    )

    with pytest.raises(
        ReportGenerationError,
        match="Duplicate blocker",
    ):

        generate_activation_report(**inputs)


def test_unknown_recommendation_blocker(
    definition,
):

    inputs = get_report_inputs(definition)

    inputs["recommendations"][0].related_blocker_ids = [
        "BLK-UNKNOWN"
    ]

    with pytest.raises(
        ReportGenerationError,
        match="unknown blockers",
    ):

        generate_activation_report(**inputs)


# --------------------------------------------------
# Metadata and isolation: 3 tests
# --------------------------------------------------

def test_execution_metadata(definition):

    report = create_report(
        definition,
        execution_id="synthetic-execution-001",
        warnings=[
            "Synthetic warning.",
            "Synthetic warning.",
        ],
    )

    assert report.metadata.agent_name == (
        "customer_activation"
    )

    assert report.metadata.execution_id == (
        "synthetic-execution-001"
    )

    assert report.metadata.warnings == [
        "Synthetic warning."
    ]


def test_report_snapshot_isolation(definition):

    inputs = get_report_inputs(definition)

    report = generate_activation_report(
        **inputs
    )

    snapshot = report.model_dump_json()

    inputs["context"].customer_name = (
        "Changed customer name"
    )

    inputs["blockers"][0].description = (
        "Changed blocker description."
    )

    assert report.model_dump_json() == snapshot


def test_deterministic_findings_preserved(
    definition,
):

    _, grounded = build_grounded_context(
        definition
    )

    baseline = create_report(definition)

    hybrid = create_report(
        definition,
        advisor_result=create_ai_candidate(),
        grounded_context=grounded,
    )

    excluded = {
        "metadata",
        "ai_analysis",
    }

    assert baseline.model_dump(
        exclude=excluded
    ) == hybrid.model_dump(
        exclude=excluded
    )


# --------------------------------------------------
# Missing information and persistence: 3 tests
# --------------------------------------------------

def test_missing_evidence_reported(definition):

    report = create_report(
        definition,
        "missing_evidence",
    )

    milestone_messages = [
        item
        for item in report.missing_information
        if "required milestone" in item
    ]

    assert len(milestone_messages) == 3

    assert report.activation_status == (
        ActivationStatus.NOT_ASSESSABLE
    )


def test_json_serialisation_round_trip(definition):

    report = create_report(definition)

    serialized = serialize_activation_report(
        report
    )

    reconstructed = (
        ActivationAssessment.model_validate_json(
            serialized
        )
    )

    assert reconstructed == report

    assert serialized.endswith("\n")


def test_json_file_persistence(
    definition,
    tmp_path,
):

    report = create_report(definition)

    output_path = (
        tmp_path
        / "nested"
        / "activation.json"
    )

    written = write_json_report(
        report,
        output_path,
    )

    assert written == output_path

    assert written.is_file()

    reconstructed = (
        ActivationAssessment.model_validate_json(
            written.read_text(encoding="utf-8")
        )
    )

    assert reconstructed == report
