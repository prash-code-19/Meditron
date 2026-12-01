# Meditron — Dental OPG AI Evaluation & Reporting Web Application Plan

## 1. Overview & Objectives

**Meditron** is a Streamlit-based clinical decision-support web application designed for dentists to evaluate **Orthopantomogram (OPG)** dental radiographs in batches. It automates the detection of dental structures and clinical findings using pre-trained computer vision models while keeping the dentist firmly in control through a human-in-the-loop manual review and correction workflow.

### Core Requirements
- **Framework & Access**: Deployed on **Streamlit** with **no login, signup, authentication, or authorization**—allowing immediate, frictionless clinical use per session.
- **Automated Detection & Tooth Mapping (FDI Notation)**:
  - Detect teeth and assign **FDI World Dental Federation tooth numbers (`11–48`)**.
  - Detect presence of three clinical categories:
    1. **RCT (Root Canal Treatment)**
    2. **Coronal Restoration**
    3. **Lesion** (e.g., periapical radiolucency / apical lesion)
- **Adequacy Assessment**:
  - When **RCT** is present → classify as **Adequate** or **Inadequate**.
  - When **Coronal Restoration** is present → classify as **Adequate** or **Inadequate**.
- **Human-in-the-Loop Manual Updation**:
  - Because AI models can miss subtle cases or misclassify tooth numbers/adequacy, clinicians can **manually add, edit, or delete** findings for every image across all three categories with FDI tooth numbers and adequacy labels.
- **No-Findings Categorization**:
  - OPG images with **zero detections** across all three categories are placed into a dedicated **"No Findings Detected"** category/bucket.
  - Dentists can still **manually add** findings to any of the three categories on those images, which dynamically reclassifies the image into **"Findings Detected"**.
- **Batch Excel Reporting**:
  - After evaluating a set of OPG images, generate and download a structured **Excel (`.xlsx`) report** mapped cleanly to every patient by their **`fileName`**.

---

## 2. System Architecture & Tech Stack

| Layer | Technology / Library | Purpose |
| :--- | :--- | :--- |
| **Frontend / App Runtime** | `streamlit` | Interactive web UI, batch upload, side-by-side image & editor layout, session state |
| **Inference Engine** | `ultralytics` (YOLOv8) + `rfdetr` (`RFDETRLarge`) + `torch` | Running pre-trained YOLOv8 (lesion) and RF-DETR Large (teeth, RCT, coronal restoration, and adequacy) models |
| **Image Processing** | `Pillow`, `opencv-python-headless`, `numpy` | Image loading, ROI cropping, bounding-box/label rendering, optional CLAHE/contrast enhancement |
| **Data & State Management** | `pandas`, Python `dataclasses` / `pydantic` | Structured findings schema, batch filtering, tabular previews |
| **Excel Export** | `openpyxl` / `xlsxwriter` | Multi-sheet formatted `.xlsx` generation per `fileName` |
| **Configuration** | `pyyaml` | Model file paths, class ID mappings, confidence & spatial-matching thresholds |

### High-Level Data Flow

```text
[Batch OPG Upload (multiple files)]
        │
        ▼
[AI Inference Pipeline (@st.cache_resource — 6 Trained Models)]
  ├── 1. Teeth Detecting Model (All teeth with FDI 11–48 bounding boxes)
  ├── 2. RCT Detection Model (RCT presence bounding boxes)
  ├── 3. Coronal Restoration Model (Coronal restoration bounding boxes)
  ├── 4. Lesion Detection Model (Lesion presence bounding boxes)
  ├── 5. RCT Adequacy Model (Adequate vs. Inadequate RCT bounding boxes)
  ├── 6. Coronal Restoration Adequacy Model (Adequate vs. Inadequate restoration)
  └── 7. Spatial Association (Match findings & adequacy boxes → FDI Tooth #)
        │
        ▼
[Category-Based Router]
  ├── Has RCT                 ──► "RCT" Category View (shows every image + fileName + RCT boxes)
  ├── Has Coronal Restoration ──► "Coronal Restoration" Category View (every image + fileName + CR boxes)
  ├── Has Lesion              ──► "Lesion" Category View (every image + fileName + Lesion boxes)
  └── Has 0 findings          ──► "No Findings Detected" Category View
        │
        ▼
[Interactive Clinical Review & Manual Updation (per image)]
  ├── Browse category-wise (e.g. RCT view shows all RCT OPGs with fileName & RCT boxes)
  ├── Edit/Delete AI detections (fix FDI #, Adequacy, or remove false positives)
  └── Manually Add missed RCT / Coronal Restoration / Lesion (+ FDI # + Adequacy)
        │  (Adding a finding to a "No Findings" image dynamically adds it to that category view)
        ▼
[Excel Report Generator (.xlsx)]
  └── Export Patient Summary + Detailed Findings + Batch Stats keyed by `fileName`
```

---

## 3. Proposed Project Directory Structure

