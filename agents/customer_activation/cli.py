"""
Command-line interface.

Agent #5 - Customer Activation Agent V0.1.0

Supports synthetic and operational assessments,
structured reporting and non-interactive execution.
"""

import argparse
import json
import sys

from datetime import datetime
from pathlib import Path

from agents.customer_activation.schemas import (
    AGENT_VERSION,
    ActivationAssessment,
)

from agents.customer_activation.workflow_inputs import (
    WorkflowInputError,
    load_synthetic_workflow_inputs,
    load_operational_workflow_inputs,
)

from agents.customer_activation.activation_definition import (
    ActivationDefinitionError,
)

from agents.customer_activation.source_loader import (
    SourceLoaderError,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
    LLMConfigurationError,
    load_llm_config,
)

from agents.customer_activation.workflow import (
    run_activation_workflow,
)

from agents.customer_activation.report_generator import (
    write_json_report,
)

from agents.customer_activation.markdown_renderer import (
    write_markdown_report,
)


DEFAULT_OUTPUT_DIR = Path(
    "outputs/customer_activation/cli"
)

EXIT_SUCCESS = 0

EXIT_EXECUTION_ERROR = 1

EXIT_INPUT_ERROR = 2


def parse_timestamp(value: str) -> datetime:
    """
    Parse an explicitly timezone-aware ISO timestamp.
    """

    try:

        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    except ValueError:

        raise argparse.ArgumentTypeError(
            "Timestamp must use ISO 8601 format."
        ) from None

    if (
        timestamp.tzinfo is None
        or timestamp.utcoffset() is None
    ):

        raise argparse.ArgumentTypeError(
            "Timestamp must include a timezone."
        )

    return timestamp


def create_argument_parser() -> argparse.ArgumentParser:

    parser = argparse.ArgumentParser(
        prog="customer_activation",
        description=(
            "Customer Activation Agent: "
            "evidence-based activation assessment "
            "for B2B SaaS customers."
        ),
    )

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(
        "--scenario-file",
        type=Path,
        help="Synthetic activation scenario JSON file.",
    )

    mode.add_argument(
        "--deal-id",
        help="Customer deal identifier.",
    )

    parser.add_argument(
        "--definition",
        type=Path,
        required=True,
        help="Activation definition JSON file.",
    )

    parser.add_argument(
        "--evidence-file",
        type=Path,
        help="Operational product usage evidence JSON array.",
    )

    parser.add_argument(
        "--upstream-output-dir",
        type=Path,
        default=None,
        help="Directory containing upstream agent outputs.",
    )

    parser.add_argument(
        "--activation-started-at",
        type=parse_timestamp,
        help="Timezone-aware activation start timestamp.",
    )

    parser.add_argument(
        "--onboarding-completed-at",
        type=parse_timestamp,
        help="Timezone-aware onboarding completion timestamp.",
    )

    parser.add_argument(
        "--assessed-at",
        type=parse_timestamp,
        help="Timezone-aware assessment timestamp.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated assessment reports.",
    )

    parser.add_argument(
        "--enable-ai",
        action="store_true",
        help=(
            "Request optional AI advisory execution. "
            "Live execution remains restricted "
            "by the current development policy."
        ),
    )

    parser.add_argument(
        "--json-summary",
        action="store_true",
        help="Print a machine-readable execution summary.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"Customer Activation Agent {AGENT_VERSION}",
    )

    return parser


def validate_cli_arguments(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
) -> None:
    """
    Prevent mixing synthetic and operational inputs.
    """

    if args.scenario_file is not None:

        operational_arguments = {
            "--evidence-file": args.evidence_file,
            "--upstream-output-dir": args.upstream_output_dir,
            "--activation-started-at": args.activation_started_at,
            "--onboarding-completed-at": args.onboarding_completed_at,
            "--assessed-at": args.assessed_at,
        }

        supplied = [
            name
            for name, value in operational_arguments.items()
            if value is not None
        ]

        if supplied:

            parser.error(
                "Synthetic scenario mode cannot be "
                "combined with: "
                + ", ".join(supplied)
            )

    elif args.evidence_file is None:

        parser.error(
            "--evidence-file is required "
            "for operational assessments."
        )


