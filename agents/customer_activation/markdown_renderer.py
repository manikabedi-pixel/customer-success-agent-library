"""
Human-readable activation assessment rendering.

Agent #5 - Customer Activation Agent V0.1.0

Renders established assessment values without
recalculating business findings.
"""

from html import escape
from pathlib import Path

from agents.customer_activation.schemas import (
    ActivationAssessment,
)


def display(value) -> str:
    """
    Format a value for human-readable reporting.
    """

    if value is None:

        return "Not established"

    if isinstance(value, bool):

        return "Yes" if value else "No"

    if hasattr(value, "isoformat"):

        return value.isoformat()

    if hasattr(value, "value"):

        return str(value.value)

    return str(value)


def safe_text(value) -> str:
    """
    Reduce unintended Markdown and HTML rendering
    from externally supplied text.
    """

    text = escape(
        display(value),
        quote=False,
    )

    text = " ".join(text.splitlines())

    for character in (
        "\\",
        "`",
        "*",
        "_",
        "[",
        "]",
        "|",
        "#",
        "!",
        "~",
    ):

        text = text.replace(
            character,
            "\\" + character,
        )

    return text


def format_references(values: list[str]) -> str:

    if not values:

        return "None supplied"

    return ", ".join(
        safe_text(value)
        for value in values
    )


