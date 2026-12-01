"""
Meditron — Dental OPG AI Evaluation & Reporting Web Application.
Main Streamlit entry point.
"""

import streamlit as st
import yaml
import copy
import os
import io
from datetime import datetime
from PIL import Image

from src.styles import (
    inject_styles, source_badge, adequacy_badge, category_badge,
    review_badge, no_findings_badge, stat_card_html, stat_row_html,
)
from src.schemas import (
    CATEGORIES, ADEQUACY_OPTIONS, ADEQUACY_CATEGORIES,
    FDI_TEETH_STR, FDI_BY_QUADRANT, ImageCase,
)
from src.state_manager import (
    init_session_state, add_case, get_case, get_all_cases, clear_all_cases,
    add_finding, update_finding, delete_finding,
    mark_reviewed, update_clinician_notes,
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
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# INJECT CSS & INIT STATE
# =========================================================================

inject_styles()
init_session_state()

# Load config
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")
if "config" not in st.session_state:
    try:
        with open(CONFIG_PATH, "r") as f:
            st.session_state.config = yaml.safe_load(f) or {}
    except FileNotFoundError:
        st.session_state.config = {}


# =========================================================================
# HELPER: Load SVG as HTML
# =========================================================================

def _svg_html(svg_name: str, width: int = 64, css_class: str = "") -> str:
    """Load an SVG from assets/images/ and return as inline HTML img tag."""
    svg_path = os.path.join(os.path.dirname(__file__), "assets", "images", svg_name)
    try:
        with open(svg_path, "r") as f:
            svg_content = f.read()
        import base64
        b64 = base64.b64encode(svg_content.encode()).decode()
        return (
            f'<img src="data:image/svg+xml;base64,{b64}" '
            f'width="{width}" class="{css_class}" />'
        )
    except FileNotFoundError:
        return ""


# =========================================================================
# SIDEBAR
# =========================================================================

with st.sidebar:
    # --- Logo ---
    logo_html = _svg_html("logo.svg", width=34, css_class="mc-logo-icon")
    st.markdown(
        f'''<div class="mc-logo">
            {logo_html}
            <div>
                <div class="mc-logo-text">Meditron</div>
                <div class="mc-logo-sub">Dental OPG AI Evaluation</div>
            </div>
        </div>''',
        unsafe_allow_html=True,
    )

    # --- File Uploader ---
    st.markdown("**Upload OPG Images**")
    uploaded_files = st.file_uploader(
        "Drop OPG images here or click to browse",
        type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    # --- Analyze Button ---
    col_a, col_b = st.columns(2)
    with col_a:
        analyze_btn = st.button("🔬 Analyze", type="primary", use_container_width=True)
    with col_b:
        reset_btn = st.button("🗑️ Reset", use_container_width=True)

    if reset_btn:
        clear_all_cases()
        st.rerun()

    # --- Process uploaded files ---
    if analyze_btn and uploaded_files:
        # Clear previous batch
        clear_all_cases()

        # Build runtime config with slider overrides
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
        display_names = check_duplicate_filenames([uf.name for uf in uploaded_files])
        images_data = [uf.read() for uf in uploaded_files]
        case_ids = [add_case(name, data) for name, data in zip(display_names, images_data)]

        if low_memory:
            progress_bar = st.progress(0, text="Starting low-memory sequential analysis...")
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

            progress_bar.progress(1.0, text="✅ Analysis complete!")
        st.session_state.analysis_complete = True

    # --- Batch Stats ---
    all_cases = get_all_cases()
    if all_cases:
        st.markdown("---")
        stats = get_batch_stats()
        st.markdown(
            stat_row_html(
                stat_card_html(stats["total_images"], "Images"),
                stat_card_html(stats["findings_detected"], "Findings"),
                stat_card_html(stats["no_findings"], "No Finds"),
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
    with st.expander("⚙️ Detection Settings"):
        st.caption("Adjust confidence thresholds per model. Changes apply to the next analysis run.")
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
    """Render a single OPG image card with findings editor."""

    # --- Card Header ---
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
        f'''<div class="mc-card">
            <div class="mc-card-header">
                <p class="mc-card-filename">📄 {case.file_name}</p>
                <div class="mc-flex-row mc-gap-sm">{badges_html}</div>
            </div>
        </div>''',
        unsafe_allow_html=True,
    )

    # --- Two-column layout: Image | Editor ---
    col_img, col_edit = st.columns([3, 2])

    with col_img:
        # Overlay controls
        ovl_col1, ovl_col2, ovl_col3 = st.columns(3)
        with ovl_col1:
            show_teeth = st.checkbox("FDI Teeth", value=False, key=f"teeth_{card_key}")
        with ovl_col2:
            show_all_cats = st.checkbox("All Categories", value=(focus_category is None), key=f"allcat_{card_key}")
        with ovl_col3:
            apply_clahe = st.checkbox("CLAHE Enhance", value=False, key=f"clahe_{card_key}")

        # Determine which categories to show
        if show_all_cats or focus_category is None:
            show_categories = set(CATEGORIES)
        else:
            show_categories = {focus_category}

        # Draw annotated image
        try:
            annotated_img = draw_findings_on_image(
                case.image_bytes,
                case.findings,
                detected_teeth=case.detected_teeth,
                show_categories=show_categories,
                show_teeth=show_teeth,
                apply_clahe=apply_clahe,
            )
            st.image(annotated_img, use_container_width=True)
        except Exception:
            # Fallback: show raw image
            st.image(case.image_bytes, use_container_width=True)

    with col_edit:
        # --- Findings List ---
        display_findings = case.findings
        if focus_category:
            display_findings = case.findings_by_category(focus_category)

        if display_findings:
            st.markdown(f'<p class="mc-section-subheader">Findings ({len(display_findings)})</p>', unsafe_allow_html=True)

            for f in display_findings:
                fcol1, fcol2, fcol3, fcol4 = st.columns([3, 3, 2, 1])

                with fcol1:
                    new_tooth = st.selectbox(
                        "Tooth (FDI)",
                        ["Unassigned"] + FDI_TEETH_STR,
                        index=(["Unassigned"] + FDI_TEETH_STR).index(f.tooth_fdi)
                              if f.tooth_fdi in (["Unassigned"] + FDI_TEETH_STR) else 0,
                        key=f"t_{f.finding_id}_{card_key}",
                        label_visibility="collapsed",
                    )

                with fcol2:
                    if f.category in ADEQUACY_CATEGORIES:
                        adequacy_opts = ADEQUACY_OPTIONS
                        current_idx = (
                            adequacy_opts.index(f.adequacy)
                            if f.adequacy in adequacy_opts else 0
                        )
                        new_adequacy = st.selectbox(
                            "Adequacy",
                            adequacy_opts,
                            index=current_idx,
                            key=f"a_{f.finding_id}_{card_key}",
                            label_visibility="collapsed",
                        )
                    else:
                        new_adequacy = "N/A"
                        st.markdown(
                            f'<div class="mc-flex-row mc-mt-sm">{category_badge(f.category)}</div>',
                            unsafe_allow_html=True,
                        )

                with fcol3:
                    st.markdown(
                        f'<div class="mc-flex-row mc-mt-sm mc-gap-sm">'
                        f'{source_badge(f.source)}'
                        f'{"<span class=\"mc-finding-conf\">" + f"{f.confidence:.0%}" + "</span>" if f.confidence else ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                with fcol4:
                    if st.button("🗑️", key=f"del_{f.finding_id}_{card_key}"):
                        delete_finding(case.case_id, f.finding_id)
                        st.rerun()

                # Detect changes and update
                if new_tooth != f.tooth_fdi or new_adequacy != f.adequacy:
                    update_finding(
                        case.case_id, f.finding_id,
                        tooth_fdi=new_tooth, adequacy=new_adequacy,
                    )
        else:
            if focus_category:
                st.info(f"No {focus_category} findings on this image.")
            else:
                st.markdown(
                    f'''<div class="mc-empty-state">
                        {_svg_html("no_findings.svg", 48, "mc-empty-state-icon")}
                        <p>No AI findings detected.<br/>Review the OPG and add any missed findings below.</p>
                    </div>''',
                    unsafe_allow_html=True,
                )

        # --- Manual Add Form ---
        with st.expander("➕ Add Finding Manually"):
            with st.form(key=f"add_{case.case_id}_{card_key}"):
                add_cat = st.selectbox("Category", CATEGORIES, key=f"addcat_{card_key}")
                add_tooth = st.selectbox("Tooth (FDI)", FDI_TEETH_STR, key=f"addtooth_{card_key}")

                add_adequacy = "N/A"
                if add_cat in ADEQUACY_CATEGORIES:
                    add_adequacy = st.selectbox("Adequacy", ADEQUACY_OPTIONS, key=f"addadeq_{card_key}")

                add_notes = st.text_input("Notes (optional)", key=f"addnotes_{card_key}")

                if st.form_submit_button("Add Finding", type="primary"):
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
        rv_col1, rv_col2 = st.columns(2)
        with rv_col1:
            notes_val = st.text_input(
                "Clinical Note",
                value=case.clinician_notes,
                key=f"notes_{case.case_id}_{card_key}",
                label_visibility="collapsed",
                placeholder="Clinical notes...",
            )
            if notes_val != case.clinician_notes:
                update_clinician_notes(case.case_id, notes_val)

        with rv_col2:
            if case.review_status != "Reviewed":
                if st.button("✅ Mark Reviewed", key=f"rev_{case.case_id}_{card_key}",
                             use_container_width=True):
                    mark_reviewed(case.case_id)
                    st.rerun()
            else:
                st.markdown(
                    f'<div class="mc-mt-sm">{review_badge("Reviewed")}</div>',
                    unsafe_allow_html=True,
                )

    st.markdown("---")


# =========================================================================
# HELPER: Render Category Gallery
# =========================================================================

def render_category_gallery(cases: list, category: str, tab_key: str):
    """Render a paginated gallery of images for a specific category."""
    if not cases:
        st.markdown(
            f'''<div class="mc-empty-state">
                {_svg_html("no_findings.svg", 56, "mc-empty-state-icon")}
                <p>No <strong>{category}</strong> findings detected in the uploaded images.<br/>
                Check the "No Findings" tab to manually add missed findings.</p>
            </div>''',
            unsafe_allow_html=True,
        )
        return

    # Pagination
    page_size = 5
    total_pages = max(1, (len(cases) + page_size - 1) // page_size)
    page_key = f"page_{tab_key}"
    if page_key not in st.session_state:
        st.session_state[page_key] = 0
    current_page = st.session_state[page_key]
    current_page = min(current_page, total_pages - 1)

    start = current_page * page_size
    end = min(start + page_size, len(cases))
    page_cases = cases[start:end]

    # Page header
    st.markdown(
        f'<p class="mc-text-secondary">Showing {start+1}–{end} of {len(cases)} images with {category}</p>',
        unsafe_allow_html=True,
    )

    # Render cards
    for i, case in enumerate(page_cases):
        render_image_card(case, focus_category=category, card_key=f"{tab_key}_{start+i}")

    # Pagination controls
    if total_pages > 1:
        pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
        with pcol1:
            if st.button("← Previous", key=f"prev_{tab_key}", disabled=(current_page == 0)):
                st.session_state[page_key] = current_page - 1
                st.rerun()
        with pcol2:
            st.markdown(
                f'<p style="text-align:center" class="mc-text-secondary">Page {current_page+1} of {total_pages}</p>',
                unsafe_allow_html=True,
            )
        with pcol3:
            if st.button("Next →", key=f"next_{tab_key}", disabled=(current_page >= total_pages - 1)):
                st.session_state[page_key] = current_page + 1
                st.rerun()


# =========================================================================
# HELPER: Render Export Panel
# =========================================================================

def render_export_panel(cases: list):
    """Render the batch summary table and Excel download."""
    if not cases:
        st.info("Upload and analyze OPG images to generate a report.")
        return

    st.markdown('<p class="mc-section-header">📊 Batch Summary</p>', unsafe_allow_html=True)

    # Summary table
    import pandas as pd
    rows = []
    for c in cases:
        rows.append({
            "File Name": c.file_name,
            "Status": c.bucket_category,
            "RCT": c.rct_count,
            "CR": c.cr_count,
            "Lesion": c.lesion_count,
            "Total": c.total_findings,
            "Review": c.review_status,
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Stats
    stats = get_batch_stats()
    st.markdown("---")
    met_cols = st.columns(5)
    met_cols[0].metric("Total Images", stats["total_images"])
    met_cols[1].metric("RCT (Adeq/Inadeq)", f'{stats["rct_adequate"]}/{stats["rct_inadequate"]}')
    met_cols[2].metric("CR (Adeq/Inadeq)", f'{stats["cr_adequate"]}/{stats["cr_inadequate"]}')
    met_cols[3].metric("Lesions", stats["lesion_total"])
    met_cols[4].metric("Reviewed", f'{stats["reviewed"]}/{stats["total_images"]}')

    # Download button
    st.markdown("---")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    excel_buffer = generate_excel_report(cases)
    st.download_button(
        label="📥 Download Excel Report",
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
    # --- Welcome / Landing Page ---
    st.markdown(
        f'''<div class="mc-welcome">
            {_svg_html("welcome_hero.svg", 240, "mc-welcome-icon")}
            <h1>🦷 Meditron</h1>
            <p>AI-powered dental OPG evaluation tool for dentists.<br/>
            Upload panoramic radiographs to automatically detect <strong>RCT</strong>,
            <strong>Coronal Restorations</strong>, and <strong>Lesions</strong> with
            FDI tooth numbering and adequacy assessment.</p>
            <p class="mc-text-secondary">Upload OPG images in the sidebar to get started →</p>
        </div>''',
        unsafe_allow_html=True,
    )

else:
    # --- Category Tabs ---
    rct_cases = get_cases_with_category("RCT")
    cr_cases = get_cases_with_category("Coronal Restoration")
    lesion_cases = get_cases_with_category("Lesion")
    no_find_cases = get_no_findings_cases()

    tabs = st.tabs([
        f"🔬 RCT ({len(rct_cases)})",
        f"👑 Restoration ({len(cr_cases)})",
        f"⚠️ Lesion ({len(lesion_cases)})",
        f"📋 No Findings ({len(no_find_cases)})",
        f"📁 All Images ({len(all_cases)})",
        "📊 Export Report",
    ])

    with tabs[0]:
        render_category_gallery(rct_cases, "RCT", "tab_rct")

    with tabs[1]:
        render_category_gallery(cr_cases, "Coronal Restoration", "tab_cr")

    with tabs[2]:
        render_category_gallery(lesion_cases, "Lesion", "tab_lesion")

    with tabs[3]:
        # No Findings tab — show all images with zero findings + manual add
        if no_find_cases:
            st.markdown(
                f'<p class="mc-text-secondary">These {len(no_find_cases)} images had no AI-detected findings. '
                f'Review each OPG and manually add any missed RCT, Coronal Restoration, or Lesion below.</p>',
                unsafe_allow_html=True,
            )
            page_size = 5
            total_pages = max(1, (len(no_find_cases) + page_size - 1) // page_size)
            if "page_tab_nf" not in st.session_state:
                st.session_state["page_tab_nf"] = 0
            cur_page = min(st.session_state["page_tab_nf"], total_pages - 1)
            s = cur_page * page_size
            e = min(s + page_size, len(no_find_cases))

            for idx, case in enumerate(no_find_cases[s:e]):
                render_image_card(case, focus_category=None, card_key=f"nf_{s+idx}")

            if total_pages > 1:
                pc1, pc2, pc3 = st.columns([1, 2, 1])
                with pc1:
                    if st.button("← Previous", key="prev_nf", disabled=(cur_page == 0)):
                        st.session_state["page_tab_nf"] = cur_page - 1
                        st.rerun()
                with pc2:
                    st.markdown(
                        f'<p style="text-align:center" class="mc-text-secondary">Page {cur_page+1} of {total_pages}</p>',
                        unsafe_allow_html=True,
                    )
                with pc3:
                    if st.button("Next →", key="next_nf", disabled=(cur_page >= total_pages - 1)):
                        st.session_state["page_tab_nf"] = cur_page + 1
                        st.rerun()
        else:
            st.markdown(
                '<div class="mc-empty-state">'
                '<p>All uploaded images have at least one detected or manually added finding. ✅</p>'
                '</div>',
                unsafe_allow_html=True,
            )

    with tabs[4]:
        # All Images tab
        render_category_gallery(all_cases, None, "tab_all")

    with tabs[5]:
        render_export_panel(all_cases)
