"""
Automated workflow orchestration tests.

Agent #5 - Customer Activation Agent V0.1.0

Tests deterministic assessment, hybrid execution,
fallback behaviour and AI execution restrictions.
"""

from copy import deepcopy
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from langchain_core.runnables import RunnableLambda

from agents.customer_activation.schemas import (
    ActivationAssessment,
)

from agents.customer_activation.workflow_inputs import (
    InputMode,
    load_synthetic_workflow_inputs,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from agents.customer_activation.workflow import (
    run_activation_workflow,
    run_deterministic_assessment,
    prepare_workflow_advisory_context,
)

from tests.customer_activation.test_ai_activation_advisor import (
    valid_response,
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
    (
        "fully_activated",
        "activated", 100.0, 100.0, 0, 1,
    ),
    (
        "partially_activated",
        "in_progress", 14.29, 100.0, 2, 2,
    ),
    (
        "delayed_activation",
        "at_risk", 14.29, 100.0, 3, 3,
    ),
    (
        "not_started",
        "not_started", 0.0, 100.0, 3, 3,
    ),
    (
        "missing_evidence",
        "not_assessable", 0.0, 0.0, 3, 3,
    ),
    (
        "unverified_evidence",
        "not_assessable", 0.0, 0.0, 4, 4,
    ),
    (
        "incorrect_customer",
        "not_assessable", 0.0, 0.0, 4, 4,
    ),
    (
        "future_dated_evidence",
        "not_assessable", 0.0, 0.0, 4, 4,
    ),
    (
        "conflicting_evidence",
        "in_progress", 71.43, 75.0, 1, 1,
    ),
    (
        "optional_milestone_incomplete",
        "activated", 85.71, 100.0, 0, 2,
    ),
]


def load_inputs(
    scenario="delayed_activation",
):

    return load_synthetic_workflow_inputs(
        FIXTURE_DIR / f"{scenario}.json",
        DEFINITION_FILE,
    )


@pytest.fixture
def inputs():

    return load_inputs()


@pytest.fixture
def enabled_config():

    return LLMConfig(
        enabled=True,
        model_name="synthetic-test-model",
    )


@pytest.fixture
def advisory_response(inputs):

    from agents.customer_activation.outbound_context import (
        project_outbound_context,
    )

    result = run_deterministic_assessment(inputs)

    grounded = prepare_workflow_advisory_context(
        inputs,
        result,
    )

    mapping = project_outbound_context(
        grounded
    ).reference_mapping

    response = valid_response()

    response["insights"][0]["evidence_ids"] = [
        mapping.encode("evidence_ids", "E002")
    ]

    response["insights"][0]["source_references"] = []

    response["recommendations"][0].update({
        "related_milestone_ids": [
            mapping.encode("milestone_ids", "M002")
        ],
        "related_blocker_ids": [
            mapping.encode(
                "blocker_ids",
                "BLK-GAP-M002",
            )
        ],
        "evidence_ids": [
            mapping.encode("evidence_ids", "E002")
        ],
    })

    return response


@pytest.fixture(autouse=True)
def prevent_live_provider():

    with patch(
        "agents.customer_activation."
        "ai_activation_advisor.create_chat_model"
    ) as factory:

        factory.side_effect = AssertionError(
            "Unexpected live provider construction."
        )

        yield factory

        factory.assert_not_called()


def make_model(response):

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(
            lambda prompt: deepcopy(response)
        )
    )

    return model


def business_findings(report):

    return report.model_dump(
        exclude={
            "metadata",
            "ai_analysis",
        }
    )


@pytest.mark.parametrize(
    "scenario,status,completion,coverage,"
    "blocker_count,recommendation_count",
    SCENARIOS,
)
def test_deterministic_workflow(
    scenario,
    status,
    completion,
    coverage,
    blocker_count,
    recommendation_count,
):

    inputs = load_inputs(scenario)

    report = run_activation_workflow(inputs)

    assert report.activation_status.value == status

    assert (
        report.progress.completion_percentage
        == completion
    )

    assert (
        report.progress.evidence_coverage_percentage
        == coverage
    )

    assert len(report.blockers) == blocker_count

    assert (
        len(report.recommendations)
        == recommendation_count
    )

    assert (
        report.metadata.execution_mode.value
        == "deterministic"
    )

    assert (
        report.metadata.ai_analysis_status.value
        == "not_requested"
    )

    assert report.ai_analysis is None

    assert report.requires_human_review

    assert not report.action_authorized


def test_valid_hybrid_execution(
    inputs,
    enabled_config,
    advisory_response,
):

    baseline = run_activation_workflow(inputs)

    model = make_model(advisory_response)

    report = run_activation_workflow(
        inputs,
        llm_config=enabled_config,
        model=model,
    )

    assert (
        report.metadata.execution_mode.value
        == "hybrid"
    )

    assert (
        report.metadata.ai_analysis_status.value
        == "completed"
    )

    assert report.ai_analysis is not None

    assert (
        business_findings(report)
        == business_findings(baseline)
    )

    model.with_structured_output.assert_called_once()


