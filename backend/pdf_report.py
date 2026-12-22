import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Preformatted,
)

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "reports"


def generate_incident_pdf(incident, investigation, history, remediation):

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    incident_id = str(incident["incident_id"])
    safe_id = "".join(
        character for character in incident_id
        if character.isalnum() or character in "-_"
    )

    output_path = REPORT_DIR / f"{safe_id}_report.pdf"

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        fontSize=20,
        spaceAfter=15,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=7,
    )

    body_style = styles["BodyText"]

    story = []

    story.append(Paragraph("InfraMate Incident Report", title_style))
    story.append(Paragraph(
        "AI-powered Infrastructure Operations Assistant",
        ParagraphStyle(
            "Subtitle",
            parent=body_style,
            alignment=TA_CENTER,
        )
    ))
    story.append(Spacer(1, 12))

    story.append(Paragraph("1. Incident Details", heading_style))

    details = [
        ["Incident ID", incident.get("incident_id", "")],
        ["Title", incident.get("title", "")],
        ["Severity", incident.get("severity", "")],
        ["Status", incident.get("status", "")],
        ["Source", incident.get("source", "")],
        ["Created At", incident.get("created_at", "")],
        ["Description", incident.get("description", "")],
    ]

    table = Table(details, colWidths=[40 * mm, 125 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8EEF5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)

    story.append(Paragraph("2. Investigation Findings", heading_style))

    if investigation:

        story.append(Paragraph(
            f"Investigation time: {escape(str(investigation.get('investigated_at', 'Not available')))}",
            body_style
        ))

        story.append(Paragraph(
            f"AI status: {escape(str(investigation.get('ai_status', 'Not available')))}",
            body_style
        ))

        summary = investigation.get("investigation_summary", {})

        if isinstance(summary, dict):
            for key, value in summary.items():
                story.append(Paragraph(
                    f"<b>{escape(str(key))}:</b> "
                    f"{escape(str(value))}",
                    body_style
                ))
        else:
            story.append(Paragraph(
                escape(str(summary)),
                body_style
            ))

        story.append(Spacer(1, 6))

        checks = investigation.get("checks", [])

        if checks:
            story.append(Paragraph("Investigation Checks", styles["Heading3"]))

            check_data = [["Check", "Result", "Status"]]

            for item in checks:
                check_data.append([
                    str(item.get("check", "")),
                    str(item.get("result", "")),
                    str(item.get("status", "")),
                ])

            check_table = Table(
                check_data,
                colWidths=[55 * mm, 65 * mm, 45 * mm],
                repeatRows=1,
            )
            check_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E5F2")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(check_table)

    else:
        story.append(Paragraph(
            "No investigation data was available.",
            body_style
        ))

    story.append(Paragraph("3. Status History", heading_style))

    if history:
        for item in history:
            story.append(Paragraph(
                escape(
                    f"{item.get('changed_at', '')}: "
                    f"{item.get('old_status', '')} -> "
                    f"{item.get('new_status', '')}"
                ),
                body_style
            ))
    else:
        story.append(Paragraph("No status changes recorded.", body_style))

    story.append(Paragraph("4. Remediation History", heading_style))

    if remediation:
        remediation_data = [[
            "Execution ID",
            "Playbook",
            "Execution",
            "Verification",
        ]]

        for item in remediation:
            remediation_data.append([
                str(item.get("execution_id", "")),
                str(item.get("playbook_name", "")),
                str(item.get("execution_status", "")),
                str(item.get("verification_status", "")),
            ])

        remediation_table = Table(
            remediation_data,
            colWidths=[30 * mm, 45 * mm, 45 * mm, 45 * mm],
            repeatRows=1,
        )
        remediation_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E5F2")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(remediation_table)

    else:
        story.append(Paragraph(
            "No remediation executions recorded.",
            body_style
        ))

    story.append(Spacer(1, 15))
    story.append(Paragraph(
        "Generated by InfraMate. This report reflects the information "
        "available at the time of generation.",
        styles["Italic"]
    ))

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    document.build(story)

    return output_path
