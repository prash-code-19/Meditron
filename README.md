---
title: Meditron
emoji: 🦷
colorFrom: teal
colorTo: blue
sdk: streamlit
sdk_version: 1.45.1
app_file: app.py
pinned: false
---

# Meditron — Dental OPG AI Evaluation & Reporting

**Meditron** is a clinical AI decision-support workstation built with **Streamlit** for automated evaluation, FDI tooth mapping, adequacy grading, and structured reporting of dental Orthopantomograms (OPGs). Pre-trained model weights are hosted on **Hugging Face Hub** and loaded dynamically for inference.

---

## Key Features

- **Multi-Model AI Pipeline (6 Specialized Models):**
  1. **Teeth Detector:** Detects and maps individual teeth using the **FDI two-digit numbering system** (`11`–`48`).
  2. **RCT Detector:** Identifies teeth with Root Canal Treatment (endodontic obturation).
  3. **Coronal Restoration Detector:** Detects fillings, crowns, and coronal restorations.
  4. **Periapical Lesion Detector:** Flags radiolucencies and periapical pathologies.
  5. **RCT Adequacy Classifier:** Evaluates root canal fillings as **Adequate** or **Inadequate**.
  6. **Restoration Adequacy Classifier:** Evaluates coronal restorations as **Adequate** or **Inadequate**.
- **Interactive Clinical Review Workstation:**
  - Categorized views (**RCT**, **Restoration**, **Lesion**, **No Findings**, **All OPGs**, and **Export Report**).
  - Real-time bounding-box overlays with toggles for **FDI Teeth**, **All Categories**, and **CLAHE Radiograph Enhancement**.
  - Inline clinician controls to edit FDI tooth assignments, modify adequacy grades, delete false positives, add missed findings manually, and mark radiographs as **Reviewed**.
- **Configurable Confidence Thresholds & Memory Modes:**
  - Sidebar sliders to tune detection confidence per model prior to batch inference.
  - Supports both cached model loading and sequential `low_memory_mode` for resource-constrained deployments.
- **Automated Clinical Excel Reporting:**
  - Generates a downloadable multi-metric `.xlsx` batch evaluation report summarizing counts, adequacy splits, and review statuses.
- **Modern Clinical UI:**
  - Supports **Light Mode** and **Dark Mode**, custom SVG branding, a startup initialization screen, and an animated clinical background watermark.

---

## Project Structure

```text
Meditron-main/
├── app.py                     # Main Streamlit application & UI workflow
├── config.yaml                # Model repository IDs, thresholds, and deployment flags
├── requirements.txt           # Python dependencies
├── .streamlit/
│   └── config.toml            # Streamlit server configuration (maxUploadSize = 500 MB)
├── assets/
│   └── images/
│       ├── logo.svg           # Meditron vector emblem
│       ├── welcome_hero.svg   # Welcome banner graphic
│       └── no_findings.svg    # Empty-state clinical icon
└── src/
    ├── styles.py              # Light/Dark CSS design system & animated background
    ├── schemas.py             # FDI tooth definitions, categories, and data models
    ├── state_manager.py       # Session state & batch review management
    ├── model_loader.py        # Hugging Face Hub weight fetching & model initialization
    ├── inference.py           # Multi-model OPG detection & adequacy pipeline
    ├── visualization.py       # Bounding-box rendering & CLAHE image enhancement
    └── excel_exporter.py      # Structured .xlsx clinical report generator
```

---

## Local Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<YOUR_USERNAME>/<REPO_NAME>.git
   cd <REPO_NAME>
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Linux / macOS
   # venv\Scripts\activate         # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Streamlit app:**
   ```bash
   streamlit run app.py
   ```

---

## Deployment (Streamlit Cloud / Hugging Face Spaces)

- **Model Weights:** Model weights are fetched automatically from **Hugging Face** as configured in `config.yaml` (if using a private Hugging Face repository, add `HF_TOKEN` to your Streamlit Secrets or Space Environment Variables).
- **Entry Point:** `app.py`
- **SDK Version:** Streamlit `1.45.1`

---

## Clinical Disclaimer

*Meditron is intended strictly for academic research and clinical decision-support assistance. All AI-generated detections and adequacy classifications must be verified by a licensed dental professional before clinical diagnosis or treatment planning.*
