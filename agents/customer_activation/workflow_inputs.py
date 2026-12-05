"""
Workflow input loading and validation.

Agent #5 - Customer Activation Agent V0.1.0

Separates synthetic scenarios from operational
customer assessments.

No external API calls are performed.
"""

import json

from datetime import datetime
from enum import Enum
from pathlib import Path
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
    ValidationError,
    model_validator,
)

from agents.customer_activation.schemas import (
    ActivationContext,
    ActivationDefinition,
    ProductUsageEvidence,
    utc_now,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.source_loader import (
    DEFAULT_OUTPUT_DIR,
    build_activation_context,
    validate_deal_id,
)


class WorkflowInputError(ValueError):
    """Invalid workflow execution inputs."""


class InputMode(str, Enum):

    SYNTHETIC = "synthetic"

    OPERATIONAL = "operational"


class WorkflowInputs(BaseModel):
    """
    Validated inputs for a single activation assessment.
    """

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    input_mode: InputMode

    context: ActivationContext

    definition: ActivationDefinition

    evidence: list[ProductUsageEvidence] = Field(
        default_factory=list
    )

    assessed_at: AwareDatetime

    execution_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
    )

    source_warnings: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_assessment_window(self):

        started_at = self.context.activation_started_at

        if (
            started_at is not None
            and started_at > self.assessed_at
        ):

            raise ValueError(
                "Activation start cannot occur "
                "after the assessment timestamp."
            )

        return self


MAX_INPUT_FILE_BYTES = 10 * 1024 * 1024


def read_input_json(
    file_path: str | Path,
) -> object:
    """
    Read a bounded local JSON input file.

    Missing or malformed files are not treated
    as empty evidence collections.
    """

    path = Path(file_path)

    try:

        with path.open("rb") as handle:

            raw = handle.read(
                MAX_INPUT_FILE_BYTES + 1
            )

    except OSError:

        raise WorkflowInputError(
            "Input file could not be read."
        ) from None

    if len(raw) > MAX_INPUT_FILE_BYTES:

        raise WorkflowInputError(
            "Input file exceeds the configured size limit."
        )

    try:

        return json.loads(
            raw.decode("utf-8")
        )

    except (
        UnicodeError,
        json.JSONDecodeError,
    ):

        raise WorkflowInputError(
            "Input file does not contain valid UTF-8 JSON."
        ) from None


def validate_evidence_records(
    records: object,
) -> list[ProductUsageEvidence]:
    """
    Validate the structure of supplied observations.

    Evidence eligibility is assessed separately
    by the deterministic evidence validator.
    """

    if not isinstance(records, list):

        raise WorkflowInputError(
            "Product usage evidence must be a JSON array."
        )

    evidence = []

    for index, record in enumerate(records):

        try:

            item = ProductUsageEvidence.model_validate(
                record
            )

        except ValidationError:

            raise WorkflowInputError(
                "Invalid product usage evidence "
                f"at record index {index}."
            ) from None

        evidence.append(item)

    return evidence


def load_product_usage_evidence(
    evidence_file: str | Path,
) -> list[ProductUsageEvidence]:
    """
    Load an operational evidence file.

    Operational files contain a JSON array of
    ProductUsageEvidence records.
    """

    records = read_input_json(
        evidence_file
    )

    return validate_evidence_records(
        records
    )


def create_workflow_inputs(
    **values,
) -> WorkflowInputs:
    """
    Construct the validated execution input contract.
    """

    try:

        return WorkflowInputs.model_validate(
            values
        )

    except ValidationError:

        raise WorkflowInputError(
            "Workflow execution inputs are invalid."
        ) from None


def load_synthetic_workflow_inputs(
    scenario_file: str | Path,
    definition_file: str | Path,
) -> WorkflowInputs:
    """
    Load an explicitly marked synthetic scenario.

    Expected activation outcomes are deliberately
    excluded from the execution input contract.
    """

    document = read_input_json(
        scenario_file
    )

    if not isinstance(document, dict):

        raise WorkflowInputError(
            "Synthetic scenario must be a JSON object."
        )

    if document.get("synthetic") is not True:

        raise WorkflowInputError(
            "Scenario is not explicitly marked as synthetic."
        )

    definition = load_activation_definition(
        definition_file
    )

    if (
        document.get("activation_definition_id")
        != definition.activation_definition_id
    ):

        raise WorkflowInputError(
            "Scenario activation definition does not match."
        )

    if (
        document.get("activation_definition_version")
        != definition.version
    ):

        raise WorkflowInputError(
            "Scenario activation definition version "
            "does not match."
        )

    evidence = validate_evidence_records(
        document.get("evidence")
    )

    return create_workflow_inputs(
        input_mode=InputMode.SYNTHETIC,
        context=document.get("context"),
        definition=definition,
        evidence=evidence,
        assessed_at=document.get("assessed_at"),
    )


def load_operational_workflow_inputs(
    deal_id: str,
    definition_file: str | Path,
    evidence_file: str | Path,
    upstream_output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    activation_started_at: datetime | None = None,
    onboarding_completed_at: datetime | None = None,
    assessed_at: datetime | None = None,
) -> WorkflowInputs:
    """
    Load operational customer context and evidence.

    No missing activation dates are inferred from
    upstream onboarding records.
    """

    validate_deal_id(deal_id)

    definition = load_activation_definition(
        definition_file
    )

    evidence = load_product_usage_evidence(
        evidence_file
    )

    context_result = build_activation_context(
        deal_id=deal_id,
        output_dir=Path(upstream_output_dir),
        activation_started_at=activation_started_at,
        onboarding_completed_at=onboarding_completed_at,
    )

    return create_workflow_inputs(
        input_mode=InputMode.OPERATIONAL,
        context=context_result.context,
        definition=definition,
        evidence=evidence,
        assessed_at=(
            assessed_at
            if assessed_at is not None
            else utc_now()
        ),
        source_warnings=list(
            context_result.source_loading.warnings
        ),
    )
