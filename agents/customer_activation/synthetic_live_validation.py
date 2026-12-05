"""
Controlled synthetic live validation harness.

Agent #5 - Customer Activation Agent V0.1.0

Offline preview is the default.

Live execution requires explicit approval of the
reviewed logical request fingerprint.

Only the reviewed fictional CRM scenario is supported.
Operational AI execution remains restricted.
"""

import argparse
import hashlib
import json
import os
import sys
import time

from pathlib import Path

from langchain_core.callbacks import (
    UsageMetadataCallbackHandler,
)

from langsmith import tracing_context

from langchain_core.utils.function_calling import (
    convert_to_openai_tool,
)

from pydantic import ValidationError

from agents.customer_activation.schemas import (
    AIActivationAnalysis,
    AIAnalysisStatus,
    ActivationDefinition,
)

from agents.customer_activation.llm_provider import (
    load_llm_config,
    create_chat_model,
    get_safe_configuration_summary,
)

from agents.customer_activation.workflow_inputs import (
    InputMode,
    WorkflowInputError,
    create_workflow_inputs,
    validate_evidence_records,
)

from agents.customer_activation.workflow import (
    run_deterministic_assessment,
    prepare_workflow_advisory_context,
    run_activation_workflow,
)

from agents.customer_activation.outbound_context import (
    project_outbound_context,
)

