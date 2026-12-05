"""
Regression tests for controlled synthetic live validation.

Agent #5 - Customer Activation Agent V0.1.0

All model responses are simulated.
No live provider execution is permitted.
"""

import json

from copy import deepcopy
from unittest.mock import MagicMock

import pytest

from langchain_core.runnables import RunnableLambda

from agents.customer_activation import (
    synthetic_live_validation as harness,
)

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
)


@pytest.fixture(autouse=True)
def prevent_live_provider(monkeypatch):

    factory = MagicMock(
        side_effect=AssertionError(
            "Live provider creation is prohibited in tests."
        )
    )

    monkeypatch.setattr(
        harness,
        "create_chat_model",
        factory,
    )

    yield factory

    factory.assert_not_called()


@pytest.fixture
def reviewed_inputs():

    return harness.build_reviewed_inputs()


@pytest.fixture
def reviewed_payload(reviewed_inputs):

    return harness.build_reviewed_payload(
        reviewed_inputs
    )


@pytest.fixture
def request_preview(reviewed_payload):

    return harness.build_request_preview(
        reviewed_payload
    )


def test_reviewed_documents_pass():

    harness.verify_reviewed_documents()


def test_canonical_fingerprint_ignores_key_order():

    first = {
        "a": 1,
        "b": 2,
    }

    second = {
        "b": 2,
        "a": 1,
    }

    assert (
        harness.fingerprint_document(first)
        == harness.fingerprint_document(second)
    )


def test_modified_document_is_rejected(tmp_path):

    path = tmp_path / "modified.json"

    path.write_text(
        json.dumps({"synthetic": True}),
        encoding="utf-8",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="fingerprint mismatch",
    ):

        harness.verify_document(
            path,
            harness.SCENARIO_SHA256,
        )


def test_missing_document_is_rejected(tmp_path):

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Unable to verify",
    ):

        harness.verify_document(
            tmp_path / "missing.json",
            harness.SCENARIO_SHA256,
        )


