"""
Upstream source integration for the Customer Activation Agent.

Consumes JSON outputs from Agents #1-4.

Upstream information provides customer context.
It does not establish verified product usage or activation.
"""

import json
import re

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from agents.customer_activation.schemas import (
    ActivationContext,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs"


SOURCE_FILES = {
    "agent_1": (
        "sales_handoff",
        "hubspot_handoff_{deal_id}.json",
    ),
    "agent_2": (
        "onboarding_planning",
        "onboarding_plan_{deal_id}.json",
    ),
    "agent_3": (
        "onboarding_coordinator",
        "coordination_report_{deal_id}_report.json",
    ),
    "agent_4": (
        "customer_data_migration",
        "migration_assessment_{deal_id}.json",
    ),
}


EXPECTED_AGENT_NAMES = {
    "agent_2": "onboarding_planning",
    "agent_3": "onboarding_coordinator",
    "agent_4": "customer_data_migration",
}


class SourceLoaderError(ValueError):
    """Raised when an upstream source cannot be validated."""


@dataclass
class SourceLoadingResult:
    """Upstream source loading diagnostics."""

    documents: dict[str, dict] = field(
        default_factory=dict
    )

    source_references: dict[str, str] = field(
        default_factory=dict
    )

    loaded_sources: list[str] = field(
        default_factory=list
    )

    missing_sources: list[str] = field(
        default_factory=list
    )

    invalid_sources: list[str] = field(
        default_factory=list
    )

    warnings: list[str] = field(
        default_factory=list
    )


@dataclass
class ActivationContextResult:
    """Consolidated activation context and diagnostics."""

    context: ActivationContext

    source_loading: SourceLoadingResult


def validate_deal_id(deal_id: str) -> str:
    """
    Validate identifiers before constructing file paths.
    """

    if not isinstance(deal_id, str):
        raise SourceLoaderError(
            "Deal ID must be a string."
        )

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+", deal_id
    ):
        raise SourceLoaderError(
            "Invalid deal ID."
        )

    return deal_id


def get_source_paths(
    deal_id: str,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """
    Construct expected upstream source paths.
    """

    deal_id = validate_deal_id(deal_id)

    base = Path(output_dir)

    return {
        source_name: (
            base
            / directory
            / filename.format(deal_id=deal_id)
        )
        for source_name, (
            directory,
            filename,
        ) in SOURCE_FILES.items()
    }


def read_json_document(path: Path) -> dict:
    """
    Read a JSON object from an upstream output file.
    """

    try:
        content = path.read_text(
            encoding="utf-8"
        )

        document = json.loads(content)

    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
    ) as exc:

        raise SourceLoaderError(
            f"Unable to read source document: {path}"
        ) from exc

    if not isinstance(document, dict):

        raise SourceLoaderError(
            f"Source must contain a JSON object: {path}"
        )

    return document


def require_object(
    document: dict,
    key: str,
) -> dict:

    value = document.get(key)

    if not isinstance(value, dict):

        raise SourceLoaderError(
            f"Expected object: {key}"
        )

    return value


def require_list(
    document: dict,
    key: str,
) -> list:

    value = document.get(key)

    if not isinstance(value, list):

        raise SourceLoaderError(
            f"Expected list: {key}"
        )

    return value


def require_object_list(
    document: dict,
    key: str,
) -> list[dict]:

    values = require_list(document, key)

    if any(
        not isinstance(item, dict)
        for item in values
    ):

        raise SourceLoaderError(
            f"Expected object entries in: {key}"
        )

    return values


def validate_identity(
    document: dict,
    expected_deal_id: str,
    location: str,
) -> None:

    actual_deal_id = document.get("deal_id")

    if actual_deal_id != expected_deal_id:

        raise SourceLoaderError(
            f"Missing or mismatched deal ID in {location}"
        )