def load_cli_workflow_inputs(
    args: argparse.Namespace,
):
    """
    Load inputs using the selected execution mode.
    """

    if args.scenario_file is not None:

        return load_synthetic_workflow_inputs(
            scenario_file=args.scenario_file,
            definition_file=args.definition,
        )

    options = {}

    if args.upstream_output_dir is not None:

        options["upstream_output_dir"] = (
            args.upstream_output_dir
        )

    return load_operational_workflow_inputs(
        deal_id=args.deal_id,
        definition_file=args.definition,
        evidence_file=args.evidence_file,
        activation_started_at=args.activation_started_at,
        onboarding_completed_at=args.onboarding_completed_at,
        assessed_at=args.assessed_at,
        **options,
    )


def load_cli_llm_config(
    enable_ai: bool,
) -> LLMConfig:
    """
    AI must be explicitly requested through the CLI.

    Environment configuration alone cannot
    activate advisory execution.
    """

    if not enable_ai:

        return LLMConfig(enabled=False)

    config = load_llm_config()

    return config.model_copy(
        update={"enabled": True}
    )


def persist_assessment(
    report: ActivationAssessment,
    output_dir: Path,
) -> tuple[Path, Path]:
    """
    Store reports in a unique execution directory.

    The execution identifier is generated by
    the workflow input loader.
    """

    execution_dir = (
        output_dir
        / report.metadata.execution_id
    )

    execution_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    json_path = write_json_report(
        report,
        execution_dir / "activation_assessment.json",
    )

    markdown_path = write_markdown_report(
        report,
        execution_dir / "activation_assessment.md",
    )

    return json_path, markdown_path


def build_execution_summary(
    report: ActivationAssessment,
    json_path: Path,
    markdown_path: Path,
    input_mode: str,
) -> dict:
    """
    Construct a compact execution summary.

    Detailed customer context remains in the reports.
    """

    return {
        "execution_status": "completed",
        "agent": "customer_activation",
        "agent_version": report.metadata.agent_version,
        "execution_id": report.metadata.execution_id,
        "input_mode": input_mode,
        "activation_status": report.activation_status.value,
        "completion_percentage": (
            report.progress.completion_percentage
        ),
        "evidence_coverage_percentage": (
            report.progress.evidence_coverage_percentage
        ),
        "required_milestones_met": (
            report.progress.required_milestones_met
        ),
        "required_milestones": (
            report.progress.required_milestones
        ),
        "blocker_count": len(report.blockers),
        "recommendation_count": len(report.recommendations),
        "execution_mode": report.metadata.execution_mode.value,
        "ai_analysis_status": (
            report.metadata.ai_analysis_status.value
        ),
        "warning_count": len(report.metadata.warnings),
        "requires_human_review": report.requires_human_review,
        "action_authorized": report.action_authorized,
        "json_report": str(json_path),
        "markdown_report": str(markdown_path),
    }


def print_execution_summary(
    summary: dict,
    json_summary: bool = False,
) -> None:

    if json_summary:

        print(
            json.dumps(
                summary,
                indent=2,
                allow_nan=False,
            )
        )

        return

    print("=" * 65)
    print("CUSTOMER ACTIVATION AGENT")
    print("=" * 65)

    for key, value in summary.items():

        label = key.replace("_", " ").capitalize()

        print(f"{label}: {value}")

    print("=" * 65)
    print("ASSESSMENT EXECUTION COMPLETED")


def main(
    argv: list[str] | None = None,
) -> int:

    parser = create_argument_parser()

    args = parser.parse_args(argv)

    validate_cli_arguments(
        parser,
        args,
    )

    try:

        inputs = load_cli_workflow_inputs(args)

        config = load_cli_llm_config(
            args.enable_ai
        )

    except (
        WorkflowInputError,
        ActivationDefinitionError,
        SourceLoaderError,
        LLMConfigurationError,
    ):

        print(
            "Input or configuration validation failed. "
            "Review the supplied files and execution settings.",
            file=sys.stderr,
        )

        return EXIT_INPUT_ERROR

    except Exception:

        print(
            "Unexpected input loading failure.",
            file=sys.stderr,
        )

        return EXIT_EXECUTION_ERROR

    try:

        report = run_activation_workflow(
            inputs,
            llm_config=config,
        )

        json_path, markdown_path = persist_assessment(
            report,
            args.output_dir,
        )

        summary = build_execution_summary(
            report=report,
            json_path=json_path,
            markdown_path=markdown_path,
            input_mode=inputs.input_mode.value,
        )

        print_execution_summary(
            summary,
            json_summary=args.json_summary,
        )

    except Exception:

        print(
            "Assessment execution or report persistence failed.",
            file=sys.stderr,
        )

        return EXIT_EXECUTION_ERROR

    return EXIT_SUCCESS


if __name__ == "__main__":

    raise SystemExit(main())
