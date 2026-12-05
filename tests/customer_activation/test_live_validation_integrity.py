"""
Final integrity regression tests for the
controlled synthetic live validation harness.

All tests execute offline.
"""

from copy import deepcopy
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.customer_activation import (
    synthetic_live_validation as harness,
)


@pytest.fixture(autouse=True)
def prevent_live_provider(monkeypatch):

    factory = MagicMock(
        side_effect=AssertionError(
            "Live provider creation is prohibited."
        )
    )

    monkeypatch.setattr(
        harness,
        "create_chat_model",
        factory,
    )

    yield factory

    factory.assert_not_called()


def test_reviewed_documents_are_read_once(
    monkeypatch,
):

    original_read = Path.read_text

    counts = {
        harness.SCENARIO_FILE: 0,
        harness.DEFINITION_FILE: 0,
    }

    def tracked_read(path, *args, **kwargs):

        if path in counts:

            counts[path] += 1

        return original_read(
            path,
            *args,
            **kwargs,
        )

    monkeypatch.setattr(
        Path,
        "read_text",
        tracked_read,
    )

    inputs = harness.build_reviewed_inputs()

    assert inputs.input_mode.value == "synthetic"

    assert counts[harness.SCENARIO_FILE] == 1

    assert counts[harness.DEFINITION_FILE] == 1


def test_verified_documents_are_returned():

    scenario, definition = (
        harness.verify_reviewed_documents()
    )

    assert scenario["synthetic"] is True

    assert (
        harness.fingerprint_document(scenario)
        == harness.SCENARIO_SHA256
    )

    assert (
        harness.fingerprint_document(definition)
        == harness.DEFINITION_SHA256
    )


def test_expected_outcome_is_not_execution_input():

    inputs = harness.build_reviewed_inputs()

    document = inputs.model_dump(
        mode="json"
    )

    assert (
        "expected_activation_status"
        not in document
    )


def test_reviewed_function_schema_fingerprint():

    schema = (
        harness.build_reviewed_function_schema()
    )

    assert (
        harness.fingerprint_document(schema)
        == harness.FUNCTION_SCHEMA_SHA256
    )

    assert schema["type"] == "function"

    assert (
        schema["function"]["name"]
        == "ProviderActivationAnalysis"
    )

    assert (
        schema["function"]["strict"]
        is False
    )


def test_modified_function_schema_is_rejected(
    monkeypatch,
):

    schema = (
        harness.build_reviewed_function_schema()
    )

    modified = deepcopy(schema)

    modified["function"]["description"] = (
        "Unexpected schema modification."
    )

    monkeypatch.setattr(
        harness,
        "convert_to_openai_tool",
        lambda *args, **kwargs: modified,
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="differs from reviewed schema",
    ):

        harness.build_reviewed_function_schema()


def test_request_preview_contains_converted_schema():

    inputs = harness.build_reviewed_inputs()

    payload = harness.build_reviewed_payload(
        inputs
    )

    preview = harness.build_request_preview(
        payload
    )

    assert (
        preview["function_calling_schema"]
        == harness.build_reviewed_function_schema()
    )

    assert (
        preview["function_schema_sha256"]
        == harness.FUNCTION_SCHEMA_SHA256
    )


def test_function_schema_change_alters_request_hash():

    inputs = harness.build_reviewed_inputs()

    payload = harness.build_reviewed_payload(
        inputs
    )

    preview = harness.build_request_preview(
        payload
    )

    modified = deepcopy(preview)

    modified["function_calling_schema"][
        "function"
    ]["description"] = "Modified description."

    assert (
        harness.fingerprint_document(preview)
        != harness.fingerprint_document(modified)
    )


def test_self_approved_modified_request_is_rejected():

    inputs = harness.build_reviewed_inputs()

    payload = harness.build_reviewed_payload(
        inputs
    )

    preview = harness.build_request_preview(
        payload
    )

    modified = deepcopy(preview)

    modified["max_output_tokens"] = 4000

    modified_fingerprint = (
        harness.fingerprint_document(modified)
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="differs from current reviewed request",
    ):

        harness.execute_validation(
            inputs=inputs,
            request_preview=modified,
            approved_fingerprint=modified_fingerprint,
        )


def test_schema_drift_blocks_provider_creation(
    monkeypatch,
):

    inputs = harness.build_reviewed_inputs()

    payload = harness.build_reviewed_payload(
        inputs
    )

    preview = harness.build_request_preview(
        payload
    )

    fingerprint = (
        harness.fingerprint_document(preview)
    )

    monkeypatch.setattr(
        harness,
        "FUNCTION_SCHEMA_SHA256",
        "invalid-schema-fingerprint",
    )

    with pytest.raises(
        harness.SyntheticValidationError,
        match="differs from reviewed schema",
    ):

        harness.execute_validation(
            inputs=inputs,
            request_preview=preview,
            approved_fingerprint=fingerprint,
        )