def validate_source_document(
    source_name: str,
    document: dict,
    expected_deal_id: str,
) -> None:
    """
    Validate the consumed parts of upstream contracts.

    Additional upstream fields are permitted.
    """

    if source_name not in SOURCE_FILES:

        raise SourceLoaderError(
            f"Unknown source: {source_name}"
        )

    if source_name == "agent_1":

        deal = require_object(
            document, "deal"
        )

        validate_identity(
            deal,
            expected_deal_id,
            "agent_1.deal",
        )

        require_object(document, "customer")

        require_object_list(
            document, "sales_intelligence"
        )

        require_object_list(
            document, "onboarding_risks"
        )

        require_list(
            document, "missing_information"
        )

        return

    validate_identity(
        document,
        expected_deal_id,
        source_name,
    )

    if (
        document.get("agent")
        != EXPECTED_AGENT_NAMES[source_name]
    ):

        raise SourceLoaderError(
            f"Unexpected agent identity: {source_name}"
        )

    if source_name == "agent_2":

        plan = require_object(
            document, "onboarding_plan"
        )

        assessment = require_object(
            document, "planning_assessment"
        )

        validate_identity(
            plan,
            expected_deal_id,
            "agent_2.onboarding_plan",
        )

        validate_identity(
            assessment,
            expected_deal_id,
            "agent_2.planning_assessment",
        )

        require_list(plan, "objectives")

        require_list(
            plan, "missing_information"
        )

        require_list(
            plan, "unresolved_questions"
        )

        for milestone in require_object_list(
            plan, "milestones"
        ):

            for task in require_object_list(
                milestone, "tasks"
            ):

                require_list(
                    task, "dependencies"
                )

        require_object_list(
            assessment, "onboarding_risks"
        )

    elif source_name == "agent_3":

        progress = require_object(
            document, "progress"
        )

        readiness = require_object(
            document, "readiness"
        )

        validate_identity(
            progress,
            expected_deal_id,
            "agent_3.progress",
        )

        validate_identity(
            readiness,
            expected_deal_id,
            "agent_3.readiness",
        )

        require_list(
            readiness, "missing_owners"
        )

        require_list(
            readiness, "missing_dates"
        )

        require_object_list(
            document, "issues"
        )

    elif source_name == "agent_4":

        require_object_list(
            document, "risks"
        )

        require_object_list(
            document, "requirements"
        )

        if not isinstance(
            document.get("readiness_status"),
            str,
        ):

            raise SourceLoaderError(
                "Missing migration readiness status."
            )