```text
Meditron/
├── app.py                        # Main Streamlit application entry point
├── config.yaml                   # Model paths, class mappings, thresholds, UI defaults
├── requirements.txt              # Python dependencies for Streamlit deployment
├── packages.txt                  # System libs for Streamlit Cloud (e.g., libgl1, libglib2.0-0)
├── .streamlit/
│   └── config.toml               # Theme settings & maxUploadSize configuration
├── models/                       # Directory for the 6 pre-trained model weights (.pt)
│   ├── teeth_detector.pt         # Detects all teeth (FDI 11–48) with bounding boxes
│   ├── rct_detector.pt           # Detects presence of RCT with bounding boxes
│   ├── coronal_restoration.pt    # Detects coronal restoration with bounding boxes
│   ├── lesion_detector.pt        # Detects presence of lesion with bounding boxes
│   ├── rct_adequacy.pt           # Classifies Adequate vs. Inadequate RCT with bounding boxes
│   └── restoration_adequacy.pt   # Classifies Adequate vs. Inadequate coronal restoration
├── src/
│   ├── __init__.py
│   ├── schemas.py                # Dataclasses/enums for Findings, Categories, FDI teeth, ImageResult
│   ├── model_loader.py           # Cached model loading (@st.cache_resource)
│   ├── inference.py              # End-to-end OPG inference & adequacy pipeline
│   ├── matching.py               # Tooth-to-finding spatial matching (IoU & apical proximity)
│   ├── visualization.py          # Drawing color-coded boxes, FDI tags, adequacy badges on OPGs
│   ├── styles.py                 # Consolidated CSS string (light + dark theme custom properties)
│   ├── state_manager.py          # Streamlit session_state helpers, categorization, manual CRUD
│   └── excel_exporter.py         # Formatted multi-sheet Excel report builder
├── assets/
│   └── images/                   # Clinical illustrations & icons (SVG/PNG)
│       ├── logo.svg              # Meditron logo (tooth + cross icon in teal)
│       ├── welcome_hero.svg      # Stylized OPG silhouette for landing state
│       ├── upload_icon.svg       # X-ray film / upload arrow icon for empty uploader
│       ├── no_findings.svg       # Tooth-checkmark icon for "No Findings Detected" state
│       └── bg_pattern.svg        # Faint repeating tooth cross-section pattern for page bg
└── tests/
    ├── test_matching.py          # Unit tests for tooth-to-finding & lesion proximity matching
    ├── test_state_manager.py     # Tests for manual add/edit/delete & category transitions
    └── test_excel_exporter.py    # Tests verifying Excel columns, sheets, and filename mapping
```

---

## 4. AI Model Integration & Inference Pipeline

The inference pipeline orchestrates **6 dedicated pre-trained models** driven by `config.yaml`:

### 4.1 Model Registry (`config.yaml`)
1. **Teeth Detecting Model (`teeth_detector` — RF-DETR Large)**: Detects all teeth in the OPG image with bounding boxes and FDI tooth numbers (`11–18`, `21–28`, `31–38`, `41–48`).
2. **RCT Detection Model (`rct_detector` — RF-DETR Large)**: Detects presence of Root Canal Treatment (RCT) in teeth with bounding boxes in the OPG image.
3. **Lesion Detection Model (`lesion_detector` — YOLOv8)**: Detects presence of periapical/apical lesions with bounding boxes in the OPG image.
4. **Coronal Restoration Model (`coronal_restoration` — RF-DETR Large)**: Detects presence of coronal restorations in teeth with bounding boxes in the OPG image.
5. **RCT Adequacy Model (`rct_adequacy` — RF-DETR Large)**: Classifies between `adequate_rct` and `inadequate_rct` **with bounding boxes** in the OPG image (normalized to `Adequate` / `Inadequate`).
6. **Coronal Restoration Adequacy Model (`restoration_adequacy` — RF-DETR Large)**: Classifies between `adequate_restoration` and `inadequate_restoration` **with bounding boxes** in the OPG image (normalized to `Adequate` / `Inadequate`).
- **Configurable Thresholds**: Independent confidence thresholds and NMS IoU settings per model in `config.yaml` (e.g., lower threshold option for subtle lesions).

### 4.2 Tooth-to-Finding Association Logic (`src/matching.py`)
Assigning the right FDI tooth number to each detected finding requires domain-aware geometry:
1. **RCT & Coronal Restoration**:
   - Typically reside *inside* the detected tooth bounding box.
   - Match using **Intersection over Finding Area (`IoF = intersection / finding_area`)** and **IoU** against all detected FDI tooth boxes, picking the tooth with highest overlap above a minimum threshold.
2. **Lesion (Periapical / Apical Pathology)**:
   - Periapical lesions often sit *beyond the root apex*, partially or mostly outside a tight tooth bounding box.
   - Use an **apically-expanded tooth box** (extending vertically away from the occlusal plane—upward for maxillary `11–28`, downward for mandibular `31–48`) or nearest root-apex centroid distance when direct `IoF` is zero.
