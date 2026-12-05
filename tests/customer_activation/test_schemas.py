"""
Unit tests for Customer Activation Agent data contracts.
"""

from datetime import datetime, timedelta, timezone

import pytest

from pydantic import ValidationError

from agents.customer_activation.schemas import (
    ActivationAssessment,
    ActivationBlocker,
    ActivationContext,
    ActivationDefinition,
    ActivationMilestone,
    ActivationProgress,
    ActivationRecommendation,
    ActivationStatus,
    AIActivationAnalysis,
    AIActivationInsight,
    AIAnalysisStatus,
    EvidenceType,
    ExecutionMetadata,
    ExecutionMode,
    MilestoneAssessment,
    MilestoneStatus,
    ProductUsageEvidence,
    TimeToValueAssessment,
)


NOW = datetime(
    2026, 12, 5, 12, 0,
    tzinfo=timezone.utc,
)

DEAL_ID = "synthetic-analytics-demo-001"


# =========================================================
# FIXTURES
# =========================================================


@pytest.fixture
def milestone():

    return ActivationMilestone(
        milestone_id="M001",
        name="Create first dashboard",
        evidence_type=EvidenceType.PRODUCT_EVENT,
        evidence_key="dashboard_created",
        threshold=1,
    )


@pytest.fixture
def activation_definition(milestone):

    return ActivationDefinition(
        activation_definition_id="analytics_activation_v1",
        product_name="Synthetic Analytics Platform",
        target_days_to_activation=14,
        milestones=[milestone],
    )


@pytest.fixture
def evidence():

    return ProductUsageEvidence(
        evidence_id="E001",
        deal_id=DEAL_ID,
        evidence_type=EvidenceType.PRODUCT_EVENT,
        evidence_key="dashboard_created",
        value=1,
        observed_at=NOW,
        source="synthetic_product_usage",
        verified=True,
    )


@pytest.fixture
def progress():

    return ActivationProgress(
        total_milestones=1,
        met_milestones=1,
        not_met_milestones=0,
        unknown_milestones=0,
        required_milestones=1,
        required_milestones_met=1,
        completion_percentage=100,
        evidence_coverage_percentage=100,
        all_required_milestones_met=True,
    )


@pytest.fixture
def time_to_value():

    return TimeToValueAssessment(
        activation_started_at=NOW - timedelta(days=5),
        activated_at=NOW,
        assessed_at=NOW,
        target_days_to_activation=14,
        elapsed_days=5,
        actual_time_to_value_days=5,
        target_exceeded=False,
        rationale="Activation achieved within target.",
    )


# =========================================================
# ACTIVATION DEFINITION TESTS
# =========================================================


def test_valid_activation_definition(
    activation_definition,
):

    assert activation_definition.target_days_to_activation == 14

    assert len(activation_definition.milestones) == 1


def test_negative_activation_target_rejected(milestone):

    with pytest.raises(ValidationError):

        ActivationDefinition(
            activation_definition_id="A001",
            product_name="Test Product",
            target_days_to_activation=-5,
            milestones=[milestone],
        )


def test_empty_milestones_rejected():

    with pytest.raises(ValidationError):

        ActivationDefinition(
            activation_definition_id="A001",
            product_name="Test Product",
            target_days_to_activation=14,
            milestones=[],
        )


def test_duplicate_milestone_ids_rejected(milestone):

    with pytest.raises(ValidationError):

        ActivationDefinition(
            activation_definition_id="A001",
            product_name="Test Product",
            target_days_to_activation=14,
            milestones=[milestone, milestone],
        )


def test_required_milestone_must_exist(milestone):

    optional_milestone = milestone.model_copy(
        update={"required": False}
    )

    with pytest.raises(ValidationError):

        ActivationDefinition(
            activation_definition_id="A001",
            product_name="Test Product",
            target_days_to_activation=14,
            milestones=[optional_milestone],
        )


def test_invalid_milestone_weight_rejected():

    with pytest.raises(ValidationError):

        ActivationMilestone(
            milestone_id="M001",
            name="Create dashboard",
            evidence_type=EvidenceType.PRODUCT_EVENT,
            evidence_key="dashboard_created",
            weight=0,
        )


# =========================================================
# EVIDENCE TESTS
# =========================================================


def test_valid_product_usage_evidence(evidence):

    assert evidence.verified is True

    assert evidence.value == 1

    assert evidence.deal_id == DEAL_ID


def test_evidence_unverified_by_default():

    evidence = ProductUsageEvidence(
        evidence_id="E001",
        deal_id=DEAL_ID,
        evidence_type=EvidenceType.PRODUCT_EVENT,
        evidence_key="dashboard_created",
        value=1,
        observed_at=NOW,
        source="synthetic",
    )

    assert evidence.verified is False