def load_upstream_sources(
    deal_id: str,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> SourceLoadingResult:
    """
    Load available upstream sources independently.

    Invalid or mismatched documents are excluded.
    Missing documents are reported explicitly.
    """

    result = SourceLoadingResult()

    paths = get_source_paths(
        deal_id,
        output_dir,
    )

    for source_name, path in paths.items():

        if not path.exists():

            result.missing_sources.append(
                source_name
            )

            result.warnings.append(
                f"Missing upstream source: {source_name}"
            )

            continue

        try:

            document = read_json_document(path)

            validate_source_document(
                source_name,
                document,
                deal_id,
            )

        except SourceLoaderError as exc:

            result.invalid_sources.append(
                source_name
            )

            result.warnings.append(
                f"{source_name}: {exc}"
            )

            continue

        result.documents[source_name] = document

        result.source_references[source_name] = (
            path.relative_to(
                Path(output_dir)
            ).as_posix()
        )

        result.loaded_sources.append(
            source_name
        )

    return result


def add_unique(
    values: list[str],
    value: object,
) -> None:
    """
    Append nonempty text without exact duplicates.
    """

    if not isinstance(value, str):
        return

    value = value.strip()

    if value and value not in values:

        values.append(value)


def extract_customer_name(
    documents: dict[str, dict],
    warnings: list[str],
) -> str | None:

    candidates = []

    if "agent_1" in documents:

        add_unique(
            candidates,
            documents["agent_1"]["customer"].get(
                "name"
            ),
        )

    for source_name in (
        "agent_2",
        "agent_3",
        "agent_4",
    ):

        if source_name in documents:

            add_unique(
                candidates,
                documents[source_name].get(
                    "customer_name"
                ),
            )

    if len(candidates) > 1:

        warnings.append(
            "Customer names differ across upstream "
            "sources. Human review required."
        )

    return candidates[0] if candidates else None


def extract_customer_goals(
    documents: dict[str, dict],
) -> list[str]:

    goals = []

    handoff = documents.get("agent_1", {})

    for item in handoff.get(
        "sales_intelligence", []
    ):

        if item.get("category") != "business_objective":
            continue

        value = item.get("value")

        if not isinstance(value, str):
            continue

        if (
            item.get("status") == "confirmed"
            and item.get("requires_verification") is False
        ):

            add_unique(goals, value)

        else:

            add_unique(
                goals,
                f"Unconfirmed objective: {value}",
            )

    plan = documents.get(
        "agent_2", {}
    ).get("onboarding_plan", {})

    for objective in plan.get("objectives", []):

        if not isinstance(objective, str):
            continue

        if (
            objective in goals
            or f"Unconfirmed objective: {objective}" in goals
        ):

            continue

        add_unique(
            goals,
            f"Planned objective (review required): "
            f"{objective}",
        )

    return goals


def extract_dependencies(
    documents: dict[str, dict],
) -> list[str]:

    dependencies = []

    handoff = documents.get("agent_1", {})

    for item in handoff.get(
        "sales_intelligence", []
    ):

        if item.get("category") not in {
            "integration",
            "migration",
            "timeline",
        }:

            continue

        value = item.get("value")

        if isinstance(value, str) and value.strip():

            add_unique(
                dependencies,
                f"Reported dependency or constraint "
                f"(scope review required): {value}",
            )

    plan = documents.get(
        "agent_2", {}
    ).get("onboarding_plan", {})

    for milestone in plan.get("milestones", []):

        for task in milestone.get("tasks", []):

            task_id = task.get(
                "task_id", "unknown_task"
            )

            for dependency in task.get(
                "dependencies", []
            ):

                if isinstance(dependency, str):

                    add_unique(
                        dependencies,
                        f"Planned task dependency: "
                        f"{task_id} depends on {dependency}",
                    )

    migration = documents.get("agent_4")

    if migration:

        add_unique(
            dependencies,
            "Reported migration readiness: "
            + migration["readiness_status"]
            + ". Activation dependency not established.",
        )

    return dependencies


def extract_blockers(
    documents: dict[str, dict],
) -> list[str]:
    """
    Extract reported issues, not confirmed causal blockers.
    """

    blockers = []

    handoff = documents.get("agent_1", {})

    for item in handoff.get(
        "missing_information", []
    ):

        if isinstance(item, str):

            add_unique(
                blockers,
                f"Reported missing information: {item}",
            )

    for risk in handoff.get(
        "onboarding_risks", []
    ):

        description = risk.get("description")

        if isinstance(description, str):

            add_unique(
                blockers,
                f"Potential onboarding risk: {description}",
            )

    plan = documents.get(
        "agent_2", {}
    ).get("onboarding_plan", {})

    for item in plan.get(
        "missing_information", []
    ):

        if isinstance(item, str):

            add_unique(
                blockers,
                f"Reported missing information: {item}",
            )

    coordinator = documents.get("agent_3", {})

    readiness = coordinator.get(
        "readiness", {}
    )

    missing_owners = readiness.get(
        "missing_owners", []
    )

    missing_dates = readiness.get(
        "missing_dates", []
    )

    if missing_owners:

        add_unique(
            blockers,
            f"Reported coordination issue: "
            f"{len(missing_owners)} onboarding tasks "
            f"have no assigned owner.",
        )

    if missing_dates:

        add_unique(
            blockers,
            f"Reported coordination issue: "
            f"{len(missing_dates)} onboarding tasks "
            f"have no due date.",
        )

    for issue in coordinator.get("issues", []):

        if issue.get("issue_type") in {
            "missing_owner",
            "missing_due_date",
        }:

            continue

        description = issue.get("description")

        if isinstance(description, str):

            add_unique(
                blockers,
                f"Reported coordination issue: "
                f"{description}",
            )

    migration = documents.get("agent_4", {})

    for risk in migration.get("risks", []):

        if risk.get("status") in {
            "resolved", "closed"
        }:

            continue

        description = risk.get("description")

        if isinstance(description, str):

            add_unique(
                blockers,
                f"Potential migration risk: {description}",
            )

    return blockers


def build_onboarding_summary(
    documents: dict[str, dict],
) -> str | None:

    parts = []

    if "agent_2" in documents:

        source = documents["agent_2"]

        plan = source["onboarding_plan"]

        milestones = plan["milestones"]

        total_tasks = sum(
            len(milestone["tasks"])
            for milestone in milestones
        )

        parts.append(
            f"Onboarding plan contains "
            f"{len(milestones)} milestones "
            f"and {total_tasks} tasks."
        )

        if plan.get("approved") is not True:

            parts.append(
                "Onboarding plan approval is "
                "not established."
            )

    if "agent_3" in documents:

        source = documents["agent_3"]

        progress = source["progress"]

        reported = progress.get(
            "reported_completion_percentage"
        )

        verified = progress.get(
            "verified_completion_percentage"
        )

        if (
            isinstance(reported, (int, float))
            and not isinstance(reported, bool)
            and 0 <= reported <= 100
        ):

            parts.append(
                f"Reported onboarding completion: "
                f"{reported}%."
            )

        if (
            progress.get("completion_verified") is True
            and isinstance(verified, (int, float))
            and not isinstance(verified, bool)
            and 0 <= verified <= 100
        ):

            parts.append(
                f"Upstream-reported verified onboarding "
                f"completion: {verified}%."
            )

        else:

            parts.append(
                "Verified onboarding completion "
                "is not established."
            )

        parts.append(
            f"Coordinator reports "
            f"{len(source['issues'])} issues."
        )

    if "agent_4" in documents:

        source = documents["agent_4"]

        parts.append(
            "Migration readiness: "
            f"{source['readiness_status']}."
        )

    if not parts:
        return None

    return " ".join(parts)


def build_activation_context(
    deal_id: str,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    activation_started_at: datetime | None = None,
    onboarding_completed_at: datetime | None = None,
) -> ActivationContextResult:
    """
    Build activation context from available upstream sources.

    Lifecycle timestamps must be explicitly supplied.
    They are never inferred from report generation dates.
    """

    loading = load_upstream_sources(
        deal_id,
        output_dir,
    )

    documents = loading.documents

    context = ActivationContext(
        deal_id=deal_id,
        customer_name=extract_customer_name(
            documents,
            loading.warnings,
        ),
        activation_started_at=activation_started_at,
        onboarding_completed_at=onboarding_completed_at,
        customer_goals=extract_customer_goals(
            documents
        ),
        onboarding_summary=build_onboarding_summary(
            documents
        ),
        known_dependencies=extract_dependencies(
            documents
        ),
        known_blockers=extract_blockers(
            documents
        ),
        source_references=list(
            loading.source_references.values()
        ),
    )

    return ActivationContextResult(
        context=context,
        source_loading=loading,
    )
