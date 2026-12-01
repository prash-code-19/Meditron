"""
Meditron — Data schemas and constants for dental OPG evaluation.
FDI World Dental Federation notation (11-48) for all tooth numbering.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Tuple
import uuid


# ---------------------------------------------------------------------------
# FDI Tooth Numbering Constants
# ---------------------------------------------------------------------------

FDI_QUADRANTS = {
    1: list(range(11, 19)),   # Upper Right: 11-18
    2: list(range(21, 29)),   # Upper Left:  21-28
    3: list(range(31, 39)),   # Lower Left:  31-38
    4: list(range(41, 49)),   # Lower Right: 41-48
}

FDI_TEETH: List[int] = sorted(
    FDI_QUADRANTS[1] + FDI_QUADRANTS[2] +
    FDI_QUADRANTS[3] + FDI_QUADRANTS[4]
)

FDI_TEETH_STR: List[str] = [str(t) for t in FDI_TEETH]

# Maxillary teeth (upper jaw) — apical expansion goes upward
MAXILLARY_TEETH = set(FDI_QUADRANTS[1] + FDI_QUADRANTS[2])
# Mandibular teeth (lower jaw) — apical expansion goes downward
MANDIBULAR_TEETH = set(FDI_QUADRANTS[3] + FDI_QUADRANTS[4])

# Grouped by quadrant for UI dropdowns
FDI_BY_QUADRANT = {
    "Q1 — Upper Right": [str(t) for t in FDI_QUADRANTS[1]],
    "Q2 — Upper Left":  [str(t) for t in FDI_QUADRANTS[2]],
    "Q3 — Lower Left":  [str(t) for t in FDI_QUADRANTS[3]],
    "Q4 — Lower Right": [str(t) for t in FDI_QUADRANTS[4]],
}


# ---------------------------------------------------------------------------
# Category & Status Constants
# ---------------------------------------------------------------------------

CATEGORIES = ["RCT", "Coronal Restoration", "Lesion"]
ADEQUACY_OPTIONS = ["Adequate", "Inadequate"]
SOURCE_OPTIONS = ["AI", "AI (Modified)", "Manual"]
REVIEW_STATUSES = ["Pending Review", "Reviewed"]

# Categories that have adequacy assessment
ADEQUACY_CATEGORIES = {"RCT", "Coronal Restoration"}


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------

@dataclass
class FindingRecord:
    """A single clinical finding detected or added on an OPG image."""
    finding_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    category: str = "RCT"                     # RCT | Coronal Restoration | Lesion
    tooth_fdi: str = "Unassigned"             # "11"-"48" or "Unassigned"
    adequacy: str = "N/A"                     # Adequate | Inadequate | N/A
    source: str = "AI"                        # AI | AI (Modified) | Manual
    confidence: Optional[float] = None        # None for manual entries
    bbox: Optional[Tuple[int, int, int, int]] = None   # (x1, y1, x2, y2)
    notes: str = ""


@dataclass
class ToothDetection:
    """A detected tooth bounding box from the teeth detector model."""
    tooth_fdi: str = "Unassigned"
    bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)    # (x1, y1, x2, y2)
    confidence: float = 0.0


@dataclass
class ImageCase:
    """Complete data record for one uploaded OPG image."""
    case_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    file_name: str = ""
    image_bytes: bytes = b""
    findings: List[FindingRecord] = field(default_factory=list)
    detected_teeth: List[ToothDetection] = field(default_factory=list)
    review_status: str = "Pending Review"
    clinician_notes: str = ""

    # --- Computed properties ---

    @property
    def has_findings(self) -> bool:
        return len(self.findings) > 0

    @property
    def bucket_category(self) -> str:
        return "Findings Detected" if self.has_findings else "No Findings Detected"

    def findings_by_category(self, category: str) -> List[FindingRecord]:
        return [f for f in self.findings if f.category == category]

    @property
    def has_rct(self) -> bool:
        return any(f.category == "RCT" for f in self.findings)

    @property
    def has_coronal_restoration(self) -> bool:
        return any(f.category == "Coronal Restoration" for f in self.findings)

    @property
    def has_lesion(self) -> bool:
        return any(f.category == "Lesion" for f in self.findings)

    @property
    def rct_count(self) -> int:
        return len(self.findings_by_category("RCT"))

    @property
    def cr_count(self) -> int:
        return len(self.findings_by_category("Coronal Restoration"))

    @property
    def lesion_count(self) -> int:
        return len(self.findings_by_category("Lesion"))

    @property
    def total_findings(self) -> int:
        return len(self.findings)

    @property
    def has_manual_entries(self) -> bool:
        return any(f.source in ("Manual", "AI (Modified)") for f in self.findings)
