"""
Automated Markdown reporting tests.

Agent #5 - Customer Activation Agent V0.1.0
"""

from pathlib import Path

import pytest

from agents.customer_activation.schemas import (
    AIAnalysisStatus,
)

from agents.customer_activation.activation_definition import (
    load_activation_definition,
)

from agents.customer_activation.ai_activation_advisor import (
    AIAdvisorResult,
)

from agents.customer_activation.markdown_renderer import (
    display,
    safe_text,
    format_references,
    render_activation_markdown,
    write_markdown_report,
)

from tests.customer_activation.test_report_generator import (
    create_report,
    create_ai_candidate,
)

from tests.customer_activation.test_ai_validation import (
    build_grounded_context,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def definition():

    return load_activation_definition(
        PROJECT_ROOT
        / "configs/customer_activation/analytics_activation_v1.json"
    )


@pytest.fixture
def report(definition):

    return create_report(definition)


# --------------------------------------------------
# Report structure and content: 7 tests
# --------------------------------------------------

def test_report_title(report):

    markdown = render_activation_markdown(
        report
    )

    assert markdown.startswith(
        "# Customer Activation Assessment Report"
    )


def test_all_report_sections(report):

    markdown = render_activation_markdown(
        report
    )

    sections = [
        "## 1. Executive Summary",
        "## 2. Assessment Information",
        "## 3. Activation Milestone Scorecard",
        "## 4. Activation Progress",
        "## 5. Time-to-Value Assessment",
        "## 6. Activation Blockers",
        "## 7. Deterministic Recommendations",
        "## 8. AI Advisory Intelligence",
        "## 9. Missing Information",
        "## 10. Assessment Limitations",
        "## 11. Source References",
        "## 12. Execution Metadata",
        "## 13. Human Review and Governance",
    ]

    positions = [
        markdown.index(section)
        for section in sections
    ]

    assert positions == sorted(positions)


def test_activation_status_and_progress(report):

    markdown = render_activation_markdown(
        report
    )

    assert "AT_RISK" in markdown

    assert "14.29%" in markdown

    assert "100.00%" in markdown


def test_milestone_scorecard(report):

    markdown = render_activation_markdown(
        report
    )

    for milestone in report.milestone_assessments:

        assert safe_text(
            milestone.milestone_id
        ) in markdown

        assert safe_text(
            milestone.milestone_name
        ) in markdown

    assert "NOT_MET" in markdown


def test_time_to_value_information(report):

    markdown = render_activation_markdown(
        report
    )

    assert "| Target days | 14 |" in markdown

    assert "| Elapsed days | 21.0 |" in markdown

    assert (
        "| Actual Time-to-Value days | Not established |"
        in markdown
    )

    assert "| Target exceeded | Yes |" in markdown


def test_blocker_and_recommendation_references(
    report,
):

    markdown = render_activation_markdown(
        report
    )

    for blocker in report.blockers:

        assert safe_text(
            blocker.blocker_id
        ) in markdown

    for recommendation in report.recommendations:

        assert safe_text(
            recommendation.recommendation_id
        ) in markdown


def test_governance_disclosures(report):

    markdown = render_activation_markdown(
        report
    )

    assert (
        "**Human review required:** Yes"
        in markdown
    )

    assert (
        "**External action authorised:** No"
        in markdown
    )

    assert (
        "Missing evidence does not establish "
        "customer inactivity."
        in markdown
    )


# --------------------------------------------------
# AI reporting modes: 4 tests
# --------------------------------------------------

def test_deterministic_ai_section(report):

    markdown = render_activation_markdown(
        report
    )

    assert (
        "No validated AI advisory analysis"
        in markdown
    )

    assert "not\\_requested" in markdown


def test_hybrid_advisory_section(definition):

    _, grounded = build_grounded_context(
        definition
    )

    report = create_report(
        definition,
        advisor_result=create_ai_candidate(),
        grounded_context=grounded,
    )

    markdown = render_activation_markdown(
        report
    )

    assert "### Contextual Summary" in markdown

    assert "### AI Insights" in markdown

    assert "### AI Recommendations" in markdown

    assert "### Clarification Questions" in markdown

    assert "AI-INS-001" in markdown

    assert "AI-REC-001" in markdown

    assert (
        "AI-generated insights are unverified"
        in markdown
    )


def test_fallback_reporting(definition):

    report = create_report(
        definition,
        advisor_result=AIAdvisorResult(
            status=AIAnalysisStatus.UNAVAILABLE,
            warnings=["Synthetic model unavailable."],
        ),
    )

    markdown = render_activation_markdown(
        report
    )

    assert "fallback" in markdown

    assert "unavailable" in markdown

    assert "Synthetic model unavailable." in markdown

    assert "AT_RISK" in markdown


def test_ai_and_deterministic_sections_separate(
    definition,
):

    _, grounded = build_grounded_context(
        definition
    )

    report = create_report(
        definition,
        advisor_result=create_ai_candidate(),
        grounded_context=grounded,
    )

    markdown = render_activation_markdown(
        report
    )

    deterministic_section = markdown.split(
        "## 7. Deterministic Recommendations"
    )[1].split(
        "## 8. AI Advisory Intelligence"
    )[0]

    assert "AI-REC-001" not in deterministic_section

    assert "AI-REC-001" in markdown


# --------------------------------------------------
# Formatting helpers: 5 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "value,expected",
    [
        (None, "Not established"),
        (True, "Yes"),
        (False, "No"),
    ],
)
def test_display_values(value, expected):

    assert display(value) == expected


def test_external_text_escaping():

    value = "<script>alert(1)</script> | **text**"

    escaped = safe_text(value)

    assert "<script>" not in escaped

    assert "&lt;script&gt;" in escaped

    assert "\\|" in escaped

    assert "\\*\\*text\\*\\*" in escaped


def test_empty_reference_formatting():

    assert format_references([]) == (
        "None supplied"
    )


# --------------------------------------------------
# Missing evidence and empty findings: 2 tests
# --------------------------------------------------

def test_no_blockers_message(definition):

    report = create_report(
        definition,
        "fully_activated",
    )

    markdown = render_activation_markdown(
        report
    )

    assert (
        "No blockers identified by the configured"
        in markdown
    )


def test_missing_evidence_distinguished(
    definition,
):

    report = create_report(
        definition,
        "missing_evidence",
    )

    markdown = render_activation_markdown(
        report
    )

    assert "NOT_ASSESSABLE" in markdown

    assert "UNKNOWN" in markdown

    assert (
        "Unknown milestone status represents insufficient"
        in markdown
    )


# --------------------------------------------------
# Persistence and isolation: 2 tests
# --------------------------------------------------

def test_rendering_does_not_modify_report(report):

    original = report.model_dump_json()

    first = render_activation_markdown(report)

    second = render_activation_markdown(report)

    assert first == second

    assert report.model_dump_json() == original


def test_markdown_file_persistence(
    report,
    tmp_path,
):

    output_path = (
        tmp_path
        / "nested"
        / "activation.md"
    )

    written = write_markdown_report(
        report,
        output_path,
    )

    assert written == output_path

    assert written.is_file()

    assert written.read_text(
        encoding="utf-8"
    ) == render_activation_markdown(report)
