"""Download-friendly exports for cleaned data and analysis summaries."""

from __future__ import annotations

from io import BytesIO

import pandas as pd


def excel_bytes(data: pd.DataFrame, sheet_name: str = "Cleaned data") -> bytes:
    """Serialize a dataframe into an in-memory Excel workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        data.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return output.getvalue()


def summary_pdf_bytes(
    filename: str,
    original: pd.DataFrame,
    cleaned: pd.DataFrame,
    insights: list[str],
    cleaning_report: pd.DataFrame,
) -> bytes:
    """Create a concise PDF summary, reporting only calculated data."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:
        raise RuntimeError("PDF export requires reportlab. Install the project requirements.") from exc

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Business Analytics Copilot — analysis summary", styles["Title"]),
        Spacer(1, 10),
        Paragraph(f"Source file: {filename}", styles["BodyText"]),
        Paragraph(
            f"Original dataset: {len(original):,} rows × {len(original.columns):,} columns.",
            styles["BodyText"],
        ),
        Paragraph(
            f"Cleaned dataset: {len(cleaned):,} rows × {len(cleaned.columns):,} columns.",
            styles["BodyText"],
        ),
        Spacer(1, 12),
        Paragraph("Evidence-based observations", styles["Heading2"]),
    ]
    for insight in insights:
        story.append(Paragraph(f"• {insight}", styles["BodyText"]))
        story.append(Spacer(1, 5))

    if not cleaning_report.empty:
        story.extend([Spacer(1, 10), Paragraph("Cleaning activity", styles["Heading2"])])
        table_data = [["Issue", "Column", "Action", "Records affected"]]
        for _, row in cleaning_report.iterrows():
            table_data.append(
                [
                    str(row["Issue detected"]),
                    str(row["Column"]),
                    str(row["Cleaning method"]),
                    str(row["Records affected"]),
                ]
            )
        table = Table(table_data, repeatRows=1, colWidths=[1.35 * inch, 1.2 * inch, 2.45 * inch, 1.2 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14243A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F7FA")]),
                ]
            )
        )
        story.append(table)

    document.build(story)
    return output.getvalue()