from agents.customer_activation.prompts import (
    PROMPT_VERSION,
    create_activation_prompt,
    serialize_advisory_context,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SCENARIO_FILE = (
    PROJECT_ROOT
    / "tests/customer_activation/fixtures/crm"
    / "crm_delayed_activation.json"
)

DEFINITION_FILE = (
    PROJECT_ROOT
    / "configs/customer_activation"
    / "crm_activation_v1.json"
)

SCENARIO_SHA256 = (
    "0a23c042547f49bfff32e545deb9da4a"
    "7f59607cc5670f0b1de08958cb203198"
)

DEFINITION_SHA256 = (
    "9e2086fcabb1b9b528fe9a8400cd554c"
    "267c3283aeeb5f3141af9e871eca2b1c"
)

PAYLOAD_SHA256 = (
    "96561a9f8154ef645d16762630363eefb"
    "4dc78fbe65432d12389d8e3ec3062f3"
)

FUNCTION_SCHEMA_SHA256 = "b493bd61d171299aedff65cfc4c1d39030daccde19032a2d0cf9224c4bd3f31b"

APPROVED_MODEL = "gpt-4.1-mini"

TIMEOUT_SECONDS = 30.0

MAX_RETRIES = 0

MAX_OUTPUT_TOKENS = 2000

STRUCTURED_OUTPUT_METHOD = "function_calling"


class SyntheticValidationError(RuntimeError):
    """Controlled synthetic validation failure."""


def canonical_json(value: object) -> str:

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def fingerprint_text(value: str) -> str:

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def fingerprint_document(value: object) -> str:

    return fingerprint_text(
        canonical_json(value)
    )


def verify_document(
    path: Path,
    expected_fingerprint: str,
) -> dict:

    try:

        document = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

        actual_fingerprint = fingerprint_document(
            document
        )

    except (
        OSError,
        ValueError,
        TypeError,
    ):

        raise SyntheticValidationError(
            "Unable to verify reviewed synthetic document."
        ) from None

    if actual_fingerprint != expected_fingerprint:

        raise SyntheticValidationError(
            "Reviewed synthetic document fingerprint mismatch."
        )

    if not isinstance(document, dict):

        raise SyntheticValidationError(
            "Reviewed document must be a JSON object."
        )

    return document


def verify_reviewed_documents() -> tuple[dict, dict]:

    scenario = verify_document(
        SCENARIO_FILE,
        SCENARIO_SHA256,
    )

    definition = verify_document(
        DEFINITION_FILE,
        DEFINITION_SHA256,
    )

    if scenario.get("synthetic") is not True:

        raise SyntheticValidationError(
            "Synthetic scenario declaration is missing."
        )

    return scenario, definition


def build_reviewed_inputs():

    scenario, definition_document = (
        verify_reviewed_documents()
    )

    try:

        definition = ActivationDefinition.model_validate(
            definition_document
        )

        if (
            scenario.get("activation_definition_id")
            != definition.activation_definition_id
        ):

            raise SyntheticValidationError(
                "Scenario activation definition does not match."
            )

        if (
            scenario.get("activation_definition_version")
            != definition.version
        ):

            raise SyntheticValidationError(
                "Scenario activation definition version "
                "does not match."
            )

        evidence = validate_evidence_records(
            scenario.get("evidence")
        )

        return create_workflow_inputs(
            input_mode=InputMode.SYNTHETIC,
            context=scenario.get("context"),
            definition=definition,
            evidence=evidence,
            assessed_at=scenario.get("assessed_at"),
        )

    except (
        ValidationError,
        WorkflowInputError,
    ):

        raise SyntheticValidationError(
            "Reviewed synthetic inputs failed validation."
        ) from None


def build_reviewed_payload(inputs) -> dict:

    result = run_deterministic_assessment(
        inputs
    )

    grounded_context = (
        prepare_workflow_advisory_context(
            inputs,
            result,
        )
    )

    projection = project_outbound_context(
        grounded_context
    )

    payload = projection.model_facing_context()

    serialized = serialize_advisory_context(
        payload
    )

    actual_fingerprint = fingerprint_text(
        serialized
    )

    if actual_fingerprint != PAYLOAD_SHA256:

        raise SyntheticValidationError(
            "Restricted payload differs from reviewed payload."
        )

    return payload


from agents.customer_activation.provider_output_schema import (
    ProviderActivationAnalysis,
)


def build_reviewed_function_schema() -> dict:

    schema = convert_to_openai_tool(
        ProviderActivationAnalysis,
        strict=False,
    )

    if (
        fingerprint_document(schema)
        != FUNCTION_SCHEMA_SHA256
    ):

        raise SyntheticValidationError(
            "Converted function schema differs "
            "from reviewed schema."
        )

    return schema


def build_request_preview(
    payload: dict,
) -> dict:

    serialized = serialize_advisory_context(
        payload
    )

    prompt = create_activation_prompt()

    messages = prompt.format_messages(
        assessment_json=serialized
    )

    return {
        "model": APPROVED_MODEL,
        "prompt_version": PROMPT_VERSION,
        "structured_output_method": (
            STRUCTURED_OUTPUT_METHOD
        ),
        "strict": False,
        "include_raw": True,
        "timeout_seconds": TIMEOUT_SECONDS,
        "max_retries": MAX_RETRIES,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "messages": [
            {
                "type": message.type,
                "content": message.content,
            }
            for message in messages
        ],
        "structured_output_schema": (
            ProviderActivationAnalysis.model_json_schema()
        ),
        "function_calling_schema": (
            build_reviewed_function_schema()
        ),
        "function_schema_sha256": (
            FUNCTION_SCHEMA_SHA256
        ),
    }


def validate_live_configuration():

    config = load_llm_config()

    summary = get_safe_configuration_summary(
        config
    )

    expected = {
        "enabled": False,
        "provider": "openai",
        "model_name": APPROVED_MODEL,
        "timeout_seconds": TIMEOUT_SECONDS,
        "max_retries": MAX_RETRIES,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "credentials_available": True,
    }

    if summary != expected:

        raise SyntheticValidationError(
            "Live configuration differs from approved settings."
        )

    config.enabled = True

    return config


def validate_execution_environment() -> None:

    # Reject custom endpoints and proxy configuration.
    # This is a local precaution, not a network sandbox.

    restricted_variables = (
        "OPENAI_BASE_URL",
        "OPENAI_API_BASE",
        "OPENAI_PROXY",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    )

    for name in restricted_variables:

        if os.getenv(name, "").strip():

            raise SyntheticValidationError(
                "Custom endpoint or proxy configuration "
                "is not permitted for this validation."
            )


def deterministic_snapshot(report) -> dict:

    document = report.model_dump(
        mode="json"
    )

    document.pop("metadata", None)

    document.pop("ai_analysis", None)

    return document


from langchain_core.exceptions import OutputParserException


class ControlledStructuredModel:
    """
    Adapter for the existing advisory chain.

    Captures usage metadata while returning only
    the parsed structured response.

    This adapter is restricted to one invocation
    per harness execution.
    """

    def __init__(
        self,
        model,
        usage_handler,
        expected_messages,
    ):

        self.model = model

        self.usage_handler = usage_handler

        self.expected_messages = (
            expected_messages
        )

        self.invocation_count = 0

    def with_structured_output(
        self,
        schema,
    ):

        from langchain_core.runnables import (
            RunnableLambda,
        )

        if schema is not ProviderActivationAnalysis:

            raise SyntheticValidationError(
                "Unexpected advisory schema."
            )

        build_reviewed_function_schema()

        structured_model = (
            self.model.with_structured_output(
                schema,
                method=STRUCTURED_OUTPUT_METHOD,
                strict=False,
                include_raw=True,
            )
        )

        def invoke(prompt_value):

            actual_messages = [
                {
                    "type": message.type,
                    "content": message.content,
                }
                for message
                in prompt_value.to_messages()
            ]

            if actual_messages != self.expected_messages:

                raise SyntheticValidationError(
                    "Actual prompt differs from approved preview."
                )

            if self.invocation_count != 0:

                raise SyntheticValidationError(
                    "Additional model invocation blocked."
                )

            self.invocation_count += 1

            response = structured_model.invoke(
                prompt_value,
                config={
                    "callbacks": [
                        self.usage_handler
                    ]
                },
            )

            if not isinstance(response, dict):

                raise OutputParserException(
                    "Unexpected structured response envelope."
                ) from None

            if response.get("parsing_error") is not None:

                raise OutputParserException(
                    "Provider response parsing failed."
                ) from None

            parsed = response.get("parsed")

            if parsed is None:

                raise OutputParserException(
                    "Provider returned no parsed advisory."
                ) from None

            # Do not persist the raw provider response.

            return parsed

        return RunnableLambda(invoke)


def execute_validation(
    inputs,
    request_preview: dict,
    approved_fingerprint: str,
) -> dict:

    actual_fingerprint = fingerprint_document(
        request_preview
    )

    if approved_fingerprint != actual_fingerprint:

        raise SyntheticValidationError(
            "Request fingerprint approval mismatch."
        )

    current_payload = build_reviewed_payload(
        inputs
    )

    current_preview = build_request_preview(
        current_payload
    )

    if current_preview != request_preview:

        raise SyntheticValidationError(
            "Approved request differs from current "
            "reviewed request."
        )

    validate_execution_environment()

    config = validate_live_configuration()

    baseline = run_activation_workflow(
        inputs
    )

    usage_handler = UsageMetadataCallbackHandler()

    started_at = time.perf_counter()

    with tracing_context(enabled=False):

        model = create_chat_model(
            config
        )

        controlled_model = (
            ControlledStructuredModel(
                model=model,
                usage_handler=usage_handler,
                expected_messages=(
                    request_preview["messages"]
                ),
            )
        )

        report = run_activation_workflow(
            inputs,
            llm_config=config,
            model=controlled_model,
        )

    duration = round(
        time.perf_counter() - started_at,
        3,
    )

    deterministic_unchanged = (
        deterministic_snapshot(baseline)
        == deterministic_snapshot(report)
    )

    if not deterministic_unchanged:

        raise SyntheticValidationError(
            "Deterministic assessment changed during AI execution."
        )

    usage_metadata = (
        usage_handler.usage_metadata
    )

    completed = (
        report.metadata.ai_analysis_status
        == AIAnalysisStatus.COMPLETED
    )

    return {
        "validation_status": (
            "completed"
            if completed
            else "fallback"
        ),
        "scenario": "crm_delayed_activation",
        "request_sha256": actual_fingerprint,
        "payload_sha256": PAYLOAD_SHA256,
        "model": APPROVED_MODEL,
        "model_invocation_attempts": (
            controlled_model.invocation_count
        ),
        "duration_seconds": duration,
        "usage_metadata_available": bool(
            usage_metadata
        ),
        "usage_metadata": usage_metadata,
        "deterministic_assessment_unchanged": (
            deterministic_unchanged
        ),
        "requires_human_review": True,
        "action_authorized": False,
        "assessment": report.model_dump(
            mode="json"
        ),
    }


def main(argv=None) -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Controlled fictional CRM live validation."
        )
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Explicitly request live execution.",
    )

    parser.add_argument(
        "--approve-fingerprint",
        default=None,
        help="Approve the exact preview fingerprint.",
    )

    args = parser.parse_args(argv)

    try:

        inputs = build_reviewed_inputs()

        payload = build_reviewed_payload(
            inputs
        )

        request_preview = build_request_preview(
            payload
        )

        request_fingerprint = (
            fingerprint_document(
                request_preview
            )
        )

        if not args.execute:

            if args.approve_fingerprint is not None:

                raise SyntheticValidationError(
                    "Fingerprint approval requires --execute."
                )

            print(
                json.dumps(
                    {
                        "execution_mode": "preview",
                        "scenario_sha256": SCENARIO_SHA256,
                        "definition_sha256": DEFINITION_SHA256,
                        "payload_sha256": PAYLOAD_SHA256,
                        "request_sha256": request_fingerprint,
                        "request_preview": request_preview,
                        "model_invoked": False,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )

            return 0

        if not args.approve_fingerprint:

            raise SyntheticValidationError(
                "Explicit request fingerprint approval required."
            )

        result = execute_validation(
            inputs=inputs,
            request_preview=request_preview,
            approved_fingerprint=(
                args.approve_fingerprint
            ),
        )

        print(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
            )
        )

        return (
            0
            if result["validation_status"] == "completed"
            else 1
        )

    except SyntheticValidationError as exc:

        print(
            f"Validation blocked: {exc}",
            file=sys.stderr,
        )

        return 2

    except Exception:

        print(
            "Synthetic validation failed. "
            "Raw exception details suppressed.",
            file=sys.stderr,
        )

        return 1


if __name__ == "__main__":

    raise SystemExit(main())
