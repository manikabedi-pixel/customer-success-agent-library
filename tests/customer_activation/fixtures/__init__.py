"""
Synthetic evidence generator for Agent #5.

All customer usage observations are fictional.

This module generates reproducible activation scenarios
without connecting to external product APIs or LLMs.
"""

import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

from agents.customer_activation.schemas import (
    ActivationContext,
    EvidenceType,
    ProductUsageEvidence,
)


DEAL_ID = "synthetic-analytics-demo-001"

CUSTOMER_NAME = "Fictional Analytics Demo Customer"

ASSESSMENT_DATE = datetime(
    2026, 12, 5, 12, 0,
    tzinfo=timezone.utc,
)

FIXTURE_DIR = Path(__file__).resolve().parent


def create_context(
    days_since_start: int = 7,
) -> ActivationContext:
    """
    Create synthetic customer activation context.
    """

    return ActivationContext(
        deal_id=DEAL_ID,
        customer_name=CUSTOMER_NAME,
        activation_started_at=(
            ASSESSMENT_DATE
            - timedelta(days=days_since_start)
        ),
        customer_goals=[
            "Reduce manual reporting effort",
            "Improve visibility into business performance",
            "Enable data-driven business decisions",
        ],
        onboarding_summary=(
            "Synthetic onboarding context for an "
            "analytics SaaS customer."
        ),
        source_references=[
            "synthetic_activation_context"
        ],
    )


def create_evidence(
    evidence_id: str,
    evidence_key: str,
    value: float,
    evidence_type: EvidenceType,
    days_ago: int = 1,
    verified: bool = True,
    deal_id: str = DEAL_ID,
) -> ProductUsageEvidence:
    """
    Create an individual synthetic evidence observation.
    """

    return ProductUsageEvidence(
        evidence_id=evidence_id,
        deal_id=deal_id,
        evidence_type=evidence_type,
        evidence_key=evidence_key,
        value=value,
        observed_at=(
            ASSESSMENT_DATE
            - timedelta(days=days_ago)
        ),
        source="synthetic_product_usage",
        source_reference=(
            f"synthetic://activation/{evidence_id}"
        ),
        verified=verified,
    )


def create_analytics_evidence(
    data_source: float = 1,
    dashboard: float = 1,
    business_value: float = 1,
    team_members: float = 3,
) -> list[ProductUsageEvidence]:
    """
    Create evidence matching the analytics activation
    definition.
    """

    return [
        create_evidence(
            evidence_id="E001",
            evidence_key="data_source_connected",
            value=data_source,
            evidence_type=EvidenceType.PRODUCT_EVENT,
            days_ago=5,
        ),
        create_evidence(
            evidence_id="E002",
            evidence_key="dashboard_published",
            value=dashboard,
            evidence_type=EvidenceType.PRODUCT_EVENT,
            days_ago=3,
        ),
        create_evidence(
            evidence_id="E003",
            evidence_key="first_business_value_confirmed",
            value=business_value,
            evidence_type=EvidenceType.MANUAL_CONFIRMATION,
            days_ago=2,
        ),
        create_evidence(
            evidence_id="E004",
            evidence_key="additional_team_members_invited",
            value=team_members,
            evidence_type=EvidenceType.PRODUCT_METRIC,
            days_ago=1,
        ),
    ]


def create_scenario(
    name: str,
    context: ActivationContext,
    evidence: list[ProductUsageEvidence],
    expected_status: str | None,
    description: str,
) -> dict:
    """
    Assemble a reproducible synthetic test scenario.

    Expected results are test metadata and must not
    be supplied to the assessment engine or LLM.
    """

    return {
        "scenario_name": name,
        "description": description,
        "synthetic": True,
        "activation_definition_id": "analytics_activation",
        "activation_definition_version": "1.0",
        "assessed_at": ASSESSMENT_DATE.isoformat(),
        "context": context.model_dump(mode="json"),
        "evidence": [
            item.model_dump(mode="json")
            for item in evidence
        ],
        "expected_activation_status": expected_status,
    }


