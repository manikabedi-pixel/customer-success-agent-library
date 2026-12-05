"""
Tests for upstream source integration.
"""

import json

from datetime import datetime, timezone

import pytest

from agents.customer_activation.source_loader import (
    SourceLoaderError,
    get_source_paths,
    read_json_document,
    load_upstream_sources,
    build_activation_context,
)


DEAL_ID = "synthetic-analytics-demo-001"


@pytest.fixture
def upstream_documents():

    return {
        "agent_1": {
            "deal": {
                "deal_id": DEAL_ID,
            },
            "customer": {
                "name": "Fictional Analytics Demo Customer",
            },
            "sales_intelligence": [
                {
                    "category": "business_objective",
                    "value": "Consolidate reporting",
                    "status": "confirmed",
                    "requires_verification": False,
                },
                {
                    "category": "business_objective",
                    "value": "Executive dashboards",
                    "status": "customer_requested",
                    "requires_verification": True,
                },
                {
                    "category": "integration",
                    "value": "Salesforce integration requested",
                    "requires_verification": True,
                },
            ],
            "missing_information": [
                "Technical owner not identified"
            ],
            "onboarding_risks": [
                {
                    "description": "Integration scope unclear",
                }
            ],
        },
        "agent_2": {
            "agent": "onboarding_planning",
            "deal_id": DEAL_ID,
            "customer_name": "Fictional Analytics Demo Customer",
            "onboarding_plan": {
                "deal_id": DEAL_ID,
                "objectives": [
                    "Consolidate reporting",
                    "Executive dashboards",
                ],
                "milestones": [
                    {
                        "milestone_id": "M001",
                        "tasks": [
                            {
                                "task_id": "T001",
                                "dependencies": [],
                                "status": "proposed",
                            }
                        ],
                    }
                ],
                "missing_information": [
                    "Technical owner not identified"
                ],
                "unresolved_questions": [],
                "approved": False,
            },
            "planning_assessment": {
                "deal_id": DEAL_ID,
                "onboarding_risks": [],
            },
        },
        "agent_3": {
            "agent": "onboarding_coordinator",
            "deal_id": DEAL_ID,
            "customer_name": "Fictional Analytics Demo Customer",
            "progress": {
                "deal_id": DEAL_ID,
                "reported_completion_percentage": 0.0,
                "verified_completion_percentage": None,
                "completion_verified": False,
            },
            "readiness": {
                "deal_id": DEAL_ID,
                "missing_owners": ["T001"],
                "missing_dates": ["T001"],
            },
            "issues": [
                {
                    "task_id": "T001",
                    "issue_type": "missing_owner",
                    "description": "Task has no owner.",
                },
                {
                    "task_id": "T001",
                    "issue_type": "missing_due_date",
                    "description": "Task has no due date.",
                },
            ],
        },
        "agent_4": {
            "agent": "customer_data_migration",
            "deal_id": DEAL_ID,
            "customer_name": "Fictional Analytics Demo Customer",
            "readiness_status": "scope_not_established",
            "requirements": [],
            "risks": [
                {
                    "description": "Migration scope unclear",
                    "status": "open",
                    "verified": False,
                }
            ],
            "migration_authorized": False,
        },
    }


def write_documents(
    output_dir,
    documents,
):

    paths = get_source_paths(
        DEAL_ID,
        output_dir,
    )

    for source_name, document in documents.items():

        path = paths[source_name]

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_text(
            json.dumps(document),
            encoding="utf-8",
        )

    return paths


def test_source_paths(tmp_path):

    paths = get_source_paths(
        DEAL_ID, tmp_path
    )

    assert len(paths) == 4

    assert paths["agent_1"].name == (
        f"hubspot_handoff_{DEAL_ID}.json"
    )


def test_invalid_deal_id(tmp_path):

    with pytest.raises(SourceLoaderError):

        get_source_paths(
            "../another_customer",
            tmp_path,
        )