def test_invalid_json_is_rejected(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_text(
        "{invalid",
        encoding="utf-8",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Unable to verify",
    ):

        harness.verify_document(
            path,
            harness.SCENARIO_SHA256,
        )


def test_reviewed_payload_fingerprint(
    reviewed_payload,
):

    serialized = (
        harness.serialize_advisory_context(
            reviewed_payload
        )
    )

    assert (
        harness.fingerprint_text(serialized)
        == harness.PAYLOAD_SHA256
    )


def test_payload_contains_expected_baseline(
    reviewed_payload,
):

    assert (
        reviewed_payload["activation_status"]
        == "at_risk"
    )

    progress = reviewed_payload[
        "activation_progress"
    ]

    assert (
        progress["completion_percentage"]
        == 33.33
    )

    assert (
        progress["evidence_coverage_percentage"]
        == 100.0
    )

    assert (
        progress["required_milestones_met"]
        == 2
    )

    assert progress["required_milestones"] == 3


def test_payload_fingerprint_mismatch_is_rejected(
    reviewed_inputs,
    monkeypatch,
):

    monkeypatch.setattr(
        harness,
        "PAYLOAD_SHA256",
        "invalid-fingerprint",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="differs from reviewed payload",
    ):

        harness.build_reviewed_payload(
            reviewed_inputs
        )


def test_request_preview_configuration(
    request_preview,
):

    assert (
        request_preview["model"]
        == "gpt-4.1-mini"
    )

    assert (
        request_preview["structured_output_method"]
        == "function_calling"
    )

    assert request_preview["strict"] is False

    assert request_preview["include_raw"] is True

    assert request_preview["max_retries"] == 0

    assert (
        request_preview["max_output_tokens"]
        == 2000
    )

    assert (
        request_preview["timeout_seconds"]
        == 30.0
    )


def test_request_preview_excludes_customer_identity(
    request_preview,
):

    serialized = json.dumps(
        request_preview
    )

    excluded_values = (
        "Fictional CRM Demo Customer",
        "synthetic-crm-demo-001",
        "CRM-E001",
        "CRM-E002",
        "CRM-E003",
        "CRM-E004",
        "synthetic://crm/",
        "Synthetic CRM Platform",
        "Organise fictional sales opportunities.",
    )

    for value in excluded_values:

        assert value not in serialized


def test_request_fingerprint_is_deterministic(
    reviewed_payload,
):

    first = harness.build_request_preview(
        reviewed_payload
    )

    second = harness.build_request_preview(
        reviewed_payload
    )

    assert (
        harness.fingerprint_document(first)
        == harness.fingerprint_document(second)
    )


def test_request_change_alters_fingerprint(
    request_preview,
):

    modified = deepcopy(
        request_preview
    )

    modified["max_output_tokens"] = 3000

    assert (
        harness.fingerprint_document(modified)
        != harness.fingerprint_document(
            request_preview
        )
    )


def test_default_preview_does_not_invoke_model(
    capsys,
):

    exit_code = harness.main([])

    captured = capsys.readouterr()

    result = json.loads(
        captured.out
    )

    assert exit_code == 0

    assert (
        result["execution_mode"]
        == "preview"
    )

    assert result["model_invoked"] is False

    assert (
        result["payload_sha256"]
        == harness.PAYLOAD_SHA256
    )


def test_execution_without_approval_is_blocked(
    capsys,
):

    exit_code = harness.main(
        ["--execute"]
    )

    captured = capsys.readouterr()

    assert exit_code == 2

    assert (
        "Explicit request fingerprint approval required"
        in captured.err
    )


def test_invalid_approval_is_blocked(
    capsys,
):

    exit_code = harness.main(
        [
            "--execute",
            "--approve-fingerprint",
            "invalid-fingerprint",
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 2

    assert (
        "Request fingerprint approval mismatch"
        in captured.err
    )


def test_approval_without_execution_is_blocked(
    capsys,
):

    exit_code = harness.main(
        [
            "--approve-fingerprint",
            "invalid-fingerprint",
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 2

    assert (
        "Fingerprint approval requires --execute"
        in captured.err
    )


@pytest.mark.parametrize(
    "variable_name",
    [
        "OPENAI_BASE_URL",
        "OPENAI_API_BASE",
        "OPENAI_PROXY",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ],
)
def test_custom_endpoint_or_proxy_is_rejected(
    monkeypatch,
    variable_name,
):

    monkeypatch.setenv(
        variable_name,
        "https://example.invalid",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Custom endpoint or proxy",
    ):

        harness.validate_execution_environment()


def test_structured_adapter_rejects_wrong_schema():

    adapter = harness.ControlledStructuredModel(
        model=MagicMock(),
        usage_handler=MagicMock(),
        expected_messages=[],
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Unexpected advisory schema",
    ):

        adapter.with_structured_output(dict)


from agents.customer_activation.provider_output_schema import (
    ProviderActivationAnalysis,
)


def build_mock_adapter(
    reviewed_payload,
    request_preview,
    response,
):

    model = MagicMock()

    model.with_structured_output.return_value = (
        RunnableLambda(
            lambda prompt: response
        )
    )

    adapter = harness.ControlledStructuredModel(
        model=model,
        usage_handler=MagicMock(),
        expected_messages=request_preview[
            "messages"
        ],
    )

    prompt_value = (
        harness.create_activation_prompt().invoke(
            {
                "assessment_json": (
                    harness.serialize_advisory_context(
                        reviewed_payload
                    )
                )
            }
        )
    )

    runnable = adapter.with_structured_output(
        ProviderActivationAnalysis
    )

    return adapter, runnable, prompt_value


def test_adapter_returns_parsed_response(
    reviewed_payload,
    request_preview,
):

    parsed = {
        "summary": "Synthetic advisory."
    }

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            request_preview,
            {
                "raw": None,
                "parsed": parsed,
                "parsing_error": None,
            },
        )
    )

    assert runnable.invoke(prompt) == parsed

    assert adapter.invocation_count == 1


def test_adapter_blocks_second_invocation(
    reviewed_payload,
    request_preview,
):

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            request_preview,
            {
                "raw": None,
                "parsed": {
                    "summary": "Synthetic advisory."
                },
                "parsing_error": None,
            },
        )
    )

    runnable.invoke(prompt)

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Additional model invocation blocked",
    ):

        runnable.invoke(prompt)

    assert adapter.invocation_count == 1


def test_adapter_blocks_modified_prompt(
    reviewed_payload,
    request_preview,
):

    modified = deepcopy(
        request_preview
    )

    modified["messages"][0]["content"] = (
        "Unexpected prompt content."
    )

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            modified,
            {
                "parsed": {
                    "summary": "Synthetic advisory."
                },
                "parsing_error": None,
            },
        )
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="Actual prompt differs",
    ):

        runnable.invoke(prompt)

    assert adapter.invocation_count == 0


def test_adapter_rejects_parsing_error(
    reviewed_payload,
    request_preview,
):

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            request_preview,
            {
                "raw": None,
                "parsed": None,
                "parsing_error": ValueError(
                    "Simulated parsing error."
                ),
            },
        )
    )

    with pytest.raises(
        harness.OutputParserException,
        match="Provider response parsing failed",
    ):

        runnable.invoke(prompt)


def test_adapter_rejects_missing_parsed_response(
    reviewed_payload,
    request_preview,
):

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            request_preview,
            {
                "raw": None,
                "parsed": None,
                "parsing_error": None,
            },
        )
    )

    with pytest.raises(
        harness.OutputParserException,
        match="Provider returned no parsed advisory",
    ):

        runnable.invoke(prompt)


def test_adapter_rejects_invalid_response_envelope(
    reviewed_payload,
    request_preview,
):

    adapter, runnable, prompt = (
        build_mock_adapter(
            reviewed_payload,
            request_preview,
            "Invalid response",
        )
    )

    with pytest.raises(
        harness.OutputParserException,
        match="Unexpected structured response envelope",
    ):

        runnable.invoke(prompt)
