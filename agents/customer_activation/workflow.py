"""
Customer Activation Agent workflow.

Agent #5 - Customer Activation Agent V0.1.0

Coordinates deterministic intelligence,
optional AI advisory execution, application
validation and final assessment generation.
"""

from dataclasses import dataclass

from langchain_core.language_models.chat_models import (
    BaseChatModel,
)

from agents.customer_activation.schemas import (
    ActivationAssessment,
    ActivationProgress,
    ActivationStatus,
    ActivationBlocker,
    ActivationRecommendation,
    MilestoneAssessment,
    TimeToValueAssessment,
    AIAnalysisStatus,
)

from agents.customer_activation.workflow_inputs import (
    WorkflowInputs,
)

from agents.customer_activation.evidence_validator import (
    EvidenceValidationResult,
    validate_evidence,
)

from agents.customer_activation.milestone_evaluator import (
    evaluate_milestones,
)

from agents.customer_activation.activation_progress import (
    calculate_activation_progress,
)

from agents.customer_activation.time_to_value import (
    assess_time_to_value,
)

from agents.customer_activation.activation_status import (
    determine_activation_status,
)

from agents.customer_activation.blocker_detector import (
    detect_activation_blockers,
)

from agents.customer_activation.recommendation_engine import (
    generate_activation_recommendations,
)

from agents.customer_activation.llm_provider import (
    LLMConfig,
)

from agents.customer_activation.prompts import (
    build_advisory_context,
    PromptContextError,
)

from agents.customer_activation.ai_execution_policy import (
    evaluate_ai_execution_policy,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)

from agents.customer_activation.restricted_advisor import (
    run_restricted_advisory,
)

from agents.customer_activation.ai_validation import (
    AIValidationError,
    prepare_grounded_advisory_context,
)

from agents.customer_activation.report_generator import (
    generate_activation_report,
)


@dataclass
class DeterministicAssessmentResult:

    evidence_validation: EvidenceValidationResult

    assessments: list[MilestoneAssessment]

    progress: ActivationProgress

    time_to_value: TimeToValueAssessment

    activation_status: ActivationStatus

    status_rationale: str

    blockers: list[ActivationBlocker]

    recommendations: list[ActivationRecommendation]

    warnings: list[str]


@dataclass
class WorkflowAdvisoryResult:
    """
    AI advisory result and its associated
    grounded validation context.
    """

    advisor_result: AIAdvisorResult

    grounded_context: dict | None = None


def run_deterministic_assessment(
    inputs: WorkflowInputs,
) -> DeterministicAssessmentResult:
    """
    Execute authoritative deterministic intelligence.
    """

    inputs = WorkflowInputs.model_validate(
        inputs.model_dump()
    )

    evidence_validation = validate_evidence(
        evidence_items=inputs.evidence,
        context=inputs.context,
        definition=inputs.definition,
        assessed_at=inputs.assessed_at,
    )

    assessments = evaluate_milestones(
        definition=inputs.definition,
        validation_result=evidence_validation,
    )

    progress = calculate_activation_progress(
        definition=inputs.definition,
        assessments=assessments,
    )

    time_to_value = assess_time_to_value(
        context=inputs.context,
        definition=inputs.definition,
        assessments=assessments,
        assessed_at=inputs.assessed_at,
    )

    status_result = determine_activation_status(
        definition=inputs.definition,
        assessments=assessments,
        progress=progress,
        time_to_value=time_to_value,
    )

    blockers = detect_activation_blockers(
        context=inputs.context,
        definition=inputs.definition,
        assessments=assessments,
        progress=progress,
        time_to_value=time_to_value,
        activation_status=status_result.status,
        evidence_validation=evidence_validation,
    )

    recommendations = generate_activation_recommendations(
        definition=inputs.definition,
        assessments=assessments,
        progress=progress,
        time_to_value=time_to_value,
        activation_status=status_result.status,
        blockers=blockers,
    )

    return DeterministicAssessmentResult(
        evidence_validation=evidence_validation,
        assessments=assessments,
        progress=progress,
        time_to_value=time_to_value,
        activation_status=status_result.status,
        status_rationale=status_result.rationale,
        blockers=blockers,
        recommendations=recommendations,
        warnings=[
            *inputs.source_warnings,
            *evidence_validation.warnings,
        ],
    )


