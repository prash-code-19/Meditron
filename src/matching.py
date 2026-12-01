"""
Meditron — Tooth-to-Finding Spatial Matching.
Associates detected findings (RCT, CR, Lesion) and adequacy predictions
to FDI tooth numbers using IoU/IoF geometry and apical expansion.
"""

from typing import List, Optional, Tuple
from src.schemas import (
    FindingRecord, ToothDetection,
    MAXILLARY_TEETH, MANDIBULAR_TEETH
)


# ---------------------------------------------------------------------------
# Geometric Utilities
# ---------------------------------------------------------------------------

def _bbox_area(bbox: Tuple[int, int, int, int]) -> float:
    """Calculate area of a bounding box (x1, y1, x2, y2)."""
    return max(0, bbox[2] - bbox[0]) * max(0, bbox[3] - bbox[1])


def _intersection_area(a: Tuple[int, int, int, int],
                        b: Tuple[int, int, int, int]) -> float:
    """Calculate intersection area between two bounding boxes."""
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    return max(0, x2 - x1) * max(0, y2 - y1)


def iou(a: Tuple[int, int, int, int],
        b: Tuple[int, int, int, int]) -> float:
    """Compute Intersection over Union."""
    inter = _intersection_area(a, b)
    union = _bbox_area(a) + _bbox_area(b) - inter
    return inter / union if union > 0 else 0.0


def iof(finding_bbox: Tuple[int, int, int, int],
        tooth_bbox: Tuple[int, int, int, int]) -> float:
    """Compute Intersection over Finding Area (IoF)."""
    inter = _intersection_area(finding_bbox, tooth_bbox)
    finding_area = _bbox_area(finding_bbox)
    return inter / finding_area if finding_area > 0 else 0.0


def expand_bbox_apically(
    tooth_bbox: Tuple[int, int, int, int],
    tooth_fdi: str,
    expansion_ratio: float = 0.4
) -> Tuple[int, int, int, int]:
    """
    Expand a tooth bounding box in the apical direction for lesion matching.
    - Maxillary teeth (11-28): expand upward (decrease y1).
    - Mandibular teeth (31-48): expand downward (increase y2).
    """
    x1, y1, x2, y2 = tooth_bbox
    height = y2 - y1
    expansion = int(height * expansion_ratio)

    try:
        fdi_num = int(tooth_fdi)
    except (ValueError, TypeError):
        return tooth_bbox

    if fdi_num in MAXILLARY_TEETH:
        return (x1, max(0, y1 - expansion), x2, y2)
    elif fdi_num in MANDIBULAR_TEETH:
        return (x1, y1, x2, y2 + expansion)
    return tooth_bbox


# ---------------------------------------------------------------------------
# Matching Functions
# ---------------------------------------------------------------------------

def match_finding_to_tooth(
    finding_bbox: Tuple[int, int, int, int],
    detected_teeth: List[ToothDetection],
    category: str = "RCT",
    iof_threshold: float = 0.30,
    iou_threshold: float = 0.20,
    apical_expansion_ratio: float = 0.40,
) -> Optional[str]:
    """
    Match a finding bounding box to the best-matching detected tooth.

    For RCT and Coronal Restoration: uses IoF (intersection over finding area)
    since these findings typically reside inside the tooth box.

    For Lesion: uses apically-expanded tooth boxes since periapical lesions
    often sit beyond the root apex.

    Returns the FDI tooth number string, or None if no match above threshold.
    """
    if not detected_teeth:
        return None

    best_tooth = None
    best_score = 0.0

    for td in detected_teeth:
        if td.bbox == (0, 0, 0, 0):
            continue

        if category == "Lesion":
            expanded_box = expand_bbox_apically(
                td.bbox, td.tooth_fdi, apical_expansion_ratio
            )
            score = iof(finding_bbox, expanded_box)
            threshold = iof_threshold
        else:
            score = iof(finding_bbox, td.bbox)
            if score < iof_threshold:
                score = iou(finding_bbox, td.bbox)
                threshold = iou_threshold
            else:
                threshold = iof_threshold

        if score > best_score and score >= threshold:
            best_score = score
            best_tooth = td.tooth_fdi

    return best_tooth


def match_adequacy_to_finding(
    adequacy_bbox: Tuple[int, int, int, int],
    findings: List[FindingRecord],
    category: str = "RCT",
    iou_threshold: float = 0.20,
) -> Optional[str]:
    """
    Match an adequacy model bounding box to the corresponding finding.
    Returns the finding_id of the best match, or None.
    """
    best_finding = None
    best_score = 0.0

    for f in findings:
        if f.category != category or f.bbox is None:
            continue
        score = iou(adequacy_bbox, f.bbox)
        if score > best_score and score >= iou_threshold:
            best_score = score
            best_finding = f.finding_id

    return best_finding
