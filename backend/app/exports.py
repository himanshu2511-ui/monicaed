"""PDF and Excel (.xlsx) report exporters for CollegeCompass India."""
from io import BytesIO
from typing import Any, Dict, List

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_excel_report(session_data: Dict[str, Any]) -> bytes:
    """Create a multi-sheet .xlsx workbook (Summary, Top 100 Predictions, 5-Year Cutoffs)."""
    wb = openpyxl.Workbook()

    header_fill = PatternFill(start_color="0F2B46", end_color="0F2B46", fill_type="solid")
    sub_fill = PatternFill(start_color="E8F1FA", end_color="E8F1FA", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    bold_font = Font(bold=True, size=10)

    # Sheet 1: Profile & AI Guidance Summary
    ws1 = wb.active
    ws1.title = "Student Profile & Guidance"
    ws1.append(["CollegeCompass India — Personalized Admission Prediction Report"])
    ws1["A1"].font = Font(bold=True, size=14, color="0F2B46")
    ws1.append([])
    ws1.append(["Session ID", session_data.get("session_id", "")])
    ws1.append(["Academic Stream", session_data.get("stream", "")])
    ws1.append(["Category", session_data.get("category", "")])
    ws1.append(["State of Domicile", session_data.get("domicile_state", "")])
    qualification_label = session_data.get("qualification_label", "Class 12 percentage")
    qualification_percentage = session_data.get(
        "qualification_percentage",
        session_data.get("class12_percentage", ""),
    )
    ws1.append([qualification_label, f"{qualification_percentage}%"])
    ws1.append(["Total Probable Options Found", session_data.get("total_results", 0)])
    ws1.append([])

    ws1.append(["Examination Pathways Evaluated"])
    ws1[f"A{ws1.max_row}"].font = bold_font
    ws1.append(["Exam", "Counselling Authority", "Your Metric", "Qualification Eligible", "Options Found"])
    for cell in ws1[ws1.max_row]:
        cell.fill = header_fill
        cell.font = header_font

    for pw in session_data.get("pathway_summaries", []):
        ws1.append([
            pw["exam_name"],
            pw["counselling_authority"],
            pw["student_metric_display"],
            "Yes" if pw.get("eligible_qualification", pw.get("eligible_class12", False)) else "Review Required",
            pw["total_found"],
        ])

    ws1.append([])
    ws1.append(["AI Admission Guidance Insights"])
    ws1[f"A{ws1.max_row}"].font = bold_font
    for tip in session_data.get("ai_guidance_summary", []):
        ws1.append([tip])

    for col in ("A", "B", "C", "D", "E"):
        ws1.column_dimensions[col].width = 30

    # Sheet 2: Ranked College-Course Predictions (up to 100)
    ws2 = wb.create_sheet("Top Predictions (Up to 100)")
    headers2 = [
        "#", "College Name", "City", "State", "Type", "Category", "NIRF Rank",
        "Branch / Course", "Degree", "Exam Pathway", "Counselling Body", "Quota",
        "Your Metric", "2025 Closing", "5-Yr Avg Closing", "5-Yr Trend",
        "Prediction Tier", "Probability %", "Annual Fee (INR)", "Median CTC (LPA)", "Preference Match",
    ]
    ws2.append(headers2)
    for cell in ws2[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row in session_data.get("results", []):
        ws2.append([
            row["rank_order"],
            row["college_name"],
            row["city"],
            row["state"],
            row["institution_type"],
            row["institution_category"],
            row["nirf_rank"] or "-",
            row["branch_name"],
            row["degree"],
            row["exam_name"],
            row["counselling_body"],
            row["quota"],
            row["student_metric_display"],
            row["latest_closing_value"],
            row["five_year_avg_closing"],
            row["trend_direction"],
            row["prediction_tier"],
            row["probability_pct"],
            row["annual_fee_inr"],
            row["median_package_lpa"] or "-",
            "Yes" if row["matches_college_preferences"] else "Expanded Match",
        ])

    for idx, _ in enumerate(headers2, start=1):
        col_letter = openpyxl.utils.get_column_letter(idx)
        ws2.column_dimensions[col_letter].width = 22 if idx in (2, 8, 11) else 15

    # Sheet 3: 5-Year Historical Cutoff Matrix
    ws3 = wb.create_sheet("5-Year Cutoff History")
    headers3 = ["#", "College", "Branch", "Exam", "Quota", "2021", "2022", "2023", "2024", "2025"]
    ws3.append(headers3)
    for cell in ws3[1]:
        cell.fill = sub_fill
        cell.font = bold_font

    for row in session_data.get("results", []):
        ymap = {pt["year"]: pt["closing_value"] for pt in row.get("cutoff_history", [])}
        ws3.append([
            row["rank_order"],
            row["college_short_name"],
            row["branch_name"],
            row["exam_name"],
            row["quota"],
            ymap.get(2021, "-"),
            ymap.get(2022, "-"),
            ymap.get(2023, "-"),
            ymap.get(2024, "-"),
            ymap.get(2025, "-"),
        ])

    for idx in range(1, len(headers3) + 1):
        ws3.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = 22 if idx in (2, 3) else 14

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_pdf_report(session_data: Dict[str, Any]) -> bytes:
    """Generate a clean landscape A4 PDF admission report using ReportLab."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CCTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F2B46"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "CCSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "CCCell",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#0F172A"),
    )

    story: List[Any] = []
    story.append(Paragraph("CollegeCompass India — Personalized Admission Prediction Report", title_style))
    meta_line = (
        f"Stream: <b>{session_data.get('stream')}</b> | "
        f"Category: <b>{session_data.get('category')}</b> | "
        f"Domicile: <b>{session_data.get('domicile_state')}</b> | "
        f"{session_data.get('qualification_label', 'Class 12 percentage')}: "
        f"<b>{session_data.get('qualification_percentage', session_data.get('class12_percentage'))}%</b> | "
        f"Total Ranked Options: <b>{session_data.get('total_results')}</b>"
    )
    story.append(Paragraph(meta_line, sub_style))

    for pw in session_data.get("pathway_summaries", []):
        story.append(
            Paragraph(
                f"• <b>{pw['exam_name']}</b> ({pw['counselling_authority']}): "
                f"{pw['student_metric_display']} — {pw['total_found']} options | {pw['eligibility_message']}",
                cell_style,
            )
        )
    story.append(Spacer(1, 5))

    for tip in session_data.get("ai_guidance_summary", [])[:3]:
        story.append(Paragraph(f"AI Insight: {tip}", cell_style))
    story.append(Spacer(1, 8))

    table_data = [[
        "#", "College", "State / Type", "Branch / Course", "Exam", "Quota",
        "Your Metric", "2025 Cutoff", "5-Yr Avg", "Tier (Prob.)", "Annual Fee",
    ]]
    for r in session_data.get("results", []):
        table_data.append([
            str(r["rank_order"]),
            Paragraph(f"<b>{r['college_short_name']}</b><br/>{r['city']}", cell_style),
            Paragraph(f"{r['state']}<br/>{r['institution_type']}", cell_style),
            Paragraph(f"{r['branch_name']}<br/><i>{r['degree']}</i>", cell_style),
            r["exam_name"],
            Paragraph(r["quota"], cell_style),
            Paragraph(r["student_metric_display"], cell_style),
            str(r["latest_closing_value"]),
            str(r["five_year_avg_closing"]),
            Paragraph(f"<b>{r['prediction_tier']}</b><br/>{r['probability_pct']}%", cell_style),
            f"Rs {r['annual_fee_inr']:,}",
        ])

    col_widths = [18, 88, 64, 128, 52, 68, 66, 48, 48, 68, 56]
    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2B46")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tbl)
    doc.build(story)
    return buf.getvalue()