3. **Unmatched Findings Fallback**:
   - If a finding cannot be confidently matched to any detected tooth box, retain it with `tooth_fdi = "Unassigned"` and flag it in the UI so the dentist can assign the exact FDI number during manual review.

### 4.3 Adequacy Evaluation Flow
- **Bounding-Box Adequacy Matching (`rct_adequacy` & bbox-based `restoration_adequacy`)**:
  - Run `rct_adequacy` on the OPG image to produce `Adequate` / `Inadequate` RCT bounding boxes.
  - Match each adequacy bounding box to the corresponding detected `RCT` finding (and FDI tooth box) via highest IoU/overlap. If `rct_adequacy` detects an `Adequate`/`Inadequate` RCT box directly, it also serves as confirmation/label for that tooth's RCT.
- **Crop-Based Classification Fallback (if `restoration_adequacy` operates on cropped ROIs)**:
  - For each detected Coronal Restoration, crop the associated tooth/crown bounding box (with configurable padding, e.g., 10–15%) → run `restoration_adequacy` → assign `Adequate` or `Inadequate`.
- *(The inference wrapper abstracts both modes via `adequacy_mode: "full_image_bbox" | "crop_classifier"` in `config.yaml`.)*

---

## 5. Data Schema & Session State Design

Each uploaded OPG image is tracked in `st.session_state["cases"]` keyed by a unique `case_id` while preserving the exact `file_name` for reporting.

### 5.1 Core Data Models (`src/schemas.py`)

- **Valid FDI Teeth List**:
  - Quadrant 1 (Upper Right): `18, 17, 16, 15, 14, 13, 12, 11`
  - Quadrant 2 (Upper Left): `21, 22, 23, 24, 25, 26, 27, 28`
  - Quadrant 3 (Lower Left): `31, 32, 33, 34, 35, 36, 37, 38`
  - Quadrant 4 (Lower Right): `48, 47, 46, 45, 44, 43, 42, 41`

- **`FindingRecord`**:
  - `finding_id`: `str` (UUID)
  - `category`: `"RCT"` | `"Coronal Restoration"` | `"Lesion"`
  - `tooth_fdi`: `str` (`"11"`–`"48"` or `"Unassigned"`)
  - `adequacy`: `"Adequate"` | `"Inadequate"` | `"N/A"` *(strictly `"N/A"` for Lesion; required `"Adequate"` or `"Inadequate"` for RCT and Coronal Restoration)*
  - `source`: `"AI"` | `"AI (Modified)"` | `"Manual"`
  - `confidence`: `Optional[float]` (`None` for manual additions)
  - `bbox`: `Optional[tuple[int, int, int, int]]`
  - `notes`: `str`

- **`ImageCase`**:
  - `case_id`: `str`
  - `file_name`: `str` *(exact uploaded filename, e.g., `patient_042.jpg`)*
  - `image_bytes`: `bytes`
  - `findings`: `list[FindingRecord]`
  - `detected_teeth`: `list[ToothDetection]` *(used for optional tooth-box overlay)*
  - `review_status`: `"Pending Review"` | `"Reviewed"`
  - `clinician_notes`: `str`
  - **Computed Property — `bucket_category`**:
    - Returns **`"No Findings Detected"`** if `len(findings) == 0`
    - Returns **`"Findings Detected"`** if `len(findings) > 0`

> **Dynamic Category Transition**: Whenever a dentist manually adds a finding to an image in `"No Findings Detected"`, `len(findings)` becomes `>= 1` and its `bucket_category` automatically transitions to `"Findings Detected"`. Conversely, deleting all false-positive AI detections moves an image into `"No Findings Detected"`.

---

## 6. Frontend Design System & Visual Identity

The application should feel like a **professional clinical instrument**—simple, bright, precise, and immediately usable. All custom styling is injected via `st.markdown(..., unsafe_allow_html=True)` using a single consolidated `<style>` block loaded from `src/styles.py` (or an inline CSS string).

### 6.1 Color Palette