def test_load_all_sources(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert len(result.loaded_sources) == 4

    assert result.missing_sources == []

    assert result.invalid_sources == []


def test_missing_sources(tmp_path):

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert len(result.missing_sources) == 4

    assert result.documents == {}

    assert len(result.warnings) == 4


def test_partial_source_availability(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path,
        {
            "agent_1": upstream_documents["agent_1"]
        },
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert result.loaded_sources == ["agent_1"]

    assert len(result.missing_sources) == 3


def test_invalid_json(
    tmp_path,
    upstream_documents,
):

    paths = write_documents(
        tmp_path, upstream_documents
    )

    paths["agent_2"].write_text(
        "{invalid json",
        encoding="utf-8",
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_2" in result.invalid_sources

    assert "agent_2" not in result.documents

    assert len(result.loaded_sources) == 3


def test_non_object_json(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_text("[]", encoding="utf-8")

    with pytest.raises(SourceLoaderError):

        read_json_document(path)


def test_wrong_handoff_deal(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_1"]["deal"][
        "deal_id"
    ] = "another_customer"

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_1" in result.invalid_sources

    assert "agent_1" not in result.documents


def test_wrong_top_level_deal(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_4"][
        "deal_id"
    ] = "another_customer"

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_4" in result.invalid_sources


def test_wrong_nested_deal(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_2"][
        "onboarding_plan"
    ]["deal_id"] = "another_customer"

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_2" in result.invalid_sources


def test_missing_required_structure(
    tmp_path,
    upstream_documents,
):

    del upstream_documents["agent_3"]["progress"]

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_3" in result.invalid_sources


def test_wrong_agent_identity(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_4"][
        "agent"
    ] = "unknown_agent"

    write_documents(
        tmp_path, upstream_documents
    )

    result = load_upstream_sources(
        DEAL_ID, tmp_path
    )

    assert "agent_4" in result.invalid_sources


def test_build_activation_context(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    result = build_activation_context(
        DEAL_ID, tmp_path
    )

    context = result.context

    assert context.deal_id == DEAL_ID

    assert context.customer_name == (
        "Fictional Analytics Demo Customer"
    )

    assert len(context.source_references) == 4


def test_goals_preserve_uncertainty(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert context.customer_goals == [
        "Consolidate reporting",
        "Unconfirmed objective: Executive dashboards",
    ]


def test_dependencies_extracted(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert any(
        "Salesforce" in item
        for item in context.known_dependencies
    )

    assert any(
        "scope_not_established" in item
        for item in context.known_dependencies
    )


def test_coordination_issues_extracted(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert any(
        "no assigned owner" in item
        for item in context.known_blockers
    )

    assert any(
        "no due date" in item
        for item in context.known_blockers
    )


def test_duplicate_missing_information_removed(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert context.known_blockers.count(
        "Reported missing information: "
        "Technical owner not identified"
    ) == 1


def test_onboarding_completion_not_inferred(
    tmp_path,
    upstream_documents,
):

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert context.onboarding_completed_at is None

    assert (
        "Verified onboarding completion "
        "is not established"
        in context.onboarding_summary
    )


def test_activation_start_not_inferred(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_1"][
        "generated_at"
    ] = "2026-11-20T14:10:55+00:00"

    write_documents(
        tmp_path, upstream_documents
    )

    context = build_activation_context(
        DEAL_ID, tmp_path
    ).context

    assert context.activation_started_at is None


def test_explicit_activation_start(tmp_path):

    started_at = datetime(
        2026, 11, 28,
        tzinfo=timezone.utc,
    )

    context = build_activation_context(
        DEAL_ID,
        tmp_path,
        activation_started_at=started_at,
    ).context

    assert context.activation_started_at == started_at


def test_customer_name_conflict(
    tmp_path,
    upstream_documents,
):

    upstream_documents["agent_4"][
        "customer_name"
    ] = "Different Customer Name"

    write_documents(
        tmp_path, upstream_documents
    )

    result = build_activation_context(
        DEAL_ID, tmp_path
    )

    assert any(
        "Customer names differ" in warning
        for warning in result.source_loading.warnings
    )


def test_context_without_upstream_sources(tmp_path):

    result = build_activation_context(
        DEAL_ID, tmp_path
    )

    assert result.context.deal_id == DEAL_ID

    assert result.context.customer_name is None

    assert result.context.customer_goals == []

    assert result.context.source_references == []

    assert len(
        result.source_loading.missing_sources
    ) == 4
