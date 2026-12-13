"""
PDF Health Risk Report Generator using ReportLab.
Produces downloadable patient-specific reports with prediction summary,
clinical parameters, SHAP & LIME attributions, and medical disclaimers.
"""

import io
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.models.db_models import PredictionRecord, User


def generate_prediction_pdf(record: PredictionRecord, patient: User) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleMed",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0369a1"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "SubMed",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "H2Med",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=10,
        spaceAfter=6,
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#92400e"),
        backColor=colors.HexColor("#fef3c7"),
        borderPadding=8,
        leading=13,
    )
    body_style = ParagraphStyle("BodyMed", parent=styles["Normal"], fontSize=9.5, leading=13)

    story = []

    disease_label = record.disease_type.replace("_", " ").title()
    created_str = record.created_at.strftime("%Y-%m-%d %H:%M UTC") if record.created_at else datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    story.append(Paragraph("MediPredict AI — Predictive Health Risk Report", title_style))
    story.append(
        Paragraph(
            f"Report ID: #{record.id} &nbsp;|&nbsp; Condition Screened: <b>{disease_label}</b> &nbsp;|&nbsp; Generated: {created_str}",
            subtitle_style,
        )
    )

    story.append(
        Paragraph(
            "<b>IMPORTANT CLINICAL DISCLAIMER:</b> This report presents a machine-learning statistical risk estimate "
            "for educational and preventive decision-support purposes only. It is <b>NOT a medical diagnosis</b>. "
            "Always consult a licensed healthcare provider before making medical decisions.",
            disclaimer_style,
        )
    )
    story.append(Spacer(1, 12))

    # Patient & Risk Summary Table
    risk_pct = f"{record.risk_probability * 100:.1f}%"
    summary_data = [
        ["Patient Name", patient.full_name, "Assessment Date", created_str],
        ["Condition Assessed", disease_label, "Champion ML Model", record.model_name],
        ["Estimated Risk Score", risk_pct, "Risk Category", record.risk_level.upper()],
    ]
    summary_table = Table(summary_data, colWidths=[1.4 * inch, 1.9 * inch, 1.4 * inch, 2.1 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 12))

    # Input Parameters & SHAP Contributions Table
    story.append(Paragraph("Clinical Parameters & Explainable AI (SHAP) Contributions", h2_style))
    shap_contribs = (record.shap_explanation or {}).get("contributions", [])
    param_rows = [["Health Parameter", "Measured Value", "Reference Range", "SHAP Impact", "Effect on Risk"]]
    for item in shap_contribs:
        direction_txt = (
            "Increases Risk"
            if item["direction"] == "increases_risk"
            else ("Decreases Risk" if item["direction"] == "decreases_risk" else "Neutral")
        )
        param_rows.append(
            [
                item["label"],
                f"{item['value']} {item['unit']}".strip(),
                item["normal_range"],
                f"{item['contribution']:+.4f}",
                direction_txt,
            ]
        )
    param_table = Table(param_rows, colWidths=[2.0 * inch, 1.15 * inch, 1.3 * inch, 1.05 * inch, 1.3 * inch])
    param_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0369a1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(param_table)
    story.append(Spacer(1, 8))

    shap_summary = (record.shap_explanation or {}).get("summary", "")
    if shap_summary:
        story.append(Paragraph(f"<b>SHAP Interpretation:</b> {shap_summary}", body_style))
        story.append(Spacer(1, 6))

    lime_summary = (record.lime_explanation or {}).get("summary", "")
    if lime_summary:
        story.append(Paragraph(f"<b>LIME Interpretation:</b> {lime_summary}", body_style))
        story.append(Spacer(1, 10))

    # Recommendations
    story.append(Paragraph("Informational Guidance & Follow-Up Suggestions", h2_style))
    for rec in record.recommendations or []:
        story.append(Paragraph(f"&bull; {rec}", body_style))
        story.append(Spacer(1, 3))

    doc.build(story)
    return buffer.getvalue()