| Token | Light Theme | Dark Theme | Usage |
| :--- | :--- | :--- | :--- |
| `--primary` | `#0D7377` (Deep Teal) | `#14919B` (Brighter Teal) | Primary buttons, active tab underline, sidebar accent bar, logo text |
| `--primary-hover` | `#0A5C5F` | `#17A5B0` | Hover state for primary interactive elements |
| `--secondary` | `#1B2A4A` (Navy) | `#C8D6E5` (Soft Slate) | Section headings, header bar background, strong labels |
| `--accent-mint` | `#B2DFDB` (Soft Mint) | `#1A3C3A` (Dark Mint) | Active category tab background fill, selected card highlight border, info callout background |
| `--bg-page` | `#F5F7FA` (Cool Off-White) | `#0F1923` (Deep Navy-Black) | Full page background |
| `--bg-card` | `#FFFFFF` | `#182635` | Cards, panels, sidebar sections |
| `--bg-card-hover` | `#F0F4F8` | `#1E3045` | Hover state for image cards in gallery |
| `--border` | `#D5DDE5` | `#2A3A4E` | Card borders, divider lines, input field borders |
| `--border-active` | `#0D7377` | `#14919B` | Focused input border, selected card border |
| `--text-primary` | `#1B2A4A` (Navy) | `#E8EDF2` | Body text, labels, `fileName` headers |
| `--text-secondary` | `#5A6B7D` | `#8899AA` | Confidence scores, secondary labels, timestamps |
| `--text-on-primary` | `#FFFFFF` | `#FFFFFF` | Text on primary-colored buttons and badges |
| `--adequate` | `#2E7D32` (Clinical Green) | `#43A047` | "Adequate" badges, adequate status fills in tables, bounding-box labels |
| `--adequate-bg` | `#E8F5E9` | `#1B3A1B` | Light fill behind adequate badges/rows |
| `--inadequate` | `#C62828` (Clinical Red) | `#EF5350` | "Inadequate" badges, pathology alerts, inadequate bounding-box labels |
| `--inadequate-bg` | `#FFEBEE` | `#3A1B1B` | Light fill behind inadequate badges/rows |
| `--lesion` | `#E65100` (Amber-Orange) | `#FF8A50` | Lesion bounding boxes and badges (distinct from red = inadequate) |
| `--lesion-bg` | `#FFF3E0` | `#3A2A1B` | Light fill behind lesion rows |
| `--ai-badge` | `#1565C0` (Blue) | `#42A5F5` | "AI" source badge |
| `--manual-badge` | `#6A1B9A` (Purple) | `#AB47BC` | "Manual" source badge |
| `--no-findings` | `#78909C` (Neutral Grey) | `#546E7A` | "No Findings Detected" badge and row fills |

> **Rule**: Red/warm tones are **strictly reserved** for pathology indicators (`Inadequate`, `Lesion`) and destructive actions (delete). They never appear in navigation, branding, or decorative elements.

### 6.2 Bounding-Box Color Mapping (OPG Overlay Rendering)

These colors are used by `src/visualization.py` when drawing bounding boxes and labels directly on the OPG image (not CSS—these are Pillow/OpenCV BGR/RGB draw colors):

| Category / Label | Box Color (RGB) | Label Background | Usage |
| :--- | :--- | :--- | :--- |
| FDI Tooth Box | `(13, 115, 119)` Teal | Semi-transparent teal fill | Optional tooth outlines when "Show FDI Boxes" is toggled on |
| RCT (Adequate) | `(46, 125, 50)` Green | Solid green | `#36 RCT ✓ Adequate` |
| RCT (Inadequate) | `(198, 40, 40)` Red | Solid red | `#36 RCT ✗ Inadequate` |
| Coronal Restoration (Adequate) | `(21, 101, 192)` Blue | Solid blue | `#16 CR ✓ Adequate` |
| Coronal Restoration (Inadequate) | `(198, 40, 40)` Red | Solid red | `#16 CR ✗ Inadequate` |
| Lesion | `(230, 81, 0)` Amber-Orange | Solid amber | `#46 Lesion` |
| Unassigned / Flagged | `(120, 144, 156)` Grey | Dashed grey | Findings not yet matched to a tooth |

- **Line Width**: 2–3 px for standard resolution; scale to `max(2, int(image_width / 800))` for high-res OPGs.
- **Label Font**: Bold monospace or sans-serif, white text on the colored background pill, placed just above the top-left corner of the bounding box (or inside if near the image edge).
- **Adequacy Suffix**: Always append `✓ Adequate` or `✗ Inadequate` to RCT and CR labels to make status scannable at a glance.

### 6.3 Typography

| Element | Font | Weight | Size | Color Token |
| :--- | :--- | :--- | :--- | :--- |
| App title / Logo | `'Inter', 'Segoe UI', system-ui, sans-serif` | 700 (Bold) | 1.5 rem | `--primary` |
| Section headers (H2) | Same stack | 600 (Semi-Bold) | 1.15 rem | `--secondary` |
| Card headers / `fileName` | Same stack | 600 | 0.95 rem | `--text-primary` |
| Body / findings text | Same stack | 400 (Regular) | 0.875 rem | `--text-primary` |
| Badges (AI, Manual, Adequate) | Same stack | 600 | 0.75 rem | `--text-on-primary` on colored bg |
| Secondary / meta (confidence, counts) | Same stack | 400 | 0.8 rem | `--text-secondary` |
| Monospace (FDI tooth numbers in overlays) | `'JetBrains Mono', 'Cascadia Code', monospace` | 500 | 0.8 rem | — |

