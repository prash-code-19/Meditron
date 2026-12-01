"""
Meditron — Excel Report Exporter.
Generates a formatted multi-sheet .xlsx workbook with:
  Sheet 1: Patient_Summary (one row per fileName)
  Sheet 2: Detailed_Findings (one row per finding)
  Sheet 3: Batch_Statistics (aggregate KPIs)
"""

from io import BytesIO
from typing import List
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from src.schemas import ImageCase


# ---------------------------------------------------------------------------
# Style Constants
# ---------------------------------------------------------------------------

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="0D7377", end_color="0D7377", fill_type="solid")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)

BODY_FONT = Font(name="Calibri", size=10)
BODY_ALIGN = Alignment(vertical="top", wrap_text=True)

ADEQUATE_FILL = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")
INADEQUATE_FILL = PatternFill(start_color="FFEBEE", end_color="FFEBEE", fill_type="solid")
NO_FINDINGS_FILL = PatternFill(start_color="ECEFF1", end_color="ECEFF1", fill_type="solid")
STAT_LABEL_FONT = Font(name="Calibri", size=10, bold=True)
STAT_VALUE_FONT = Font(name="Calibri", size=11)

THIN_BORDER = Border(
    left=Side(style="thin", color="D5DDE5"),
    right=Side(style="thin", color="D5DDE5"),
    top=Side(style="thin", color="D5DDE5"),
    bottom=Side(style="thin", color="D5DDE5"),
)


def _apply_header_style(ws, row: int, num_cols: int):
    """Apply header styling to a row."""
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = THIN_BORDER


def _auto_width(ws, min_width: int = 10, max_width: int = 40):
    """Auto-fit column widths based on content."""
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, min_width), max_width)


# ---------------------------------------------------------------------------
# Sheet 1: Patient Summary
# ---------------------------------------------------------------------------

def _build_patient_summary(wb: Workbook, cases: List[ImageCase]):
    """Build the Patient_Summary sheet."""
    ws = wb.active
    ws.title = "Patient_Summary"

    headers = [
        "File Name", "Evaluation Category", "Review Status",
        "RCT Present", "RCT Findings (Tooth & Adequacy)",
        "Coronal Restoration Present", "Coronal Restoration Findings (Tooth & Adequacy)",
        "Lesion Present", "Lesion Tooth Numbers (FDI)",
        "Total Findings Count", "Manual Additions / Edits", "Clinician Notes",
    ]
    ws.append(headers)
    _apply_header_style(ws, 1, len(headers))

    for case in cases:
        rct = case.findings_by_category("RCT")
        cr = case.findings_by_category("Coronal Restoration")
        lesions = case.findings_by_category("Lesion")

        rct_summary = "; ".join(
            f"{f.tooth_fdi} ({f.adequacy})" for f in rct
        ) if rct else "None"

        cr_summary = "; ".join(
            f"{f.tooth_fdi} ({f.adequacy})" for f in cr
        ) if cr else "None"

        lesion_teeth = ", ".join(f.tooth_fdi for f in lesions) if lesions else "None"

        manual_count = sum(1 for f in case.findings if f.source in ("Manual", "AI (Modified)"))

        row = [
            case.file_name,
            case.bucket_category,
            case.review_status,
            "Yes" if rct else "No",
            rct_summary,
            "Yes" if cr else "No",
            cr_summary,
            "Yes" if lesions else "No",
            lesion_teeth,
            case.total_findings,
            f"Yes ({manual_count})" if manual_count > 0 else "No",
            case.clinician_notes or "",
        ]
        ws.append(row)

        # Apply row styling
        row_num = ws.max_row
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.font = BODY_FONT
            cell.alignment = BODY_ALIGN
            cell.border = THIN_BORDER

        # Conditional fill for no-findings rows
        if not case.has_findings:
            for col in range(1, len(headers) + 1):
                ws.cell(row=row_num, column=col).fill = NO_FINDINGS_FILL

    ws.freeze_panes = "A2"
    _auto_width(ws)


# ---------------------------------------------------------------------------
# Sheet 2: Detailed Findings
# ---------------------------------------------------------------------------

