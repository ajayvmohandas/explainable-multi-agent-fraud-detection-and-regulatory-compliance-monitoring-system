"""Report export and the public interface to the reporting agent."""

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .agents.reporting_agent import PROMPT_VERSION, generate, packet_for, template, validate_draft

__all__ = ["PROMPT_VERSION", "generate", "packet_for", "pdf_report", "template", "validate_draft"]


def pdf_report(report):
    stream = io.BytesIO()
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#10284a")
    styles["Heading2"].textColor = colors.HexColor("#173f77")
    styles["BodyText"].leading = 15
    p = report["packet"]
    content = report["content"]
    story = [Paragraph("Investigation report", styles["Title"]),
             Paragraph(f"Simulation evidence · {escape(p['bundle'])} · {escape(p['policy_version'])}", styles["Heading2"]),
             Paragraph(f"Case {p['case_id']} · Run {p['run_id']}", styles["BodyText"]),
             Paragraph(f"Report version {report['version']} · Snapshot of case version {p['case_version']}", styles["BodyText"]),
             Paragraph(f"Approved by {escape(report['approved_by'])} on {escape(str(report['approved_at']))}", styles["BodyText"]),
             Spacer(1, 12)]
    for section in content["sections"]:
        story.append(Paragraph(escape(section["title"]), styles["Heading2"]))
        story.append(Paragraph(escape(section["text"]), styles["BodyText"]))
        if section["evidence_ids"]:
            story.append(Paragraph("Evidence " + escape(", ".join(section["evidence_ids"])), styles["BodyText"]))
        story.append(Spacer(1, 10))
    SimpleDocTemplate(stream, leftMargin=.7*inch, rightMargin=.7*inch, topMargin=.65*inch,
                      bottomMargin=.65*inch, invariant=1, title="Investigation report").build(story)
    return stream.getvalue()