- Loaded via Google Fonts `<link>` or system fallback stack—no heavy web-font downloads.
- **Line height**: 1.5 for body text, 1.3 for compact card rows.
- **Letter spacing**: Slightly increased (`0.01em`) on badge text for readability at small sizes.

### 6.4 Component Styling

#### Cards (Image Cards, Finding Cards, Summary Cards)
- **Border**: 1 px solid `--border`, `border-radius: 8px`.
- **Shadow**: `0 1px 3px rgba(0,0,0,0.06)` — restrained, no heavy drop shadows.
- **Padding**: `12px 16px` for compact clinical density.
- **Hover**: Border transitions to `--border-active`, background shifts to `--bg-card-hover`.
- **Selected / Active Card**: Left border accent `3px solid --primary`, background `--accent-mint`.

#### Buttons
- **Primary** (Analyze, Export, Add Finding): `background: --primary`, `color: --text-on-primary`, `border-radius: 6px`, `padding: 8px 20px`, `font-weight: 600`. Hover → `--primary-hover`.
- **Secondary** (Mark Reviewed, Toggle Overlay): `background: transparent`, `border: 1px solid --border`, `color: --text-primary`. Hover → `--bg-card-hover` fill.
- **Destructive** (Delete Finding): `background: transparent`, `color: --inadequate`, `border: 1px solid --inadequate`. Hover → `--inadequate-bg` fill. *(Red reserved for destructive/pathology only.)*
- All buttons: `cursor: pointer`, subtle `transition: all 0.15s ease`.

#### Badges / Pills
- Small rounded pills (`border-radius: 12px`, `padding: 2px 10px`, `font-size: 0.75rem`, `font-weight: 600`).
- Color fills per type: `--adequate` / `--inadequate` / `--lesion` / `--ai-badge` / `--manual-badge` / `--no-findings`.
- Text is always `--text-on-primary` (white) for sufficient contrast on colored background.

#### Category Navigation Tabs
- Rendered as a horizontal tab bar across the top of the main workspace area (via `st.tabs` or custom HTML `<div>` row).
- **Inactive tab**: `color: --text-secondary`, `border-bottom: 2px solid transparent`.
- **Active tab**: `color: --primary`, `border-bottom: 3px solid --primary`, `background: --accent-mint` (subtle fill).
- Each tab label includes a count badge: e.g., `RCT (5)`, `Lesion (2)`, `No Findings (12)`.

#### Form Inputs (Dropdowns, Sliders, Text Fields)
- `border: 1px solid --border`, `border-radius: 6px`, `background: --bg-card`.
- On focus: `border-color: --border-active`, `box-shadow: 0 0 0 2px rgba(13,115,119,0.15)` (teal glow).
- Labels: `font-weight: 600`, `color: --text-primary`, `font-size: 0.8rem`, placed above the input.

#### Progress Bar (Batch Analysis)
- Track: `--bg-card` with `--border` outline.
- Fill: Gradient from `--primary` to `--accent-mint` (left to right), animated.
- Text overlay: `"Analyzing 3/15 — Running RCT Adequacy Model..."` in `--text-secondary`.

### 6.5 Clinical Imagery & Illustrations

Small, tasteful clinical imagery adds professional character without competing with the OPG data:

| Placement | Content | Sizing & Style |
| :--- | :--- | :--- |
| **Welcome / Landing State** (before any upload) | A compact hero illustration: stylized OPG panoramic silhouette with a subtle tooth grid overlay and the Meditron wordmark. Alternatively a clean SVG of a dental mirror + explorer instruments. | Max height `120px`, centered, `opacity: 0.6` so it recedes visually. |
| **Upload Empty State** (uploader area, no files yet) | A light outlined illustration of an X-ray film or a tooth icon with an upload arrow. Accompanied by helper text: *"Drop OPG images here or click to browse"*. | `64×64 px` icon, `--text-secondary` color, centered within a dashed `--border` drop zone. |
| **No Findings Detected Empty State** | A subtle checkmark-tooth icon or a clean "all clear" illustration (tooth outline with a small check). Text: *"No RCT, Coronal Restoration, or Lesion detected by AI. You may add findings manually below."* | `48×48 px` icon, `--no-findings` tint. |
| **Page Background Detail** (optional) | A very faint repeating pattern of simplified tooth cross-section line art tiled across `--bg-page`. | `opacity: 0.03` (light theme) / `0.02` (dark theme) — barely perceptible, adding texture without distraction. |
| **Sidebar Logo Area** | Small Meditron logo (tooth + cross icon in `--primary` teal) with the app name in bold. | `32×32 px` icon beside `1.25rem` bold text. |

> **Rule**: All clinical illustrations are **secondary** to the uploaded dental images and data panels. They use muted opacity, small sizing, and neutral/teal tones. No photographs of actual patients or graphic clinical images in decorative positions.

- Illustration assets stored in `assets/images/` as lightweight SVGs or small PNGs.
- Loaded via `st.image()` with constrained `width`, or embedded as `background-image` in CSS with `opacity` control.

