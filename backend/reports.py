
from io import BytesIO
from datetime import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from backend.models import DiagnosisHistory


def generate_diagnosis_pdf(record: DiagnosisHistory) -> BytesIO:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(
        Paragraph("PlantAI BioDiagnostic Report", styles["Title"])
    )
    story.append(Spacer(1, 10 * mm))

    timestamp = record.created_at

    if timestamp.tzinfo is None:
        timestamp_text = timestamp.strftime("%d-%m-%Y %H:%M:%S UTC")
    else:
        timestamp_text = timestamp.astimezone(
            timezone.utc
        ).strftime("%d-%m-%Y %H:%M:%S UTC")

    # Confidence values may be stored either as a fraction (0.8958)
    # or already as a percentage (89.58). Normalize both formats so
    # the PDF never displays an incorrectly multiplied value.
    confidence_value = float(record.confidence_score or 0.0)
    confidence_percent = (
        confidence_value * 100
        if 0.0 <= confidence_value <= 1.0
        else confidence_value
    )

    data = [
        ["Diagnostic Detail", "Result"],
        ["Record ID", str(record.id)],
        ["Image Filename", record.filename or "Not available"],
        ["Plant Name", record.plant_name or "Unknown"],
        ["Disease Name", record.disease_name],
        [
            "Confidence",
            f"{confidence_percent:.2f}%"
        ],
        [
            "Diagnostic Status",
            "Confident" if record.is_confident else "Inconclusive"
        ],
        ["Inference Time", f"{record.inference_time_ms:.2f} ms"],
        ["Date and Time", timestamp_text]
    ]

    table = Table(data, colWidths=[55 * mm, 105 * mm])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174D32")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#E8F3EC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(table)
    story.append(Spacer(1, 10 * mm))

    story.append(Paragraph(
        "Disclaimer: This report contains an AI-generated screening result. "
        "It is not a substitute for professional agricultural diagnosis.",
        styles["Italic"]
    ))

    document.build(story)
    buffer.seek(0)

    return buffer
