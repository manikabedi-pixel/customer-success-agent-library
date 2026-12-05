"""
Synthetic CRM activation scenarios.

Agent #5 - Customer Activation Agent V0.1.0

All customer identities and product usage observations
in this module are fictional test data.
"""

import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

from agents.customer_activation.schemas import (
    ActivationContext,
    ProductUsageEvidence,
    EvidenceType,
)


FIXTURE_DIR = Path(__file__).resolve().parent / "crm"

DEAL_ID = "synthetic-crm-demo-001"

CUSTOMER_NAME = "Fictional CRM Demo Customer"

ASSESSMENT_DATE = datetime(
    2026,
    12,
    5,
    12,
    0,
    tzinfo=timezone.utc,
)


def create_context(
    days_since_start=10,
):

    return ActivationContext(
        deal_id=DEAL_ID,
        customer_name=CUSTOMER_NAME,
        activation_started_at=(
            ASSESSMENT_DATE
            - timedelta(days=days_since_start)
        ),
        customer_goals=[
            "Organise fictional sales opportunities.",
            "Establish a structured sales pipeline.",
            "Improve visibility into sales activity.",
        ],
        onboarding_summary=(
            "Fictional CRM onboarding scenario "
            "created exclusively for automated testing."
        ),
        source_references=[
            "synthetic_crm_context"
        ],
    )


def create_evidence(
    evidence_id,
    evidence_key,
    evidence_type,
    value,
    days_ago,
):

    return ProductUsageEvidence(
        evidence_id=evidence_id,
        deal_id=DEAL_ID,
        evidence_key=evidence_key,
        evidence_type=evidence_type,
        value=value,
        observed_at=(
            ASSESSMENT_DATE
            - timedelta(days=days_ago)
        ),
        source="synthetic_crm_product_usage",
        source_reference=(
            f"synthetic://crm/{evidence_id}"
        ),
        verified=True,
    )


def create_crm_evidence(
    pipeline=1,
    contacts=25,
    opportunity=1,
    report=1,
):

    return [
        create_evidence(
            "CRM-E001",
            "sales_pipeline_created",
            EvidenceType.PRODUCT_EVENT,
            pipeline,
            8,
        ),
        create_evidence(
            "CRM-E002",
            "contacts_imported",
            EvidenceType.PRODUCT_METRIC,
            contacts,
            6,
        ),
        create_evidence(
            "CRM-E003",
            "qualified_opportunity_created",
            EvidenceType.PRODUCT_EVENT,
            opportunity,
            4,
        ),
        create_evidence(
            "CRM-E004",
            "pipeline_report_generated",
            EvidenceType.PRODUCT_EVENT,
            report,
            2,
        ),
    ]


def create_scenario(
    name,
    context,
    evidence,
    expected_status,
):

    return {
        "scenario_name": name,
        "description": (
            f"Fictional CRM activation scenario: {name}"
        ),
        "synthetic": True,
        "activation_definition_id": "crm_activation",
        "activation_definition_version": "1.0",
        "assessed_at": ASSESSMENT_DATE.isoformat(),
        "context": context.model_dump(mode="json"),
        "evidence": [
            item.model_dump(mode="json")
            for item in evidence
        ],
        "expected_activation_status": expected_status,
    }


def generate_scenarios():

    return {
        "crm_fully_activated": create_scenario(
            "crm_fully_activated",
            create_context(),
            create_crm_evidence(),
            "activated",
        ),
        "crm_partially_activated": create_scenario(
            "crm_partially_activated",
            create_context(),
            create_crm_evidence(
                opportunity=0,
                report=0,
            ),
            "in_progress",
        ),
        "crm_delayed_activation": create_scenario(
            "crm_delayed_activation",
            create_context(days_since_start=30),
            create_crm_evidence(
                opportunity=0,
                report=0,
            ),
            "at_risk",
        ),
        "crm_not_started": create_scenario(
            "crm_not_started",
            create_context(),
            create_crm_evidence(
                pipeline=0,
                contacts=0,
                opportunity=0,
                report=0,
            ),
            "not_started",
        ),
        "crm_missing_evidence": create_scenario(
            "crm_missing_evidence",
            create_context(),
            [],
            "not_assessable",
        ),
        "crm_optional_incomplete": create_scenario(
            "crm_optional_incomplete",
            create_context(),
            create_crm_evidence(report=0),
            "activated",
        ),
    }


def write_scenarios():

    FIXTURE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    paths = []

    for name, document in generate_scenarios().items():

        path = FIXTURE_DIR / f"{name}.json"

        path.write_text(
            json.dumps(
                document,
                indent=2,
                allow_nan=False,
            ) + "\n",
            encoding="utf-8",
        )

        paths.append(path)

    return paths


if __name__ == "__main__":

    paths = write_scenarios()

    for path in paths:

        print("Generated:", path.name)

    print("CRM synthetic scenarios:", len(paths))