### 6.6 Layout Principles & Spacing

- **Page max-width**: Constrain the main content area to `~1200px` centered (via Streamlit's wide mode + CSS `max-width` on `.block-container`) to prevent ultra-wide-monitor sprawl.
- **Sidebar width**: Streamlit default (`~300px`), no wider, to maximize image display space.
- **Grid density**: Compact clinical density — `8px` gaps between badge elements, `12px` card padding, `16px` between cards. No excessive whitespace.
- **Image display**: OPG images fill the available column width (responsive), maintaining aspect ratio, with a thin `1px --border` frame and `border-radius: 4px`.
- **Z-ordering**: Sticky category tab bar at the top of the main area; image cards scroll beneath. Sidebar is Streamlit-native (always sticky).

### 6.7 Theme Toggle (Light ↔ Dark)

- Implemented via Streamlit's built-in theme support in `.streamlit/config.toml` **plus** a CSS toggle using `@media (prefers-color-scheme: dark)` or Streamlit's `st.get_option("theme.base")` to swap the CSS custom properties above.
- Both themes share the same layout, component shapes, and illustration assets — only the color token values change.
- **Dark theme specifics**: Card backgrounds become `--bg-card: #182635` (dark navy-grey), borders lighten slightly, text inverts to light values, and clinical imagery/illustration opacity drops by ~30% to avoid glowing against the dark background.
- **Config in `.streamlit/config.toml`**:
  ```toml
  [theme]
  base = "light"
  primaryColor = "#0D7377"
  backgroundColor = "#F5F7FA"
  secondaryBackgroundColor = "#FFFFFF"
  textColor = "#1B2A4A"
  font = "sans serif"
  ```

---

## 7. UI/UX & Streamlit Application Workflow

The UI is designed as a clean, high-contrast clinical workspace without login screens.

### 7.1 Sidebar — Batch Upload, Settings & Category Navigation
1. **Batch Uploader**:
   - `st.file_uploader("Upload OPG Images", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"], accept_multiple_files=True)`
   - **"Analyze Uploaded OPGs"** button with progress bar (`st.progress`) showing per-image inference status across the 6 models.
   - Optional expandable **"Detection Settings"** (per-model confidence sliders for Teeth, RCT, Coronal Restoration, Lesion, and Adequacy; Reset Batch button).
2. **Category Tabs / Filter Views (Primary Navigation)**:
   - **`RCT` (`N_rct`)**: Shows **every image (`fileName`) that has RCT** (AI-detected or manually added), rendered with **RCT bounding boxes** (plus FDI tooth numbers & `Adequate` / `Inadequate` labels).
   - **`Coronal Restoration` (`N_cr`)**: Shows **every image (`fileName`) that has Coronal Restoration**, rendered with **Coronal Restoration bounding boxes** (plus FDI tooth numbers & `Adequate` / `Inadequate` labels).
   - **`Lesion` (`N_lesion`)**: Shows **every image (`fileName`) that has Lesion**, rendered with **Lesion bounding boxes** (plus FDI tooth numbers).
   - **`No Findings Detected` (`N_none`)**: Shows **every image (`fileName`) with 0 findings** across all three categories, with full manual-add controls so doctors can add any missed RCT, Coronal Restoration, or Lesion.
   - **`All Images` (`N_total`)**: Shows the complete batch with all active overlays.
   - *(Note: An image with multiple findings—e.g., both RCT and Lesion—appears in both the `RCT` category view and the `Lesion` category view, each focused on that category's bounding boxes by default.)*

### 7.2 Main Workspace — Category-Focused Image Gallery & Evaluation

When a doctor selects a category (for example, **`RCT`**), the main workspace displays:
- **Category View Mode Toggle**:
  - **Multi-Image Category Feed (Default)**: Lists **every matching image with its `fileName` header and annotated OPG with that category's bounding boxes** (e.g., every RCT image in the RCT tab, showing its `fileName` and RCT bounding boxes directly), with an expandable/inline **"Edit / Add Findings"** panel under each image. *(Paginated if batch > 10 images for fast rendering.)*
  - **Focused Single-Image Review**: Click any `fileName` to inspect it in a large two-column view (Annotated OPG on the left, Findings Editor + Manual Add on the right) with Previous / Next buttons.

#### Annotated OPG Image Viewer Controls
- Displays `fileName` prominently as the header + category badges.
- **Overlay Controls**:
  - Defaults to showing the **active category's bounding boxes** (e.g., only RCT boxes when inside the `RCT` category), with optional checkboxes to also toggle on `Other Categories` or `FDI Tooth Boxes`.
  - Optional radiograph **Contrast Enhancement (CLAHE)** toggle to help dentists spot faint periapical lesions or missed root fillings during manual inspection.
- Color-coded bounding boxes and crisp labels (e.g., `#36 RCT (Inadequate)`, `#16 CR (Adequate)`, `#46 Lesion`).

#### Right Column: Findings Review & Manual Updation Panel
Organized cleanly into two parts:

1. **Detected / Recorded Findings List (Grouped by Category: RCT, Coronal Restoration, Lesion)**
   - Each finding row displays:
     - **Source Badge**: `AI`, `AI (Modified)`, or `Manual`
     - **FDI Tooth Number** (`selectbox` with `11–48`, allowing instant correction)
     - **Adequacy Selector** (`Adequate` / `Inadequate` for RCT and Coronal Restoration; hidden/disabled for Lesion)
     - **Confidence Score** (if AI-detected)
     - **Delete (`🗑️`)** button to remove false positives
   - Changing a tooth number or adequacy status automatically marks `source = "AI (Modified)"`.

2. **Manual Add Finding Form (Always Available — Including on "No Findings Detected" Images)**
   - Clear callout when viewing a `"No Findings Detected"` image: *"No AI findings detected. Review the OPG and manually add any missed RCT, Coronal Restoration, or Lesion below."*
   - **Form Inputs**:
     - **Category**: Radio/Select (`RCT`, `Coronal Restoration`, `Lesion`)
     - **FDI Tooth Number**: Dropdown (`11–48`, organized or searchable by quadrant)
     - **Adequacy** *(shown dynamically when Category is `RCT` or `Coronal Restoration`)*: `Adequate` | `Inadequate`
     - **Note (optional)**: Short clinical comment
     - **"Add Finding"** button → Immediately appends to `findings`, updates the summary counts, and reclassifies the image if it was in `"No Findings Detected"`.

3. **Case Sign-Off Controls**:
   - Optional overall **Patient Clinical Note** text field.
   - **"Mark as Reviewed & Next →"** button to streamline moving through large batches.

### 7.3 Batch Review Summary & Excel Export Panel
- Located in a dedicated **"Batch Summary & Export"** tab (or bottom section) showing a live table of all uploaded `fileName`s, their category (`Findings Detected` / `No Findings Detected`), summary of findings per category, and review status.
- **Download Button**: `st.download_button` generating and downloading `Meditron_OPG_Report_<timestamp>.xlsx`.

---

## 8. Excel Report Specification (`.xlsx`)

Generated in-memory via `BytesIO` + `openpyxl` so no temporary files linger on disk. Every patient is strictly identified by their **`fileName`**.

### Sheet 1: `Patient_Summary` (One Row per `fileName`)
| Column | Description / Example |
| :--- | :--- |
| `File Name` | `patient_001.jpg` |
| `Evaluation Category` | `Findings Detected` or `No Findings Detected` |
| `Review Status` | `Reviewed` or `Pending Review` |
| `RCT Present` | `Yes` / `No` |
| `RCT Findings (Tooth & Adequacy)` | `16 (Adequate); 36 (Inadequate)` or `None` |
| `Coronal Restoration Present` | `Yes` / `No` |
| `Coronal Restoration Findings (Tooth & Adequacy)` | `16 (Adequate); 24 (Inadequate)` or `None` |
| `Lesion Present` | `Yes` / `No` |
| `Lesion Tooth Numbers (FDI)` | `36, 46` or `None` |
| `Total Findings Count` | Integer count (`0` for No Findings) |
| `Manual Additions / Edits` | `Yes` / `No` (count of manual/edited items) |
| `Clinician Notes` | Free-text notes if entered |

### Sheet 2: `Detailed_Findings` (Normalized Per-Finding Table)
- One row per finding per `fileName` (and a single explicit `No Findings Detected` row for zero-finding images so every `fileName` is represented here too):
  - `File Name` | `FDI Tooth Number` | `Category` (`RCT` / `Coronal Restoration` / `Lesion` / `None`) | `Adequacy` (`Adequate` / `Inadequate` / `N/A`) | `Detection Source` (`AI` / `AI (Modified)` / `Manual` / `N/A`) | `AI Confidence` | `Finding Notes`

### Sheet 3: `Batch_Statistics`
- Summary KPIs for the evaluated set:
  - Total OPG Images Evaluated
  - Images with Findings Detected vs. Images with No Findings Detected
  - Total RCTs (Adequate vs. Inadequate)
  - Total Coronal Restorations (Adequate vs. Inadequate)
  - Total Lesions
  - AI vs. Manual vs. AI-Modified Counts

### Formatting Polish
- Frozen header rows, auto-fitted column widths, wrapped text, conditional/status fills (e.g., soft green for `Adequate`, soft red/amber for `Inadequate`, neutral gray for `No Findings Detected`).

---

## 9. Deployment & Non-Functional Considerations

- **No Auth / Open Access**: No user database, login page, or role checks; all state lives ephemerally in each browser tab's `st.session_state`.
- **Model Caching & Low-Memory Deployment**:
  - Locally, models can be cached via `@st.cache_resource` (`low_memory_mode: false`).
  - For memory-constrained free hosting (e.g., Streamlit Community Cloud 1 GB RAM), `low_memory_mode: true` runs `run_batch_sequential` (loads 1 model at a time, runs it across the batch, then unloads it) and auto-downloads missing `.pt` weights from a Hugging Face Model Hub repo (`HF_REPO_ID`).
- **Duplicate Filename Handling**: If two uploaded files share the same `fileName`, either deduplicate or disambiguate cleanly (e.g., warn the user or append a suffix) so Excel rows remain unambiguous.
- **Streamlit Configuration (`.streamlit/config.toml`)**:
  - Increase `maxUploadSize` (e.g., `500` MB) to support batches of high-resolution OPG images.
  - Set a clean clinical light theme.
- **Environment Dependencies**:
  - Use `opencv-python-headless` (instead of `opencv-python`) in `requirements.txt` and include `libgl1` / `libglib2.0-0` in `packages.txt` for smooth deployment on Streamlit Community Cloud, Docker, or Linux servers.

---

## 10. Phased Implementation Roadmap

### Phase 1: Project Scaffolding & Schemas
- Set up directory structure (including `assets/images/`), `requirements.txt`, `.streamlit/config.toml`, and `config.yaml`.
- Implement `src/schemas.py` (FDI constants, `FindingRecord`, `ImageCase`, validation rules) and `src/state_manager.py`.
- Create `src/styles.py` with the full CSS custom-property design system (light + dark theme tokens, card styles, badge styles, button styles, tab bar styles) as described in Section 6.
- Create or source SVG illustration assets (`logo.svg`, `welcome_hero.svg`, `upload_icon.svg`, `no_findings.svg`, `bg_pattern.svg`) in `assets/images/`.

### Phase 2: Inference & Tooth-Finding Matching Pipeline
- Implement `src/model_loader.py` with `@st.cache_resource` for all 6 models (`teeth_detector`, `rct_detector`, `lesion_detector`, `coronal_restoration`, `rct_adequacy`, `restoration_adequacy`).
- Implement `src/matching.py` (IoF/IoU matching for RCT, Coronal Restoration, and bounding-box adequacy predictions; apical-extension matching for Lesion).
- Implement `src/inference.py` connecting all 6 models and routing images into category views (`RCT`, `Coronal Restoration`, `Lesion`, `No Findings Detected`).
- Implement `src/visualization.py` for category-specific bounding-box rendering (showing only the active category's boxes by default, plus optional overlays and CLAHE contrast toggle).

### Phase 3: Streamlit UI & Manual Updation Workflow
- Build `app.py` with sidebar batch uploader, category navigation (`RCT`, `Coronal Restoration`, `Lesion`, `No Findings Detected`, `All Images`), category-focused image gallery showing every matching `fileName` with its bounding boxes, single-image deep-review mode, inline AI finding editor, and manual add form.
- Apply the design system from `src/styles.py`: inject the CSS block, wire clinical illustrations into empty states (welcome, upload, no-findings), apply the teal/navy identity to headers and tabs, and ensure light/dark theme toggle works via `.streamlit/config.toml` + CSS custom properties.
- Wire dynamic transitions so adding a finding to a `No Findings Detected` image immediately places it into the corresponding category view (`RCT`, `Coronal Restoration`, or `Lesion`).

### Phase 4: Excel Report Generation
- Implement `src/excel_exporter.py` producing the 3-sheet formatted `.xlsx` workbook (`Patient_Summary`, `Detailed_Findings`, `Batch_Statistics`) keyed by `fileName`.
- Integrate preview table and `st.download_button` in `app.py`.

### Phase 5: Testing & Deployment Verification
- Write `pytest` unit tests for matching geometry, manual CRUD + category switching, and Excel export structure.
- Smoke-test end-to-end with sample OPGs (including edge cases: 0-finding OPGs, multiple findings on one tooth, missed detections added manually, false positives deleted).
- Verify Streamlit deployment locally (`streamlit run app.py`) and prepare cloud/container deployment instructions.

---

## 11. Pre-Implementation Checklist (Details Needed to Wire Your Models)

Before implementing `src/inference.py` and `config.yaml`, confirm the following details about your 6 trained weights:
1. **Model Files & Framework**: Are all 6 models YOLOv8 `.pt` weights (`ultralytics`), or is `coronal_restoration_adequacy` a standalone PyTorch/timm classifier?
2. **Adequacy Model Mode for Coronal Restoration**: Does `coronal_restoration_adequacy` output bounding boxes on the full OPG (like `rct_adequacy`), or does it classify cropped tooth/restoration ROIs?
3. **Class ID Mappings**: Exact class index → label mappings for `teeth_detector` (e.g., `0 -> "11"`, ..., `31 -> "48"`), `rct_detector`, `lesion_detector`, `coronal_restoration`, `rct_adequacy` (`0/1` → `Adequate`/`Inadequate`), and `coronal_restoration_adequacy`.
