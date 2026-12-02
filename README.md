title: Meditron
emoji: 🦷
colorFrom: teal
colorTo: blue
sdk: streamlit
sdk_version: 1.45.1
app_file: app.py
pinned: falseMeditron — Dental OPG AI Evaluation & ReportingMeditron is an interactive clinical decision-support workstation built with Streamlit for automated evaluation, FDI tooth mapping, adequacy grading, and structured reporting of dental Orthopantomogram (OPG) radiographs.Key FeaturesMulti-Model AI Diagnostic Pipeline: Runs six specialized deep learning models to detect teeth, dental treatments, pathologies, and treatment adequacy on panoramic radiographs.Automated FDI Tooth Numbering: Maps detected findings to standard FDI World Dental Federation notation (11–48) with optional visual tooth bounding-box overlays.Interactive Clinical Review Workstation:Category-based filtering tabs (RCT, Restoration, Lesion, No Findings, All OPGs, and Export Report).Real-time CLAHE radiographic contrast enhancement toggle for inspecting subtle periapical lesions and root-canal obturations.Inline human-in-the-loop editing: adjust FDI tooth assignments, modify adequacy labels, add missed findings manually, and record clinician notes.Case review tracking (Pending vs. Reviewed) across batch uploads.Structured Excel Report Generation (.xlsx): Exports multi-sheet clinical evaluation summaries and per-tooth finding breakdowns with a single click.Modern Clinical UI: Includes a Light/Dark mode toggle, startup workstation splash screen, and custom medical vector graphics.Six-Model AI ArchitectureMeditron orchestrates six specialized computer vision models hosted on Hugging Face Hub and loaded dynamically at runtime:#Model ComponentConfig KeyClinical Task1Teeth Detectorteeth_detectorDetects individual teeth and assigns standard FDI numbering (11–48).2RCT Detectorrct_detectorIdentifies Root Canal Treatments (endodontic fillings) across the dental arch.3Coronal Restoration Detectorcoronal_restorationDetects crowns, fillings, and coronal dental restorations.4Periapical Lesion Detectorlesion_detectorIdentifies periapical radiolucencies and endodontic lesions.5RCT Adequacy Classifierrct_adequacyEvaluates detected root canal treatments as Adequate or Inadequate.6Restoration Adequacy Classifierrestoration_adequacyEvaluates detected coronal restorations as Adequate or Inadequate.Deployment Optimization: Supports low_memory_mode in config.yaml for sequential model loading and inference on memory-constrained cloud environments (such as Streamlit Community Cloud or Hugging Face Spaces).Project StructureMeditron-main/
├── app.py                     # Main Streamlit application & clinical UI
├── config.yaml                # Model confidence thresholds, Hugging Face repo IDs & deployment flags
├── requirements.txt           # Python dependencies
├── .streamlit/
│   └── config.toml            # Streamlit server & theme configuration
├── assets/
│   └── images/
│       ├── logo.svg           # Meditron vector emblem
│       ├── welcome_hero.svg   # Clinical dental arch hero graphic
│       └── no_findings.svg    # Empty-state status icon
└── src/
    ├── schemas.py             # Data classes (ImageCase, Finding) & FDI constants
    ├── model_loader.py        # Hugging Face weight downloader & model loader
    ├── inference.py           # 6-model detection, FDI matching & adequacy pipeline
    ├── state_manager.py       # Session state management & batch statistics
    ├── visualization.py       # Bounding-box rendering & CLAHE enhancement
    ├── excel_exporter.py      # Formatted .xlsx clinical report generator
    └── styles.py              # Light/Dark CSS design system & animations
Local Installation & Setup1. Clone the Repositorygit clone https://github.com/<YOUR_USERNAME>/Meditron.git
cd Meditron
2. Create a Virtual Environment & Install Dependenciespython3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
3. Configure Model Weights (Hugging Face)Ensure config.yaml points to your Hugging Face model repository/weights (or set HF_TOKEN in your environment / .streamlit/secrets.toml if your model repository is private):# .streamlit/secrets.toml (only required for private Hugging Face repositories)
HF_TOKEN = "hf_your_huggingface_token_here"
4. Run the Applicationstreamlit run app.py
Open http://localhost:8501 in your browser.Cloud Deployment (Streamlit / Hugging Face Spaces)Push this repository to GitHub (ensuring venv/ and local .pt weights are excluded via .gitignore).Connect the repository to Streamlit Community Cloud (or Hugging Face Spaces using the YAML frontmatter at the top of this file).If using private Hugging Face model weights, add HF_TOKEN in your deployment platform's Secrets settings.Keep low_memory_mode: true enabled in config.yaml if deploying on a 1 GB–2 GB RAM instance.DisclaimerMeditron is intended for academic research and clinical decision-support assistance only. All AI-generated detections and adequacy assessments must be verified by a qualified dental professional prior to clinical diagnosis or treatment planning.
