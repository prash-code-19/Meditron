"""Unit tests for multi-sheet Excel report generation."""

from openpyxl import load_workbook
from src.schemas import ImageCase, FindingRecord
from src.excel_exporter import generate_excel_report


def test_excel_report_sheets_and_filename_mapping():
    c1 = ImageCase(file_name="patient_a.jpg", review_status="Reviewed", clinician_notes="Check 36")
    c1.findings.append(FindingRecord(category="RCT", tooth_fdi="36", adequacy="Inadequate", source="AI", confidence=0.91))
    c1.findings.append(FindingRecord(category="Lesion", tooth_fdi="36", adequacy="N/A", source="Manual"))

    c2 = ImageCase(file_name="patient_b.jpg")

    buf = generate_excel_report([c1, c2])
    wb = load_workbook(buf)

    assert wb.sheetnames == ["Patient_Summary", "Detailed_Findings", "Batch_Statistics"]

    ws_sum = wb["Patient_Summary"]
    assert ws_sum.cell(2, 1).value == "patient_a.jpg"
    assert ws_sum.cell(2, 2).value == "Findings Detected"
    assert ws_sum.cell(2, 4).value == "Yes"
    assert "36 (Inadequate)" in ws_sum.cell(2, 5).value
    assert ws_sum.cell(2, 8).value == "Yes"

    assert ws_sum.cell(3, 1).value == "patient_b.jpg"
    assert ws_sum.cell(3, 2).value == "No Findings Detected"
    assert ws_sum.cell(3, 10).value == 0

    ws_det = wb["Detailed_Findings"]
    # 2 findings for patient_a + 1 explicit "None" row for patient_b + 1 header = 4 rows
    assert ws_det.max_row == 4
    assert ws_det.cell(4, 1).value == "patient_b.jpg"
    assert ws_det.cell(4, 3).value == "None"
