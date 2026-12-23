"""
Meditron — Dental OPG AI Evaluation & Reporting Web Application.
Includes Light/Dark mode toggle, startup clinical loading screen,
fixed animated stethoscope + pulse background layer, and full-hitbox controls.
"""

import streamlit as st
import yaml
import copy
import os
import base64
from datetime import datetime

from src.styles import (
    inject_styles, source_badge, category_badge,
    review_badge, no_findings_badge, stat_card_html, stat_row_html,
)
from src.schemas import (
    CATEGORIES, ADEQUACY_OPTIONS, ADEQUACY_CATEGORIES,
    FDI_TEETH_STR, ImageCase,
)
from src.state_manager import (
    init_session_state, add_case, get_case, get_all_cases, clear_all_cases,
    add_finding, update_finding, delete_finding,
    mark_reviewed, mark_pending, update_clinician_notes,
    get_cases_with_category, get_no_findings_cases, get_batch_stats,
    check_duplicate_filenames,
)
from src.visualization import draw_findings_on_image
from src.excel_exporter import generate_excel_report


# =========================================================================
# PAGE CONFIG
# =========================================================================

st.set_page_config(
    page_title="Meditron — Dental OPG Evaluation",
    page_icon="⚕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# INIT SESSION STATE & THEME
# =========================================================================

init_session_state()

if "active_view" not in st.session_state:
    st.session_state.active_view = "RCT"

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

if "startup_shown" not in st.session_state:
    st.session_state.startup_shown = False

inject_styles(dark_mode=st.session_state.dark_mode)


# =========================================================================
# HELPER: Load SVG as Inline HTML
# =========================================================================

def _svg_html(svg_name: str, width: int = 64, css_class: str = "") -> str:
    svg_path = os.path.join(os.path.dirname(__file__), "assets", "images", svg_name)
    try:
        with open(svg_path, "r", encoding="utf-8") as f:
            svg_content = f.read()
        b64 = base64.b64encode(svg_content.encode("utf-8")).decode("utf-8")
        style_attr = f'style="width:{width}px;height:auto;"' if width else ""
        return f'<img src="data:image/svg+xml;base64,{b64}" {style_attr} class="{css_class}" />'
    except FileNotFoundError:
        return ""


# =========================================================================
# STARTUP LOADING PAGE (SHOWS ONCE ON INITIAL APP OPEN)
# =========================================================================

if not st.session_state.startup_shown:
    st.session_state.startup_shown = True
    splash_logo = _svg_html("logo.svg", width=78, css_class="mc-startup-logo")
    st.markdown(
        f"""<div class="mc-startup-overlay">
          {splash_logo}
          <div class="mc-startup-title">Meditron</div>
          <div class="mc-startup-sub">Initializing Dental OPG Clinical Workstation...</div>
          <div class="mc-startup-track"><div class="mc-startup-fill"></div></div>
        </div>""",
        unsafe_allow_html=True,
    )


CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")
if "config" not in st.session_state:
    try:
        with open(CONFIG_PATH, "r") as f:
            st.session_state.config = yaml.safe_load(f) or {}
    except FileNotFoundError:
        st.session_state.config = {}


# =========================================================================
# SIDEBAR
# =========================================================================

with st.sidebar:
    logo_html = _svg_html("logo.svg", width=44, css_class="mc-logo-icon")
    st.markdown(
        f"""<div class="mc-logo">
          {logo_html}
          <div>
            <div class="mc-logo-text">Meditron</div>
            <div class="mc-logo-sub">Dental OPG AI Evaluation</div>
            <span class="mc-inst-pill">Clinical Decision Support</span>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    mode_label = "Dark Mode" if st.session_state.dark_mode else "Light Mode"
    mode_icon = ":material/dark_mode:" if st.session_state.dark_mode else ":material/light_mode:"
    if st.button(
        f"Theme: {mode_label} (Switch)",
        icon=mode_icon,
        key="theme_toggle_btn",
        type="secondary",
        use_container_width=True,
    ):
        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()

    st.markdown("")
    st.markdown("**Upload OPG Radiographs**")
    uploaded_files = st.file_uploader(
        "Drop OPG images here or click to browse",
        type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        analyze_btn = st.button(
            "Analyze",
            icon=":material/biotech:",
            type="primary",
            use_container_width=True,
        )
    with col_b:
        reset_btn = st.button(
            "Reset",
            icon=":material/restart_alt:",
            type="secondary",
            use_container_width=True,
        )

    if reset_btn:
        clear_all_cases()
        st.session_state.active_view = "RCT"
        for k in list(st.session_state.keys()):
            if k.startswith("page_"):
                del st.session_state[k]
        st.rerun()

    if analyze_btn:
        if not uploaded_files:
            st.warning("Please select at least one OPG image above first.")
        else:
            clear_all_cases()
            for k in list(st.session_state.keys()):
                if k.startswith("page_"):
                    del st.session_state[k]

            run_config = copy.deepcopy(st.session_state.config)
            models_cfg = run_config.setdefault("models", {})
            slider_map = {
                "teeth_detector": "conf_teeth",
                "rct_detector": "conf_rct",
                "coronal_restoration": "conf_cr",
                "lesion_detector": "conf_lesion",
                "rct_adequacy": "conf_rct_adeq",
                "restoration_adequacy": "conf_cr_adeq",
            }
            for model_key, slider_key in slider_map.items():
                if slider_key in st.session_state:
                    models_cfg.setdefault(model_key, {})["confidence"] = st.session_state[slider_key]

            low_memory = run_config.get("deployment", {}).get("low_memory_mode", False)
            # Local installs can override config.yaml, e.g. to keep models loaded.
            if os.getenv("MEDITRON_LOW_MEMORY") is not None:
                low_memory = os.environ["MEDITRON_LOW_MEMORY"] == "1"
            display_names = check_duplicate_filenames([uf.name for uf in uploaded_files])
            images_data = [uf.getvalue() for uf in uploaded_files]
            case_ids = [add_case(name, data) for name, data in zip(display_names, images_data)]

            if low_memory:
                progress_bar = st.progress(0, text="Starting sequential analysis...")
                from src.inference import run_batch_sequential

                def _on_progress(frac: float, msg: str):
                    progress_bar.progress(min(max(frac, 0.0), 1.0), text=msg)

                results = run_batch_sequential(images_data, run_config, progress_callback=_on_progress)
                for cid, (findings, teeth) in zip(case_ids, results):
                    case = get_case(cid)
                    if case:
                        case.findings = findings
                        case.detected_teeth = teeth
            else:
                progress_bar = st.progress(0, text="Loading AI models...")
                from src.inference import run_inference_pipeline
                from src.model_loader import load_all_models

                models = load_all_models(run_config)
                total = len(uploaded_files)

                for i, (cid, display_name, image_bytes) in enumerate(zip(case_ids, display_names, images_data)):
                    progress_bar.progress(
                        (i + 1) / total,
                        text=f"Analyzing {i+1}/{total} — {display_name}",
                    )
                    try:
                        findings, teeth = run_inference_pipeline(
                            image_bytes, models, run_config
                        )
                        case = get_case(cid)
                        if case:
                            case.findings = findings
                            case.detected_teeth = teeth
                    except Exception as e:
                        st.warning(f"Inference error on `{display_name}`: {e}")

            st.session_state.analysis_complete = True
            if get_cases_with_category("RCT"):
                st.session_state.active_view = "RCT"
            elif get_cases_with_category("Coronal Restoration"):
                st.session_state.active_view = "Restoration"
            elif get_cases_with_category("Lesion"):
                st.session_state.active_view = "Lesion"
            elif get_no_findings_cases():
                st.session_state.active_view = "No Findings"
            else:
                st.session_state.active_view = "All"
            st.rerun()

    # --- Batch Stats ---
    all_cases = get_all_cases()
    if all_cases:
        st.markdown("---")
        stats = get_batch_stats()
        st.markdown(
            stat_row_html(
                stat_card_html(stats["total_images"], "Images"),
                stat_card_html(stats["findings_detected"], "Findings"),
                stat_card_html(stats["no_findings"], "Clean"),
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            stat_row_html(
                stat_card_html(stats["rct_total"], "RCT"),
                stat_card_html(stats["cr_total"], "CR"),
                stat_card_html(stats["lesion_total"], "Lesion"),
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            stat_row_html(
                stat_card_html(stats["reviewed"], "Reviewed"),
                stat_card_html(stats["pending"], "Pending"),
            ),
            unsafe_allow_html=True,
        )

    # --- Detection Settings ---
    with st.expander("Detection Confidence Thresholds", icon=":material/tune:"):
        st.caption("Adjust sensitivity per model before clicking Analyze.")
        cfg_models = st.session_state.config.get("models", {})
        st.slider("Teeth Detector", 0.1, 0.9, float(cfg_models.get("teeth_detector", {}).get("confidence", 0.40)), 0.05, key="conf_teeth")
        st.slider("RCT Detector", 0.1, 0.9, float(cfg_models.get("rct_detector", {}).get("confidence", 0.35)), 0.05, key="conf_rct")
        st.slider("Coronal Restoration", 0.1, 0.9, float(cfg_models.get("coronal_restoration", {}).get("confidence", 0.35)), 0.05, key="conf_cr")
        st.slider("Lesion Detector", 0.1, 0.9, float(cfg_models.get("lesion_detector", {}).get("confidence", 0.30)), 0.05, key="conf_lesion")
        st.slider("RCT Adequacy", 0.1, 0.9, float(cfg_models.get("rct_adequacy", {}).get("confidence", 0.35)), 0.05, key="conf_rct_adeq")
        st.slider("Restoration Adequacy", 0.1, 0.9, float(cfg_models.get("restoration_adequacy", {}).get("confidence", 0.35)), 0.05, key="conf_cr_adeq")


# =========================================================================
# HELPER: Render an Image Card with Findings Editor
# =========================================================================

def render_image_card(case: ImageCase, focus_category: str = None, card_key: str = ""):
    unique_prefix = f"{case.case_id[:8]}_{card_key}"

    badges = []
    if case.has_rct:
        badges.append(category_badge("RCT"))
    if case.has_coronal_restoration:
        badges.append(category_badge("Coronal Restoration"))
    if case.has_lesion:
        badges.append(category_badge("Lesion"))
    if not case.has_findings:
        badges.append(no_findings_badge())
    badges.append(review_badge(case.review_status))

    badges_html = " ".join(badges)

    st.markdown(
        f"""<div class="mc-card">
          <div class="mc-card-header">
            <p class="mc-card-filename">▣ {case.file_name}</p>
            <div class="mc-flex-row mc-gap-sm">{badges_html}</div>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    col_img, col_edit = st.columns([3, 2])

    with col_img:
        ovl_col1, ovl_col2, ovl_col3 = st.columns(3)
        with ovl_col1:
            show_teeth = st.checkbox("FDI Teeth", value=False, key=f"teeth_{unique_prefix}")
        with ovl_col2:
            show_all_cats = st.checkbox(
                "All Categories",
                value=(focus_category is None),
                key=f"allcat_{unique_prefix}",
            )
        with ovl_col3:
            apply_clahe = st.checkbox("CLAHE Enhance", value=False, key=f"clahe_{unique_prefix}")

        if show_all_cats or focus_category is None:
            show_categories = set(CATEGORIES)
        else:
            show_categories = {focus_category}

        try:
            annotated_img = draw_findings_on_image(
                case.image_bytes,
                case.findings,
                detected_teeth=case.detected_teeth,
                show_categories=show_categories,
                show_teeth=show_teeth,
                apply_clahe=apply_clahe,
            )
            st.image(annotated_img, use_container_width=True, output_format="PNG")
        except Exception:
            st.image(case.image_bytes, use_container_width=True)

    with col_edit:
        display_findings = case.findings
        if focus_category:
            display_findings = case.findings_by_category(focus_category)

        if display_findings:
            st.markdown(
                f'<p class="mc-section-subheader">Clinical Findings ({len(display_findings)})</p>',
                unsafe_allow_html=True,
            )

            tooth_options = ["Unassigned"] + FDI_TEETH_STR
            for f in list(display_findings):
                fcol1, fcol2, fcol3, fcol4 = st.columns([3, 3, 2, 1])

                with fcol1:
                    new_tooth = st.selectbox(
                        "Tooth (FDI)",
                        tooth_options,
                        index=tooth_options.index(f.tooth_fdi) if f.tooth_fdi in tooth_options else 0,
                        key=f"t_{f.finding_id}_{unique_prefix}",
                        label_visibility="collapsed",
                    )

                with fcol2:
                    if f.category in ADEQUACY_CATEGORIES:
                        current_idx = (
                            ADEQUACY_OPTIONS.index(f.adequacy)
                            if f.adequacy in ADEQUACY_OPTIONS else 0
                        )
                        new_adequacy = st.selectbox(
                            "Adequacy",
                            ADEQUACY_OPTIONS,
                            index=current_idx,
                            key=f"a_{f.finding_id}_{unique_prefix}",
                            label_visibility="collapsed",
                        )
                    else:
                        new_adequacy = "N/A"
                        st.markdown(
                            f'<div class="mc-flex-row mc-mt-sm">{category_badge(f.category)}</div>',
                            unsafe_allow_html=True,
                        )

                with fcol3:
                    conf_html = (
                        f'<span class="mc-finding-conf">{f.confidence:.0%}</span>'
                        if f.confidence is not None else ""
                    )
                    st.markdown(
                        f'<div class="mc-flex-row mc-mt-sm mc-gap-sm">{source_badge(f.source)}{conf_html}</div>',
                        unsafe_allow_html=True,
                    )

                with fcol4:
                    if st.button(
                        "✕",
                        key=f"del_{f.finding_id}_{unique_prefix}",
                        help="Delete finding",
                        type="secondary",
                        use_container_width=True,
                    ):
                        delete_finding(case.case_id, f.finding_id)
                        st.rerun()

                if new_tooth != f.tooth_fdi or new_adequacy != f.adequacy:
                    update_finding(
                        case.case_id,
                        f.finding_id,
                        tooth_fdi=new_tooth,
                        adequacy=new_adequacy,
                    )
                    st.rerun()
        else:
            if focus_category:
                st.info(f"No {focus_category} findings on this radiograph.")
            else:
                st.markdown(
                    f"""<div class="mc-empty-state">
                      {_svg_html("no_findings.svg", 48)}
                      <p>No AI findings detected.<br/>Review the OPG and add any missed findings below.</p>
                    </div>""",
                    unsafe_allow_html=True,
                )

        # --- Manual Add Finding ---
        with st.expander("Add Finding Manually", icon=":material/add_circle:"):
            add_cat = st.selectbox(
                "Category",
                CATEGORIES,
                index=CATEGORIES.index(focus_category) if focus_category in CATEGORIES else 0,
                key=f"addcat_{unique_prefix}",
            )
            add_tooth = st.selectbox(
                "Tooth (FDI)",
                FDI_TEETH_STR,
                key=f"addtooth_{unique_prefix}",
            )

            add_adequacy = "N/A"
            if add_cat in ADEQUACY_CATEGORIES:
                add_adequacy = st.selectbox(
                    "Adequacy",
                    ADEQUACY_OPTIONS,
                    key=f"addadeq_{unique_prefix}",
                )

            add_notes = st.text_input(
                "Notes (optional)",
                key=f"addnotes_{unique_prefix}",
            )

            if st.button(
                "Save Finding",
                icon=":material/check:",
                key=f"addbtn_{unique_prefix}",
                type="primary",
                use_container_width=True,
            ):
                add_finding(
                    case.case_id,
                    category=add_cat,
                    tooth_fdi=add_tooth,
                    adequacy=add_adequacy,
                    notes=add_notes,
                    source="Manual",
                )
                st.rerun()

        # --- Review Controls ---
        rv_col1, rv_col2 = st.columns([3, 2])
        with rv_col1:
            notes_val = st.text_input(
                "Clinical Note",
                value=case.clinician_notes,
                key=f"notes_{unique_prefix}",
                label_visibility="collapsed",
                placeholder="Clinician notes...",
            )
            if notes_val != case.clinician_notes:
                update_clinician_notes(case.case_id, notes_val)

        with rv_col2:
            if case.review_status != "Reviewed":
                if st.button(
                    "Mark Reviewed",
                    icon=":material/verified:",
                    key=f"rev_{unique_prefix}",
                    type="secondary",
                    use_container_width=True,
                ):
                    mark_reviewed(case.case_id)
                    st.rerun()
            else:
                if st.button(
                    "Reviewed",
                    icon=":material/check_circle:",
                    key=f"unrev_{unique_prefix}",
                    type="primary",
                    use_container_width=True,
                    help="Click to revert to Pending Review",
                ):
                    mark_pending(case.case_id)
                    st.rerun()

    st.markdown("---")


# =========================================================================
# HELPER: Render Category Gallery
# =========================================================================

def render_category_gallery(cases: list, category: str, tab_key: str):
    if not cases:
        label = category if category else "uploaded"
        st.markdown(
            f"""<div class="mc-empty-state">
              {_svg_html("no_findings.svg", 52)}
              <p>No <strong>{label}</strong> findings detected in the current batch.<br/>
              Select <strong>No Findings</strong> above to manually annotate missed pathologies.</p>
            </div>""",
            unsafe_allow_html=True,
        )
        return

    page_size = 5
    total_pages = max(1, (len(cases) + page_size - 1) // page_size)
    page_key = f"page_{tab_key}"
    if page_key not in st.session_state:
        st.session_state[page_key] = 0
    current_page = min(st.session_state[page_key], total_pages - 1)

    start = current_page * page_size
    end = min(start + page_size, len(cases))
    page_cases = cases[start:end]

    st.markdown(
        f'<p class="mc-text-secondary">Showing {start+1}–{end} of {len(cases)} radiographs</p>',
        unsafe_allow_html=True,
    )

    for i, case in enumerate(page_cases):
        render_image_card(case, focus_category=category, card_key=f"{tab_key}_{start+i}")

    if total_pages > 1:
        pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
        with pcol1:
            if st.button(
                "Previous",
                icon=":material/arrow_back:",
                key=f"prev_{tab_key}",
                disabled=(current_page == 0),
                type="secondary",
                use_container_width=True,
            ):
                st.session_state[page_key] = current_page - 1
                st.rerun()
        with pcol2:
            st.markdown(
                f'<p style="text-align:center;margin-top:8px;" class="mc-text-secondary">Page {current_page+1} of {total_pages}</p>',
                unsafe_allow_html=True,
            )
        with pcol3:
            if st.button(
                "Next",
                icon=":material/arrow_forward:",
                key=f"next_{tab_key}",
                disabled=(current_page >= total_pages - 1),
                type="secondary",
                use_container_width=True,
            ):
                st.session_state[page_key] = current_page + 1
                st.rerun()


# =========================================================================
# HELPER: Render Export Panel
# =========================================================================

def render_export_panel(cases: list):
    if not cases:
        st.info("Upload and analyze OPG radiographs to generate a clinical report.")
        return

    st.markdown('<p class="mc-section-header">Batch Evaluation Summary</p>', unsafe_allow_html=True)

    import pandas as pd
    rows = []
    for c in cases:
        rows.append({
            "File Name": c.file_name,
            "Status": c.bucket_category,
            "RCT": c.rct_count,
            "Restoration": c.cr_count,
            "Lesion": c.lesion_count,
            "Total": c.total_findings,
            "Review": c.review_status,
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    stats = get_batch_stats()
    st.markdown("---")
    met_cols = st.columns(5)
    met_cols[0].metric("Total OPGs", stats["total_images"])
    met_cols[1].metric("RCT (Adeq / Inadeq)", f'{stats["rct_adequate"]} / {stats["rct_inadequate"]}')
    met_cols[2].metric("CR (Adeq / Inadeq)", f'{stats["cr_adequate"]} / {stats["cr_inadequate"]}')
    met_cols[3].metric("Periapical Lesions", stats["lesion_total"])
    met_cols[4].metric("Reviewed", f'{stats["reviewed"]} / {stats["total_images"]}')

    st.markdown("---")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    excel_buffer = generate_excel_report(cases)
    st.download_button(
        label="Download Excel Report (.xlsx)",
        icon=":material/download:",
        data=excel_buffer,
        file_name=f"Meditron_OPG_Report_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True,
    )


# =========================================================================
# MAIN CONTENT AREA
# =========================================================================

all_cases = get_all_cases()

if not all_cases:
    st.markdown(
        f"""<div class="mc-welcome">
          {_svg_html("welcome_hero.svg", 620, "mc-welcome-banner")}
          <div class="mc-welcome-brand">
            {_svg_html("logo.svg", 44, "mc-logo-icon")}
            <h1>Meditron</h1>
          </div>
          <p>
            Clinical AI decision-support workstation for Orthopantomogram (OPG) evaluation.
            Upload panoramic radiographs in the sidebar to begin automated FDI mapping and pathology review.
          </p>
        </div>""",
        unsafe_allow_html=True,
    )
else:
    rct_cases = get_cases_with_category("RCT")
    cr_cases = get_cases_with_category("Coronal Restoration")
    lesion_cases = get_cases_with_category("Lesion")
    no_find_cases = get_no_findings_cases()

    nav_items = [
        ("RCT", f"RCT ({len(rct_cases)})", ":material/dentistry:"),
        ("Restoration", f"Restoration ({len(cr_cases)})", ":material/health_and_safety:"),
        ("Lesion", f"Lesion ({len(lesion_cases)})", ":material/warning:"),
        ("No Findings", f"No Findings ({len(no_find_cases)})", ":material/check_circle:"),
        ("All", f"All OPGs ({len(all_cases)})", ":material/grid_view:"),
        ("Export", "Export Report", ":material/table_view:"),
    ]

    nav_cols = st.columns(len(nav_items))
    for col, (view_id, label, icon_name) in zip(nav_cols, nav_items):
        with col:
            is_active = (st.session_state.active_view == view_id)
            if st.button(
                label,
                icon=icon_name,
                key=f"nav_{view_id}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_view = view_id
                st.rerun()

    st.markdown("---")

    current_view = st.session_state.active_view
    if current_view == "RCT":
        render_category_gallery(rct_cases, "RCT", "view_rct")
    elif current_view == "Restoration":
        render_category_gallery(cr_cases, "Coronal Restoration", "view_cr")
    elif current_view == "Lesion":
        render_category_gallery(lesion_cases, "Lesion", "view_lesion")
    elif current_view == "No Findings":
        if no_find_cases:
            st.markdown(
                f'<p class="mc-text-secondary">These {len(no_find_cases)} radiographs had zero AI detections. '
                f'Review each OPG and manually add any missed findings below.</p>',
                unsafe_allow_html=True,
            )
        render_category_gallery(no_find_cases, None, "view_nf")
    elif current_view == "All":
        render_category_gallery(all_cases, None, "view_all")
    elif current_view == "Export":
        render_export_panel(all_cases)