def generate_scenarios() -> dict[str, dict]:
    """
    Generate all supported synthetic scenarios.
    """

    scenarios = {}

    # Scenario 1: Fully activated

    scenarios["fully_activated"] = create_scenario(
        name="fully_activated",
        context=create_context(),
        evidence=create_analytics_evidence(),
        expected_status="activated",
        description=(
            "All required and optional milestones "
            "have verified supporting evidence."
        ),
    )

    # Scenario 2: Partially activated

    scenarios["partially_activated"] = create_scenario(
        name="partially_activated",
        context=create_context(),
        evidence=create_analytics_evidence(
            dashboard=0,
            business_value=0,
            team_members=1,
        ),
        expected_status="in_progress",
        description=(
            "Data source connected, but dashboard "
            "publication and business value remain unmet."
        ),
    )

    # Scenario 3: Delayed activation

    scenarios["delayed_activation"] = create_scenario(
        name="delayed_activation",
        context=create_context(days_since_start=21),
        evidence=create_analytics_evidence(
            dashboard=0,
            business_value=0,
            team_members=1,
        ),
        expected_status="at_risk",
        description=(
            "Required milestones remain unmet beyond "
            "the configured 14-day activation target."
        ),
    )

    # Scenario 4: Confirmed no activity

    scenarios["not_started"] = create_scenario(
        name="not_started",
        context=create_context(),
        evidence=create_analytics_evidence(
            data_source=0,
            dashboard=0,
            business_value=0,
            team_members=0,
        ),
        expected_status="not_started",
        description=(
            "Explicit synthetic observations confirm "
            "that no activation milestones have been met."
        ),
    )

    # Scenario 5: Missing evidence

    scenarios["missing_evidence"] = create_scenario(
        name="missing_evidence",
        context=create_context(),
        evidence=[],
        expected_status="not_assessable",
        description=(
            "Customer context exists, but product "
            "usage evidence is unavailable."
        ),
    )

    # Scenario 6: Unverified evidence

    unverified = create_analytics_evidence()

    for item in unverified:
        item.verified = False

    scenarios["unverified_evidence"] = create_scenario(
        name="unverified_evidence",
        context=create_context(),
        evidence=unverified,
        expected_status="not_assessable",
        description=(
            "Positive observations exist but have "
            "not been verified."
        ),
    )

    # Scenario 7: Incorrect customer evidence

    incorrect_customer = create_analytics_evidence()

    for item in incorrect_customer:
        item.deal_id = "synthetic-analytics-other-001"

    scenarios["incorrect_customer"] = create_scenario(
        name="incorrect_customer",
        context=create_context(),
        evidence=incorrect_customer,
        expected_status="not_assessable",
        description=(
            "Evidence belongs to a different customer."
        ),
    )

    # Scenario 8: Future-dated evidence

    future_evidence = create_analytics_evidence()

    for item in future_evidence:
        item.observed_at = (
            ASSESSMENT_DATE + timedelta(days=2)
        )

    scenarios["future_dated_evidence"] = create_scenario(
        name="future_dated_evidence",
        context=create_context(),
        evidence=future_evidence,
        expected_status="not_assessable",
        description=(
            "Evidence timestamps occur after the "
            "assessment timestamp."
        ),
    )

    # Scenario 9: Conflicting evidence

    conflicting = create_analytics_evidence()

    conflicting.append(
        create_evidence(
            evidence_id="E005",
            evidence_key="dashboard_published",
            value=0,
            evidence_type=EvidenceType.PRODUCT_EVENT,
            days_ago=3,
        )
    )

    scenarios["conflicting_evidence"] = create_scenario(
        name="conflicting_evidence",
        context=create_context(),
        evidence=conflicting,
        expected_status="in_progress",
        description=(
            "Two verified observations for the same "
            "milestone and timestamp disagree."
        ),
    )

    # Scenario 10: Optional milestone incomplete

    scenarios["optional_milestone_incomplete"] = (
        create_scenario(
            name="optional_milestone_incomplete",
            context=create_context(),
            evidence=create_analytics_evidence(
                team_members=0,
            ),
            expected_status="activated",
            description=(
                "All required milestones are met, "
                "but an optional milestone remains unmet."
            ),
        )
    )

    return scenarios


def write_scenarios(
    output_dir: Path = FIXTURE_DIR,
) -> list[Path]:
    """
    Write synthetic scenarios to JSON files.
    """

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    written_files = []

    for name, scenario in generate_scenarios().items():

        path = output_dir / f"{name}.json"

        path.write_text(
            json.dumps(
                scenario,
                indent=2,
                allow_nan=False,
            ) + "\n",
            encoding="utf-8",
        )

        written_files.append(path)

    return written_files


def main():

    files = write_scenarios()

    print("=" * 60)
    print("SYNTHETIC ACTIVATION EVIDENCE GENERATOR")
    print("=" * 60)

    for path in files:
        print(f"Generated: {path.name}")

    print()
    print(f"Total scenarios generated: {len(files)}")
    print("All generated evidence is synthetic.")
    print("No external API calls were made.")


if __name__ == "__main__":
    main()