def prepare_workflow_advisory_context(
    inputs: WorkflowInputs,
    result: DeterministicAssessmentResult,
) -> dict:
    """
    Construct the advisory context from established
    deterministic findings and eligible references.

    Raw upstream documents and complete evidence
    validation records are not sent to the model.
    """

    advisory_context = build_advisory_context(
        context=inputs.context,
        definition=inputs.definition,
        assessments=result.assessments,
        progress=result.progress,
        time_to_value=result.time_to_value,
        activation_status=result.activation_status,
        blockers=result.blockers,
        recommendations=result.recommendations,
    )

    return prepare_grounded_advisory_context(
        advisory_context,
        result.evidence_validation,
    )


def run_workflow_ai_advisory(
    inputs: WorkflowInputs,
    result: DeterministicAssessmentResult,
    config: LLMConfig,
    model: BaseChatModel | None = None,
) -> WorkflowAdvisoryResult:
    """
    Execute optional advisory intelligence.

    Policy is evaluated before constructing
    the model-facing context.
    """

    decision = evaluate_ai_execution_policy(
        input_mode=inputs.input_mode,
        config=config,
        model_injected=model is not None,
    )

    if decision.reason_code == "ai_not_requested":

        return WorkflowAdvisoryResult(
            advisor_result=AIAdvisorResult(
                status=AIAnalysisStatus.NOT_REQUESTED,
            ),
        )

    if not decision.permitted:

        return WorkflowAdvisoryResult(
            advisor_result=AIAdvisorResult(
                status=AIAnalysisStatus.UNAVAILABLE,
                model_provider=config.provider.value,
                model_name=config.model_name,
                warnings=[
                    f"{decision.reason_code}: "
                    f"{decision.rationale}"
                ],
            ),
        )

    try:

        grounded_context = (
            prepare_workflow_advisory_context(
                inputs,
                result,
            )
        )

    except (
        PromptContextError,
        AIValidationError,
    ):

        return WorkflowAdvisoryResult(
            advisor_result=AIAdvisorResult(
                status=AIAnalysisStatus.VALIDATION_FAILED,
                model_provider=config.provider.value,
                model_name=config.model_name,
                warnings=[
                    "AI advisory context could not "
                    "be prepared or grounded."
                ],
            ),
        )

    validated = run_restricted_advisory(
        grounded_context=grounded_context,
        config=config,
        model=model,
    )

    return WorkflowAdvisoryResult(
        advisor_result=validated,
        grounded_context=grounded_context,
    )


def build_workflow_report(
    inputs: WorkflowInputs,
    result: DeterministicAssessmentResult,
    advisory: WorkflowAdvisoryResult | None = None,
) -> ActivationAssessment:
    """
    Assemble the final assessment.

    Deterministic findings and AI advisory
    intelligence remain separate.
    """

    return generate_activation_report(
        context=inputs.context,
        definition=inputs.definition,
        assessments=result.assessments,
        progress=result.progress,
        time_to_value=result.time_to_value,
        activation_status=result.activation_status,
        blockers=result.blockers,
        recommendations=result.recommendations,
        assessed_at=inputs.assessed_at,
        advisor_result=(
            advisory.advisor_result
            if advisory is not None
            else None
        ),
        grounded_context=(
            advisory.grounded_context
            if advisory is not None
            else None
        ),
        warnings=result.warnings,
        execution_id=inputs.execution_id,
    )


def run_activation_workflow(
    inputs: WorkflowInputs,
    llm_config: LLMConfig | None = None,
    model: BaseChatModel | None = None,
) -> ActivationAssessment:
    """
    Primary Customer Activation Agent entry point.

    Deterministic execution remains the default.

    AI advisory execution is optional and
    subject to application policy.

    No report files are written automatically.
    """

    inputs = WorkflowInputs.model_validate(
        inputs.model_dump()
    )

    config = (
        llm_config
        if llm_config is not None
        else LLMConfig(enabled=False)
    )

    result = run_deterministic_assessment(
        inputs
    )

    advisory = run_workflow_ai_advisory(
        inputs=inputs,
        result=result,
        config=config,
        model=model,
    )

    return build_workflow_report(
        inputs,
        result,
        advisory,
    )