def render_activation_markdown(
    report: ActivationAssessment,
) -> str:
    """
    Render the validated assessment as Markdown.
    """

    report = ActivationAssessment.model_validate(
        report.model_dump()
    )

    lines = []

    def add(text=""):

        lines.append(text)

    add("# Customer Activation Assessment Report")
    add()

    add("> Human review required. No external actions authorised.")
    add()

    add("## 1. Executive Summary")
    add()

    add(
        f"- **Customer:** "
        f"{safe_text(report.customer_name)}"
    )

    add(
        f"- **Deal ID:** "
        f"{safe_text(report.deal_id)}"
    )

    add(
        f"- **Activation status:** "
        f"{report.activation_status.value.upper()}"
    )

    add(
        f"- **Weighted completion:** "
        f"{report.progress.completion_percentage:.2f}%"
    )

    add(
        f"- **Evidence coverage:** "
        f"{report.progress.evidence_coverage_percentage:.2f}%"
    )

    add(
        f"- **Execution mode:** "
        f"{safe_text(report.metadata.execution_mode)}"
    )

    add()

    add(safe_text(report.status_rationale))
    add()

    add(
        "Activation is assessed against the configured "
        "milestone definition. It does not independently "
        "establish sustained adoption, customer health "
        "or realised long-term business value."
    )

    add()

    add("## 2. Assessment Information")
    add()

    add(
        f"- **Activation definition:** "
        f"{safe_text(report.activation_definition_id)}"
    )

    add(
        f"- **Definition version:** "
        f"{safe_text(report.activation_definition_version)}"
    )

    add(
        f"- **Assessed at:** "
        f"{safe_text(report.metadata.assessed_at)}"
    )

    add()

    add("## 3. Activation Milestone Scorecard")
    add()

    add(
        "| ID | Milestone | Required | Status | "
        "Observed value | Threshold | Weight |"
    )

    add(
        "|---|---|---|---|---:|---:|---:|"
    )

    for item in report.milestone_assessments:

        add(
            f"| {safe_text(item.milestone_id)} "
            f"| {safe_text(item.milestone_name)} "
            f"| {display(item.required)} "
            f"| {item.status.value.upper()} "
            f"| {safe_text(item.observed_value)} "
            f"| {safe_text(item.threshold)} "
            f"| {safe_text(item.weight)} |"
        )

    add()

    add("### Milestone Evidence and Rationale")
    add()

    for item in report.milestone_assessments:

        add(
            f"**{safe_text(item.milestone_id)} — "
            f"{safe_text(item.milestone_name)}**"
        )

        add()

        add(
            f"- Assessment: "
            f"{safe_text(item.rationale)}"
        )

        add(
            f"- Evidence references: "
            f"{format_references(item.evidence_ids)}"
        )

        add(
            f"- Achievement timestamp: "
            f"{safe_text(item.achieved_at)}"
        )

        add()

    add("## 4. Activation Progress")
    add()

    progress = report.progress

    add("| Metric | Value |")
    add("|---|---:|")

    metrics = [
        ("Total milestones", progress.total_milestones),
        ("Met milestones", progress.met_milestones),
        ("Not met milestones", progress.not_met_milestones),
        ("Unknown milestones", progress.unknown_milestones),
        ("Required milestones", progress.required_milestones),
        ("Required milestones met", progress.required_milestones_met),
        (
            "Weighted completion",
            f"{progress.completion_percentage:.2f}%",
        ),
        (
            "Evidence coverage",
            f"{progress.evidence_coverage_percentage:.2f}%",
        ),
        (
            "All required milestones met",
            progress.all_required_milestones_met,
        ),
    ]

    for label, value in metrics:

        add(
            f"| {label} | {safe_text(value)} |"
        )

    add()

    add(
        "Unknown milestone status represents insufficient "
        "or inconclusive evidence, not confirmed inactivity."
    )

    add()

    add("## 5. Time-to-Value Assessment")
    add()

    ttv = report.time_to_value

    add("| Metric | Value |")
    add("|---|---|")

    timing = [
        ("Activation started", ttv.activation_started_at),
        ("Observed activation timestamp", ttv.activated_at),
        ("Target days", ttv.target_days_to_activation),
        ("Elapsed days", ttv.elapsed_days),
        ("Actual Time-to-Value days", ttv.actual_time_to_value_days),
        ("Target exceeded", ttv.target_exceeded),
    ]

    for label, value in timing:

        add(
            f"| {label} | {safe_text(value)} |"
        )

    add()
    add(safe_text(ttv.rationale))
    add()

    add("## 6. Activation Blockers")
    add()

    if not report.blockers:

        add(
            "No blockers identified by the configured "
            "assessment rules."
        )

        add()

    for blocker in report.blockers:

        add(
            f"### {safe_text(blocker.blocker_id)}"
        )

        add()

        add(
            f"- **Category:** "
            f"{safe_text(blocker.category)}"
        )

        add(
            f"- **Severity:** "
            f"{safe_text(blocker.severity)}"
        )

        add(
            f"- **Finding verified:** "
            f"{display(blocker.verified)}"
        )

        add(
            f"- **Description:** "
            f"{safe_text(blocker.description)}"
        )

        add(
            f"- **Related milestones:** "
            f"{format_references(blocker.related_milestone_ids)}"
        )

        add(
            f"- **Evidence references:** "
            f"{format_references(blocker.evidence_ids)}"
        )

        add(
            f"- **Source references:** "
            f"{format_references(blocker.source_references)}"
        )

        add("- **Human review required:** Yes")
        add()

    add("## 7. Deterministic Recommendations")
    add()

    if not report.recommendations:

        add("No deterministic recommendations generated.")
        add()

    for recommendation in report.recommendations:

        render_recommendation(
            recommendation,
            add,
        )

    add("## 8. AI Advisory Intelligence")
    add()

    add(
        f"**AI analysis status:** "
        f"{safe_text(report.metadata.ai_analysis_status)}"
    )

    add()

    if report.ai_analysis is None:

        add(
            "No validated AI advisory analysis is "
            "included in this assessment."
        )

        add()

    else:

        analysis = report.ai_analysis

        add(
            "> AI-generated insights are unverified "
            "hypotheses requiring human review."
        )

        add()

        add("### Contextual Summary")
        add()
        add(safe_text(analysis.summary))
        add()

        add("### AI Insights")
        add()

        if not analysis.insights:

            add("No AI insights supplied.")
            add()

        for insight in analysis.insights:

            add(
                f"**{safe_text(insight.insight_id)} — "
                f"{safe_text(insight.category)}**"
            )

            add()

            add(
                f"- Description: "
                f"{safe_text(insight.description)}"
            )

            add(
                f"- Rationale: "
                f"{safe_text(insight.rationale)}"
            )

            add(
                f"- Uncertainty: "
                f"{safe_text(insight.uncertainty)}"
            )

            add(
                f"- Evidence references: "
                f"{format_references(insight.evidence_ids)}"
            )

            add(
                f"- Source references: "
                f"{format_references(insight.source_references)}"
            )

            add("- Verified: No")
            add("- Human review required: Yes")
            add()

        add("### AI Recommendations")
        add()

        if not analysis.recommendations:

            add("No AI recommendations supplied.")
            add()

        for recommendation in analysis.recommendations:

            render_recommendation(
                recommendation,
                add,
            )

        add("### Clarification Questions")
        add()

        for question in analysis.clarification_questions:

            add(f"- {safe_text(question)}")

        if not analysis.clarification_questions:

            add("No clarification questions supplied.")

        add()

        add("### AI Analysis Limitations")
        add()

        for limitation in analysis.limitations:

            add(f"- {safe_text(limitation)}")

        if not analysis.limitations:

            add("No additional AI limitations supplied.")

        add()

    add("## 9. Missing Information")
    add()

    if report.missing_information:

        for item in report.missing_information:

            add(f"- {safe_text(item)}")

    else:

        add(
            "No missing information identified "
            "by the configured checks."
        )

    add()

    add("## 10. Assessment Limitations")
    add()

    add(
        "- Evidence eligibility does not independently "
        "authenticate original data sources."
    )

    add(
        "- Missing evidence does not establish "
        "customer inactivity."
    )

    add(
        "- Reported onboarding issues do not establish "
        "confirmed causes of activation failure."
    )

    add(
        "- AI reference validation does not guarantee "
        "factual or causal accuracy."
    )

    add()

    add("## 11. Source References")
    add()

    if report.source_references:

        for reference in report.source_references:

            add(f"- {safe_text(reference)}")

    else:

        add("No upstream source references supplied.")

    add()

    add("## 12. Execution Metadata")
    add()

    metadata = report.metadata

    add("| Field | Value |")
    add("|---|---|")

    for label, value in (
        ("Agent", metadata.agent_name),
        ("Agent version", metadata.agent_version),
        ("Schema version", metadata.schema_version),
        ("Execution ID", metadata.execution_id),
        ("Execution mode", metadata.execution_mode),
        ("AI analysis status", metadata.ai_analysis_status),
        ("Model provider", metadata.model_provider),
        ("Model name", metadata.model_name),
        ("Prompt version", metadata.prompt_version),
    ):

        add(
            f"| {label} | {safe_text(value)} |"
        )

    add()

    add("### Execution Warnings")
    add()

    if metadata.warnings:

        for warning in metadata.warnings:

            add(f"- {safe_text(warning)}")

    else:

        add("No execution warnings recorded.")

    add()

    add("## 13. Human Review and Governance")
    add()

    add(
        f"- **Human review required:** "
        f"{display(report.requires_human_review)}"
    )

    add(
        f"- **External action authorised:** "
        f"{display(report.action_authorized)}"
    )

    add(
        "- Suggested owners are functional roles, "
        "not actual employee assignments."
    )

    add(
        "- Recommendations are advisory and do not "
        "authorise CRM updates, customer communication "
        "or task execution."
    )

    add()

    add("---")
    add()

    add(
        "Generated by the Customer Activation Agent — "
        "Customer Success AI Agent Library."
    )

    return "\n".join(lines) + "\n"