def test_invalid_evidence_reference_fallback(
    inputs,
    enabled_config,
    advisory_response,
):

    baseline = run_activation_workflow(inputs)

    advisory_response["insights"][0][
        "evidence_ids"
    ] = ["E999"]

    report = run_activation_workflow(
        inputs,
        llm_config=enabled_config,
        model=make_model(advisory_response),
    )

    assert (
        report.metadata.execution_mode.value
        == "fallback"
    )

    assert (
        report.metadata.ai_analysis_status.value
        == "validation_failed"
    )

    assert report.ai_analysis is None

    assert report.metadata.warnings

    assert (
        business_findings(report)
        == business_findings(baseline)
    )


def test_malformed_ai_response_fallback(
    inputs,
    enabled_config,
):

    report = run_activation_workflow(
        inputs,
        llm_config=enabled_config,
        model=make_model({}),
    )

    assert (
        report.metadata.execution_mode.value
        == "fallback"
    )

    assert (
        report.metadata.ai_analysis_status.value
        == "validation_failed"
    )

    assert report.ai_analysis is None

    assert report.activation_status.value == "at_risk"


def test_model_failure_fallback(
    inputs,
    enabled_config,
):

    def fail(prompt):

        raise RuntimeError(
            "Synthetic model invocation failure."
        )

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(fail)
    )

    report = run_activation_workflow(
        inputs,
        llm_config=enabled_config,
        model=model,
    )

    assert (
        report.metadata.execution_mode.value
        == "fallback"
    )

    assert (
        report.metadata.ai_analysis_status.value
        == "unavailable"
    )

    assert report.ai_analysis is None

    assert report.activation_status.value == "at_risk"


def test_disabled_ai_prevents_advisor_execution(
    inputs,
):

    with patch(
        "agents.customer_activation.workflow."
        "prepare_workflow_advisory_context"
    ) as context_builder, patch(
        "agents.customer_activation.workflow."
        "run_restricted_advisory"
    ) as advisor:

        report = run_activation_workflow(
            inputs,
            llm_config=LLMConfig(enabled=False),
            model=MagicMock(),
        )

        context_builder.assert_not_called()

        advisor.assert_not_called()

    assert (
        report.metadata.execution_mode.value
        == "deterministic"
    )


def test_operational_ai_restriction(
    inputs,
    enabled_config,
):

    operational = inputs.model_copy(
        deep=True,
        update={
            "input_mode": InputMode.OPERATIONAL,
        },
    )

    with patch(
        "agents.customer_activation.workflow."
        "prepare_workflow_advisory_context"
    ) as context_builder, patch(
        "agents.customer_activation.workflow."
        "run_restricted_advisory"
    ) as advisor:

        report = run_activation_workflow(
            operational,
            llm_config=enabled_config,
            model=MagicMock(),
        )

        context_builder.assert_not_called()

        advisor.assert_not_called()

    assert (
        report.metadata.execution_mode.value
        == "fallback"
    )

    assert report.ai_analysis is None

    assert any(
        "operational_ai_restricted" in warning
        for warning in report.metadata.warnings
    )


def test_live_provider_restriction(
    inputs,
    enabled_config,
):

    with patch(
        "agents.customer_activation.workflow."
        "prepare_workflow_advisory_context"
    ) as context_builder, patch(
        "agents.customer_activation.workflow."
        "run_restricted_advisory"
    ) as advisor:

        report = run_activation_workflow(
            inputs,
            llm_config=enabled_config,
        )

        context_builder.assert_not_called()

        advisor.assert_not_called()

    assert (
        report.metadata.execution_mode.value
        == "fallback"
    )

    assert report.ai_analysis is None

    assert any(
        "live_provider_restricted" in warning
        for warning in report.metadata.warnings
    )


def test_workflow_does_not_modify_inputs(
    inputs,
    enabled_config,
    advisory_response,
):

    original = inputs.model_dump_json()

    run_activation_workflow(
        inputs,
        llm_config=enabled_config,
        model=make_model(advisory_response),
    )

    assert inputs.model_dump_json() == original


def test_workflow_metadata_and_json_roundtrip(
    inputs,
):

    report = run_activation_workflow(inputs)

    assert (
        report.metadata.execution_id
        == inputs.execution_id
    )

    assert (
        report.metadata.assessed_at
        == inputs.assessed_at
    )

    restored = ActivationAssessment.model_validate_json(
        report.model_dump_json()
    )

    assert restored == report


def test_conflicting_evidence_excluded_from_grounding():

    inputs = load_inputs(
        "conflicting_evidence"
    )

    result = run_deterministic_assessment(
        inputs
    )

    grounded = prepare_workflow_advisory_context(
        inputs,
        result,
    )

    references = set(
        grounded["reference_catalogue"]["evidence_ids"]
    )

    assert "E002" not in references

    assert "E005" not in references

    assert references == {
        "E001",
        "E003",
        "E004",
    }