def test_naive_evidence_timestamp_rejected():

    with pytest.raises(ValidationError):

        ProductUsageEvidence(
            evidence_id="E001",
            deal_id=DEAL_ID,
            evidence_type=EvidenceType.PRODUCT_EVENT,
            evidence_key="dashboard_created",
            value=1,
            observed_at=datetime(2026, 12, 5),
            source="synthetic",
        )


def test_non_finite_evidence_rejected():

    with pytest.raises(ValidationError):

        ProductUsageEvidence(
            evidence_id="E001",
            deal_id=DEAL_ID,
            evidence_type=EvidenceType.PRODUCT_METRIC,
            evidence_key="usage_count",
            value=float("nan"),
            observed_at=NOW,
            source="synthetic",
        )


# =========================================================
# CUSTOMER CONTEXT TESTS
# =========================================================


def test_activation_context_defaults():

    context = ActivationContext(
        deal_id=DEAL_ID,
        customer_name="Fictional Analytics Demo Customer",
    )

    assert context.customer_goals == []

    assert context.known_blockers == []

    assert context.activation_started_at is None


# =========================================================
# MILESTONE ASSESSMENT TESTS
# =========================================================


def test_unknown_milestone_without_evidence():

    assessment = MilestoneAssessment(
        milestone_id="M001",
        milestone_name="Create dashboard",
        required=True,
        weight=1,
        threshold=1,
        rationale="Product usage evidence unavailable.",
    )

    assert assessment.status == MilestoneStatus.UNKNOWN


def test_met_milestone_requires_evidence():

    with pytest.raises(ValidationError):

        MilestoneAssessment(
            milestone_id="M001",
            milestone_name="Create dashboard",
            required=True,
            weight=1,
            threshold=1,
            observed_value=1,
            status=MilestoneStatus.MET,
            rationale="Dashboard created.",
        )


def test_not_met_milestone_requires_evidence():

    with pytest.raises(ValidationError):

        MilestoneAssessment(
            milestone_id="M001",
            milestone_name="Create dashboard",
            required=True,
            weight=1,
            threshold=1,
            observed_value=0,
            status=MilestoneStatus.NOT_MET,
            rationale="Dashboard not created.",
        )


def test_valid_met_milestone():

    assessment = MilestoneAssessment(
        milestone_id="M001",
        milestone_name="Create dashboard",
        required=True,
        weight=1,
        threshold=1,
        observed_value=1,
        status=MilestoneStatus.MET,
        evidence_ids=["E001"],
        achieved_at=NOW,
        rationale="Verified dashboard creation event.",
    )

    assert assessment.status == MilestoneStatus.MET


# =========================================================
# ACTIVATION PROGRESS TESTS
# =========================================================


def test_valid_activation_progress(progress):

    assert progress.completion_percentage == 100

    assert progress.all_required_milestones_met is True


def test_invalid_completion_percentage_rejected():

    with pytest.raises(ValidationError):

        ActivationProgress(
            total_milestones=1,
            met_milestones=1,
            not_met_milestones=0,
            unknown_milestones=0,
            required_milestones=1,
            required_milestones_met=1,
            completion_percentage=150,
            evidence_coverage_percentage=100,
            all_required_milestones_met=True,
        )


def test_inconsistent_milestone_counts_rejected():

    with pytest.raises(ValidationError):

        ActivationProgress(
            total_milestones=5,
            met_milestones=2,
            not_met_milestones=1,
            unknown_milestones=1,
            required_milestones=3,
            required_milestones_met=2,
            completion_percentage=40,
            evidence_coverage_percentage=60,
        )


def test_unknown_milestones_are_supported():

    progress = ActivationProgress(
        total_milestones=5,
        met_milestones=3,
        not_met_milestones=0,
        unknown_milestones=2,
        required_milestones=5,
        required_milestones_met=3,
        completion_percentage=60,
        evidence_coverage_percentage=60,
    )

    assert progress.unknown_milestones == 2

    assert progress.all_required_milestones_met is False


# =========================================================
# TIME TO VALUE TESTS
# =========================================================


def test_valid_time_to_value(time_to_value):

    assert time_to_value.actual_time_to_value_days == 5

    assert time_to_value.target_exceeded is False


def test_activation_before_start_rejected():

    with pytest.raises(ValidationError):

        TimeToValueAssessment(
            activation_started_at=NOW,
            activated_at=NOW - timedelta(days=1),
            assessed_at=NOW,
            target_days_to_activation=14,
            rationale="Invalid activation chronology.",
        )