def render_recommendation(
    recommendation,
    add,
) -> None:
    """
    Render a recommendation without modifying it.
    """

    add(
        f"**{safe_text(recommendation.recommendation_id)} — "
        f"{safe_text(recommendation.title)}**"
    )

    add()

    add(
        f"- Priority: "
        f"{safe_text(recommendation.priority)}"
    )

    add(
        f"- Description: "
        f"{safe_text(recommendation.description)}"
    )

    add(
        f"- Rationale: "
        f"{safe_text(recommendation.rationale)}"
    )

    add(
        f"- Suggested owner: "
        f"{safe_text(recommendation.suggested_owner)}"
    )

    add(
        f"- Related blockers: "
        f"{format_references(recommendation.related_blocker_ids)}"
    )

    add(
        f"- Related milestones: "
        f"{format_references(recommendation.related_milestone_ids)}"
    )

    add(
        f"- Evidence references: "
        f"{format_references(recommendation.evidence_ids)}"
    )

    add(
        f"- Source: "
        f"{safe_text(recommendation.source)}"
    )

    add("- Human review required: Yes")
    add("- Action authorised: No")
    add()


def write_markdown_report(
    report: ActivationAssessment,
    output_path: str | Path,
) -> Path:
    """
    Persist the human-readable report.
    """

    path = Path(output_path)

    content = render_activation_markdown(
        report
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        content,
        encoding="utf-8",
    )

    return path