def _build_detailed_findings(wb: Workbook, cases: List[ImageCase]):
    """Build the Detailed_Findings sheet."""
    ws = wb.create_sheet("Detailed_Findings")

    headers = [
        "File Name", "FDI Tooth Number", "Category",
        "Adequacy", "Detection Source", "AI Confidence", "Finding Notes",
    ]
    ws.append(headers)
    _apply_header_style(ws, 1, len(headers))

    for case in cases:
        if not case.findings:
            # Explicit "No Findings" row
            row = [case.file_name, "—", "None", "N/A", "N/A", "—", ""]
            ws.append(row)
            row_num = ws.max_row
            for col in range(1, len(headers) + 1):
                cell = ws.cell(row=row_num, column=col)
                cell.font = BODY_FONT
                cell.alignment = BODY_ALIGN
                cell.border = THIN_BORDER
                cell.fill = NO_FINDINGS_FILL
        else:
            for f in case.findings:
                conf_str = f"{f.confidence:.1%}" if f.confidence is not None else "—"
                row = [
                    case.file_name,
                    f.tooth_fdi,
                    f.category,
                    f.adequacy,
                    f.source,
                    conf_str,
                    f.notes,
                ]
                ws.append(row)
                row_num = ws.max_row
                for col in range(1, len(headers) + 1):
                    cell = ws.cell(row=row_num, column=col)
                    cell.font = BODY_FONT
                    cell.alignment = BODY_ALIGN
                    cell.border = THIN_BORDER

                # Adequacy-based row fill
                if f.adequacy == "Adequate":
                    for col in range(1, len(headers) + 1):
                        ws.cell(row=row_num, column=col).fill = ADEQUATE_FILL
                elif f.adequacy == "Inadequate":
                    for col in range(1, len(headers) + 1):
                        ws.cell(row=row_num, column=col).fill = INADEQUATE_FILL

    ws.freeze_panes = "A2"
    _auto_width(ws)


# ---------------------------------------------------------------------------
# Sheet 3: Batch Statistics
# ---------------------------------------------------------------------------

def _build_batch_statistics(wb: Workbook, cases: List[ImageCase]):
    """Build the Batch_Statistics sheet."""
    ws = wb.create_sheet("Batch_Statistics")

    all_findings = [f for c in cases for f in c.findings]
    rct = [f for f in all_findings if f.category == "RCT"]
    cr = [f for f in all_findings if f.category == "Coronal Restoration"]
    lesions = [f for f in all_findings if f.category == "Lesion"]

    stats = [
        ("Batch Overview", None),
        ("Total OPG Images Evaluated", len(cases)),
        ("Images with Findings Detected", sum(1 for c in cases if c.has_findings)),
        ("Images with No Findings Detected", sum(1 for c in cases if not c.has_findings)),
        ("Images Reviewed", sum(1 for c in cases if c.review_status == "Reviewed")),
        ("Images Pending Review", sum(1 for c in cases if c.review_status == "Pending Review")),
        ("", ""),
        ("Finding Totals", None),
        ("Total Findings", len(all_findings)),
        ("Total RCT Findings", len(rct)),
        ("  — Adequate RCT", sum(1 for f in rct if f.adequacy == "Adequate")),
        ("  — Inadequate RCT", sum(1 for f in rct if f.adequacy == "Inadequate")),
        ("Total Coronal Restoration Findings", len(cr)),
        ("  — Adequate Restoration", sum(1 for f in cr if f.adequacy == "Adequate")),
        ("  — Inadequate Restoration", sum(1 for f in cr if f.adequacy == "Inadequate")),
        ("Total Lesion Findings", len(lesions)),
        ("", ""),
        ("Detection Source Breakdown", None),
        ("AI-Detected", sum(1 for f in all_findings if f.source == "AI")),
        ("AI (Modified by Clinician)", sum(1 for f in all_findings if f.source == "AI (Modified)")),
        ("Manually Added", sum(1 for f in all_findings if f.source == "Manual")),
    ]

    for label, value in stats:
        ws.append([label, value if value is not None else ""])

    # Style the sheet
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=2):
        for cell in row:
            cell.border = THIN_BORDER
            if cell.column == 1:
                cell.font = STAT_LABEL_FONT
                cell.alignment = Alignment(horizontal="left")
            else:
                cell.font = STAT_VALUE_FONT
                cell.alignment = Alignment(horizontal="center")

    # Header rows (sections)
    section_rows = [1, 8, 18]
    section_fill = PatternFill(start_color="0D7377", end_color="0D7377", fill_type="solid")
    for r in section_rows:
        if r <= ws.max_row:
            for col in range(1, 3):
                cell = ws.cell(row=r, column=col)
                cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
                cell.fill = section_fill

    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 15


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_excel_report(cases: List[ImageCase]) -> BytesIO:
    """
    Generate a formatted Excel report from the evaluated cases.
    Returns a BytesIO buffer containing the .xlsx file.
    """
    wb = Workbook()

    _build_patient_summary(wb, cases)
    _build_detailed_findings(wb, cases)
    _build_batch_statistics(wb, cases)

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output
