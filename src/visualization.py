"""
Meditron — OPG Image Visualization.
Draws color-coded bounding boxes, FDI tooth labels, and adequacy badges
directly onto OPG images using Pillow.
"""

from PIL import Image, ImageDraw, ImageFont
import io
import numpy as np
from typing import List, Optional, Set
from src.schemas import FindingRecord, ToothDetection


# ---------------------------------------------------------------------------
# Color Constants (RGB)
# ---------------------------------------------------------------------------

COLORS = {
    "RCT_Adequate":     (46, 125, 50),     # Green
    "RCT_Inadequate":   (198, 40, 40),      # Red
    "RCT_NA":           (13, 115, 119),      # Teal (no adequacy yet)
    "CR_Adequate":      (21, 101, 192),      # Blue
    "CR_Inadequate":    (198, 40, 40),       # Red
    "CR_NA":            (21, 101, 192),       # Blue
    "Lesion":           (230, 81, 0),         # Amber-Orange
    "Tooth":            (13, 115, 119),       # Teal
    "Unassigned":       (120, 144, 156),      # Grey
}

# Semi-transparent overlay alpha for filled rectangles (label backgrounds)
LABEL_ALPHA = 200


# ---------------------------------------------------------------------------
# Color Helpers
# ---------------------------------------------------------------------------

def get_finding_color(finding: FindingRecord) -> tuple:
    """Determine the bounding-box RGB color based on category + adequacy."""
    if finding.category == "RCT":
        key = f"RCT_{finding.adequacy}" if finding.adequacy in ("Adequate", "Inadequate") else "RCT_NA"
    elif finding.category == "Coronal Restoration":
        key = f"CR_{finding.adequacy}" if finding.adequacy in ("Adequate", "Inadequate") else "CR_NA"
    elif finding.category == "Lesion":
        key = "Lesion"
    else:
        key = "Unassigned"
    return COLORS.get(key, COLORS["Unassigned"])


def get_finding_label(finding: FindingRecord) -> str:
    """Build the label string for a finding bounding box."""
    tooth = finding.tooth_fdi if finding.tooth_fdi != "Unassigned" else "?"

    if finding.category == "RCT":
        cat = "RCT"
    elif finding.category == "Coronal Restoration":
        cat = "CR"
    else:
        cat = "Lesion"

    label = f"#{tooth} {cat}"

    if finding.category in ("RCT", "Coronal Restoration"):
        if finding.adequacy == "Adequate":
            label += " ✓ Adequate"
        elif finding.adequacy == "Inadequate":
            label += " ✗ Inadequate"

    return label


# ---------------------------------------------------------------------------
# Drawing Functions
# ---------------------------------------------------------------------------

def _get_line_width(image_width: int) -> int:
    """Scale line width based on image resolution."""
    return max(2, int(image_width / 800))


def _get_font(size: int = 14):
    """Load a bold truetype font; fall back to Pillow's scalable default."""
    for name in ("arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    # Without a size, load_default() returns a tiny font that is unreadable
    # once a large OPG is scaled down to fit the screen.
    return ImageFont.load_default(size=size)


def _draw_label(draw: ImageDraw.Draw, text: str, position: tuple,
                bg_color: tuple, font, image_width: int, image_height: int):
    """Draw a text label with a colored background pill above a bbox."""
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    padding_x, padding_y = 4, 2

    x, y = position
    # Clamp to image bounds
    x = max(0, min(x, image_width - text_w - padding_x * 2))
    y = max(0, y - text_h - padding_y * 2 - 2)

    # Draw label background
    label_rect = [x, y, x + text_w + padding_x * 2, y + text_h + padding_y * 2]
    draw.rectangle(label_rect, fill=bg_color)

    # Draw text in white
    draw.text((x + padding_x, y + padding_y), text, fill=(255, 255, 255), font=font)


def draw_findings_on_image(
    image_bytes: bytes,
    findings: List[FindingRecord],
    detected_teeth: Optional[List[ToothDetection]] = None,
    show_categories: Optional[Set[str]] = None,
    show_teeth: bool = False,
    apply_clahe: bool = False,
) -> Image.Image:
    """
    Draw annotated bounding boxes on an OPG image.

    Args:
        image_bytes: Raw bytes of the OPG image.
        findings: List of FindingRecord objects with bounding boxes.
        detected_teeth: Optional list of ToothDetection objects.
        show_categories: Set of category names to display (None = show all).
        show_teeth: Whether to draw FDI tooth bounding boxes.
        apply_clahe: Whether to apply CLAHE contrast enhancement.

    Returns:
        Annotated PIL Image.
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size
    line_width = _get_line_width(w)
    font_size = max(14, int(w / 90))
    font = _get_font(font_size)

    # Optional CLAHE contrast enhancement
    if apply_clahe:
        img = _apply_clahe(img)

    draw = ImageDraw.Draw(img)

    # Draw tooth boxes (if toggled on)
    if show_teeth and detected_teeth:
        tooth_color = COLORS["Tooth"]
        for td in detected_teeth:
            if td.bbox and td.bbox != (0, 0, 0, 0):
                draw.rectangle(td.bbox, outline=tooth_color, width=line_width)
                _draw_label(draw, f"#{td.tooth_fdi}", (td.bbox[0], td.bbox[1]),
                           tooth_color, font, w, h)

    # Draw finding boxes
    for f in findings:
        if f.bbox is None:
            continue
        if show_categories is not None and f.category not in show_categories:
            continue

        color = get_finding_color(f)
        label = get_finding_label(f)

        draw.rectangle(f.bbox, outline=color, width=line_width)
        _draw_label(draw, label, (f.bbox[0], f.bbox[1]), color, font, w, h)

    return img


def _apply_clahe(img: Image.Image) -> Image.Image:
    """Apply CLAHE contrast enhancement to a PIL image."""
    try:
        import cv2
        arr = np.array(img)
        # Convert to LAB color space for luminance-only CLAHE
        lab = cv2.cvtColor(arr, cv2.COLOR_RGB2LAB)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        result = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
        return Image.fromarray(result)
    except ImportError:
        return img


def image_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    """Convert a PIL Image back to bytes."""
    buf = io.BytesIO()
    img.save(buf, format=format)
    buf.seek(0)
    return buf.getvalue()