def test_missing_time_to_value_supported():

    assessment = TimeToValueAssessment(
        assessed_at=NOW,
        target_days_to_activation=14,
        rationale="Activation start date unavailable.",
    )

    assert assessment.elapsed_days is None

    assert assessment.actual_time_to_value_days is None

    assert assessment.target_exceeded is None


# =========================================================
# GOVERNANCE TESTS
# =========================================================


def test_blocker_requires_human_review():

    blocker = ActivationBlocker(
        blocker_id="B001",
        category="technical",
        description="Product integration incomplete.",
    )

    assert blocker.requires_human_review is True

    assert blocker.verified is False


def test_recommendation_not_authorized():

    recommendation = ActivationRecommendation(
        recommendation_id="R001",
        title="Review activation barriers",
        description="Investigate missing usage evidence.",
        rationale="Evidence coverage is incomplete.",
    )

    assert recommendation.action_authorized is False

    assert recommendation.requires_human_review is True


def test_authorized_recommendation_rejected():

    with pytest.raises(ValidationError):

        ActivationRecommendation(
            recommendation_id="R001",
            title="Contact customer",
            description="Send customer an email.",
            rationale="Activation delayed.",
            action_authorized=True,
        )


def test_human_review_cannot_be_disabled():

    with pytest.raises(ValidationError):

        ActivationRecommendation(
            recommendation_id="R001",
            title="Review activation",
            description="Investigate activation progress.",
            rationale="Missing evidence.",
            requires_human_review=False,
        )


# =========================================================
# AI OUTPUT TESTS
# =========================================================


def test_ai_insight_is_unverified():

    insight = AIActivationInsight(
        insight_id="I001",
        category="engagement",
        description="Customer may require additional training.",
        rationale="Several activation milestones remain unknown.",
    )

    assert insight.verified is False

    assert insight.requires_human_review is True


def test_ai_cannot_override_activation_status():

    with pytest.raises(ValidationError):

        AIActivationAnalysis(
            summary="Customer activation assessment.",
            activation_status="activated",
        )


def test_valid_ai_analysis():

    analysis = AIActivationAnalysis(
        summary="Further investigation is recommended.",
        clarification_questions=[
            "Has the customer completed initial training?"
        ],
    )

    assert len(analysis.clarification_questions) == 1


# =========================================================
# EXECUTION METADATA TESTS
# =========================================================


def test_execution_metadata_defaults():

    metadata = ExecutionMetadata(
        execution_id="EXEC001",
        assessed_at=NOW,
    )

    assert metadata.execution_mode == ExecutionMode.DETERMINISTIC

    assert (
        metadata.ai_analysis_status
        == AIAnalysisStatus.NOT_REQUESTED
    )


# =========================================================
# FINAL ASSESSMENT TESTS
# =========================================================


def test_final_assessment(progress, time_to_value):

    assessment = ActivationAssessment(
        deal_id=DEAL_ID,
        customer_name="Fictional Analytics Demo Customer",
        activation_definition_id="A001",
        activation_definition_version="1.0",
        activation_status=ActivationStatus.ACTIVATED,
        status_rationale="Required milestones achieved.",
        progress=progress,
        time_to_value=time_to_value,
        metadata=ExecutionMetadata(
            execution_id="EXEC001",
            assessed_at=NOW,
        ),
    )

    assert assessment.activation_status == ActivationStatus.ACTIVATED

    assert assessment.action_authorized is False

    assert assessment.requires_human_review is True


def test_activated_status_requires_completion(
    time_to_value,
):

    progress = ActivationProgress(
        total_milestones=2,
        met_milestones=1,
        not_met_milestones=0,
        unknown_milestones=1,
        required_milestones=2,
        required_milestones_met=1,
        completion_percentage=50,
        evidence_coverage_percentage=50,
    )

    with pytest.raises(ValidationError):

        ActivationAssessment(
            deal_id=DEAL_ID,
            activation_definition_id="A001",
            activation_definition_version="1.0",
            activation_status=ActivationStatus.ACTIVATED,
            status_rationale="Incorrect activation claim.",
            progress=progress,
            time_to_value=time_to_value,
            metadata=ExecutionMetadata(
                execution_id="EXEC001",
                assessed_at=NOW,
            ),
        )


def test_json_serialization(progress, time_to_value):

    assessment = ActivationAssessment(
        deal_id=DEAL_ID,
        activation_definition_id="A001",
        activation_definition_version="1.0",
        activation_status=ActivationStatus.ACTIVATED,
        status_rationale="Required milestones achieved.",
        progress=progress,
        time_to_value=time_to_value,
        metadata=ExecutionMetadata(
            execution_id="EXEC001",
            assessed_at=NOW,
        ),
    )

    json_output = assessment.model_dump_json()

    restored = ActivationAssessment.model_validate_json(
        json_output
    )

    assert restored == assessment