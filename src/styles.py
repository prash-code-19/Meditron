"""
Meditron — CSS Design System.
Deep teal + navy identity, soft mint accents, clinical styling.
Injected via st.markdown(unsafe_allow_html=True).
"""

import streamlit as st


def inject_styles():
    """Inject the full Meditron CSS design system into the Streamlit page."""
    st.markdown(f"<style>{get_css()}</style>", unsafe_allow_html=True)


def get_css() -> str:
    """Return the complete CSS string with light and dark theme support."""
    return """
/* =====================================================================
   MEDITRON DESIGN SYSTEM — CSS Custom Properties + Component Styles
   ===================================================================== */

/* --- Light Theme (default) --- */
:root {
    --mc-primary: #0D7377;
    --mc-primary-hover: #0A5C5F;
    --mc-primary-light: #E0F2F1;
    --mc-secondary: #1B2A4A;
    --mc-accent-mint: #B2DFDB;
    --mc-accent-mint-soft: #E0F7FA;

    --mc-bg-page: #F5F7FA;
    --mc-bg-card: #FFFFFF;
    --mc-bg-card-hover: #F0F4F8;
    --mc-bg-sidebar: #FFFFFF;

    --mc-border: #D5DDE5;
    --mc-border-active: #0D7377;

    --mc-text-primary: #1B2A4A;
    --mc-text-secondary: #5A6B7D;
    --mc-text-on-primary: #FFFFFF;

    --mc-adequate: #2E7D32;
    --mc-adequate-bg: #E8F5E9;
    --mc-inadequate: #C62828;
    --mc-inadequate-bg: #FFEBEE;
    --mc-lesion: #E65100;
    --mc-lesion-bg: #FFF3E0;

    --mc-ai-badge: #1565C0;
    --mc-manual-badge: #6A1B9A;
    --mc-modified-badge: #00838F;
    --mc-no-findings: #78909C;

    --mc-radius: 8px;
    --mc-radius-sm: 6px;
    --mc-radius-badge: 12px;
    --mc-shadow: 0 1px 3px rgba(0,0,0,0.06);
    --mc-shadow-hover: 0 2px 8px rgba(0,0,0,0.10);
    --mc-transition: all 0.15s ease;
}

/* --- Dark Theme Override --- */
@media (prefers-color-scheme: dark) {
    :root {
        --mc-primary: #14919B;
        --mc-primary-hover: #17A5B0;
        --mc-primary-light: #1A3C3A;
        --mc-secondary: #C8D6E5;
        --mc-accent-mint: #1A3C3A;
        --mc-accent-mint-soft: #0F2928;

        --mc-bg-page: #0F1923;
        --mc-bg-card: #182635;
        --mc-bg-card-hover: #1E3045;
        --mc-bg-sidebar: #14202E;

        --mc-border: #2A3A4E;
        --mc-border-active: #14919B;

        --mc-text-primary: #E8EDF2;
        --mc-text-secondary: #8899AA;
        --mc-text-on-primary: #FFFFFF;

        --mc-adequate: #43A047;
        --mc-adequate-bg: #1B3A1B;
        --mc-inadequate: #EF5350;
        --mc-inadequate-bg: #3A1B1B;
        --mc-lesion: #FF8A50;
        --mc-lesion-bg: #3A2A1B;

        --mc-ai-badge: #42A5F5;
        --mc-manual-badge: #AB47BC;
        --mc-modified-badge: #26C6DA;
        --mc-no-findings: #546E7A;

        --mc-shadow: 0 1px 3px rgba(0,0,0,0.20);
        --mc-shadow-hover: 0 2px 8px rgba(0,0,0,0.30);
    }
}


/* =====================================================================
   GLOBAL LAYOUT
   ===================================================================== */

.block-container {
    max-width: 1280px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
}

[data-testid="stHeader"] {
    background: transparent !important;
}

/* Hide Streamlit default hamburger menu & footer for clean clinical look */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

[data-testid="stSidebar"] {
    background-color: var(--mc-bg-sidebar) !important;
    border-right: 1px solid var(--mc-border) !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: var(--mc-text-primary);
}


/* =====================================================================
   HEADER / BRANDING
   ===================================================================== */

.mc-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 0 16px 0;
    border-bottom: 2px solid var(--mc-primary);
    margin-bottom: 16px;
}

.mc-logo-icon {
    width: 36px;
    height: 36px;
    flex-shrink: 0;
}

.mc-logo-text {
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--mc-primary);
    letter-spacing: -0.02em;
    line-height: 1.2;
}

.mc-logo-sub {
    font-size: 0.72rem;
    font-weight: 400;
    color: var(--mc-text-secondary);
    letter-spacing: 0.02em;
}


/* =====================================================================
   CARDS
   ===================================================================== */

.mc-card {
    background: var(--mc-bg-card);
    border: 1px solid var(--mc-border);
    border-radius: var(--mc-radius);
    padding: 14px 16px;
    margin-bottom: 12px;
    box-shadow: var(--mc-shadow);
    transition: var(--mc-transition);
}

.mc-card:hover {
    border-color: var(--mc-border-active);
    background: var(--mc-bg-card-hover);
    box-shadow: var(--mc-shadow-hover);
}

.mc-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    gap: 8px;
}

.mc-card-filename {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--mc-text-primary);
    margin: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.mc-card-active {
    border-left: 3px solid var(--mc-primary);
    background: var(--mc-accent-mint-soft);
}

.mc-image-frame {
    border: 1px solid var(--mc-border);
    border-radius: 4px;
    overflow: hidden;
    line-height: 0;
}

.mc-image-frame img {
    width: 100%;
    height: auto;
}


/* =====================================================================
   BADGES / PILLS
   ===================================================================== */

.mc-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: var(--mc-radius-badge);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.01em;
    line-height: 1.6;
    white-space: nowrap;
    vertical-align: middle;
}

.mc-badge-adequate {
    background: var(--mc-adequate);
    color: var(--mc-text-on-primary);
}

.mc-badge-inadequate {
    background: var(--mc-inadequate);
    color: var(--mc-text-on-primary);
}

.mc-badge-lesion {
    background: var(--mc-lesion);
    color: var(--mc-text-on-primary);
}

.mc-badge-rct {
    background: var(--mc-primary);
    color: var(--mc-text-on-primary);
}

.mc-badge-cr {
    background: #1565C0;
    color: var(--mc-text-on-primary);
}

.mc-badge-ai {
    background: var(--mc-ai-badge);
    color: var(--mc-text-on-primary);
}

.mc-badge-manual {
    background: var(--mc-manual-badge);
    color: var(--mc-text-on-primary);
}

.mc-badge-modified {
    background: var(--mc-modified-badge);
    color: var(--mc-text-on-primary);
}

.mc-badge-no-findings {
    background: var(--mc-no-findings);
    color: var(--mc-text-on-primary);
}

.mc-badge-reviewed {
    background: var(--mc-adequate);
    color: var(--mc-text-on-primary);
}

.mc-badge-pending {
    background: var(--mc-no-findings);
    color: var(--mc-text-on-primary);
}


/* =====================================================================
   FINDING ROW
   ===================================================================== */

.mc-finding-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 10px;
    background: var(--mc-bg-card);
    border: 1px solid var(--mc-border);
    border-radius: var(--mc-radius-sm);
    margin-bottom: 6px;
    font-size: 0.85rem;
    transition: var(--mc-transition);
}

.mc-finding-row:hover {
    background: var(--mc-bg-card-hover);
}

.mc-finding-tooth {
    font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace;
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--mc-primary);
    min-width: 28px;
}

.mc-finding-label {
    color: var(--mc-text-primary);
    font-weight: 500;
}

.mc-finding-conf {
    color: var(--mc-text-secondary);
    font-size: 0.78rem;
}


/* =====================================================================
   STAT CARDS (Sidebar / Summary)
   ===================================================================== */

.mc-stat-row {
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
}

.mc-stat-card {
    flex: 1;
    background: var(--mc-bg-card);
    border: 1px solid var(--mc-border);
    border-radius: var(--mc-radius-sm);
    padding: 8px 10px;
    text-align: center;
}

.mc-stat-value {
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--mc-primary);
    line-height: 1.2;
}

.mc-stat-label {
    font-size: 0.7rem;
    font-weight: 500;
    color: var(--mc-text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.03em;
}


/* =====================================================================
   WELCOME / EMPTY STATES
   ===================================================================== */

.mc-welcome {
    text-align: center;
    padding: 60px 20px;
    max-width: 600px;
    margin: 0 auto;
}

.mc-welcome h1 {
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--mc-primary);
    margin-bottom: 8px;
}

.mc-welcome p {
    font-size: 0.95rem;
    color: var(--mc-text-secondary);
    line-height: 1.6;
    margin-bottom: 24px;
}

.mc-welcome-icon {
    width: 100px;
    height: 100px;
    margin: 0 auto 20px auto;
    opacity: 0.6;
}

.mc-empty-state {
    text-align: center;
    padding: 40px 20px;
    color: var(--mc-text-secondary);
}

.mc-empty-state-icon {
    width: 56px;
    height: 56px;
    margin: 0 auto 12px auto;
    opacity: 0.5;
}

.mc-empty-state p {
    font-size: 0.9rem;
    max-width: 400px;
    margin: 0 auto;
    line-height: 1.5;
}


/* =====================================================================
   UPLOAD DROP ZONE
   ===================================================================== */

[data-testid="stFileUploader"] > div:first-child {
    border: 2px dashed var(--mc-border) !important;
    border-radius: var(--mc-radius) !important;
    background: var(--mc-bg-card) !important;
    transition: var(--mc-transition);
}

[data-testid="stFileUploader"] > div:first-child:hover {
    border-color: var(--mc-border-active) !important;
    background: var(--mc-accent-mint-soft) !important;
}


/* =====================================================================
   BUTTONS
   ===================================================================== */

/* Primary button (Analyze, Export, Add Finding) */
[data-testid="stButton"] > button[kind="primary"],
.mc-btn-primary {
    background-color: var(--mc-primary) !important;
    color: var(--mc-text-on-primary) !important;
    border: none !important;
    border-radius: var(--mc-radius-sm) !important;
    font-weight: 600 !important;
    padding: 8px 20px !important;
    transition: var(--mc-transition) !important;
}

[data-testid="stButton"] > button[kind="primary"]:hover {
    background-color: var(--mc-primary-hover) !important;
}

/* Destructive button (Delete) */
.mc-btn-delete {
    background: transparent !important;
    color: var(--mc-inadequate) !important;
    border: 1px solid var(--mc-inadequate) !important;
    border-radius: var(--mc-radius-sm) !important;
    font-size: 0.8rem !important;
    padding: 4px 8px !important;
    cursor: pointer;
    transition: var(--mc-transition) !important;
}

.mc-btn-delete:hover {
    background: var(--mc-inadequate-bg) !important;
}


/* =====================================================================
   TABS (Category Navigation)
   ===================================================================== */

[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 0px;
    border-bottom: 2px solid var(--mc-border);
}

[data-testid="stTabs"] [data-baseweb="tab"] {
    font-weight: 500;
    font-size: 0.88rem;
    padding: 8px 16px;
    color: var(--mc-text-secondary);
    border-bottom: 3px solid transparent;
    transition: var(--mc-transition);
}

[data-testid="stTabs"] [data-baseweb="tab"]:hover {
    color: var(--mc-primary);
}

[data-testid="stTabs"] [aria-selected="true"] {
    color: var(--mc-primary) !important;
    font-weight: 600;
    border-bottom: 3px solid var(--mc-primary) !important;
    background: var(--mc-accent-mint-soft);
}


/* =====================================================================
   FORM INPUTS
   ===================================================================== */

[data-testid="stSelectbox"] > div > div,
[data-testid="stTextInput"] > div > div > input,
[data-testid="stTextArea"] textarea {
    border-color: var(--mc-border) !important;
    border-radius: var(--mc-radius-sm) !important;
    transition: var(--mc-transition) !important;
}

[data-testid="stSelectbox"] > div > div:focus-within,
[data-testid="stTextInput"] > div > div:focus-within {
    border-color: var(--mc-border-active) !important;
    box-shadow: 0 0 0 2px rgba(13, 115, 119, 0.15) !important;
}

[data-testid="stFormSubmitButton"] > button {
    background-color: var(--mc-primary) !important;
    color: var(--mc-text-on-primary) !important;
    border: none !important;
    border-radius: var(--mc-radius-sm) !important;
    font-weight: 600 !important;
}

[data-testid="stFormSubmitButton"] > button:hover {
    background-color: var(--mc-primary-hover) !important;
}


/* =====================================================================
   PROGRESS BAR
   ===================================================================== */

[data-testid="stProgress"] > div > div > div {
    background: linear-gradient(90deg, var(--mc-primary), var(--mc-accent-mint)) !important;
}


/* =====================================================================
   EXPANDER
   ===================================================================== */

[data-testid="stExpander"] {
    border: 1px solid var(--mc-border) !important;
    border-radius: var(--mc-radius) !important;
    background: var(--mc-bg-card) !important;
}

[data-testid="stExpander"] summary {
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    color: var(--mc-text-primary) !important;
}


/* =====================================================================
   DIVIDERS
   ===================================================================== */

hr {
    border-color: var(--mc-border) !important;
    margin: 16px 0 !important;
}


/* =====================================================================
   SECTION HEADERS
   ===================================================================== */

.mc-section-header {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--mc-secondary);
    padding-bottom: 6px;
    border-bottom: 2px solid var(--mc-primary);
    margin-bottom: 12px;
}

.mc-section-subheader {
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--mc-text-primary);
    margin-bottom: 6px;
}


/* =====================================================================
   UTILITY
   ===================================================================== */

.mc-flex-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.mc-gap-sm { gap: 4px; }
.mc-gap-md { gap: 8px; }
.mc-gap-lg { gap: 16px; }

.mc-mt-sm { margin-top: 8px; }
.mc-mt-md { margin-top: 12px; }
.mc-mb-sm { margin-bottom: 8px; }
.mc-mb-md { margin-bottom: 12px; }

.mc-text-secondary {
    color: var(--mc-text-secondary);
    font-size: 0.82rem;
}

.mc-text-sm {
    font-size: 0.8rem;
}

.mc-mono {
    font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace;
}
"""


# ---------------------------------------------------------------------------
# HTML Helper Functions for Badges
# ---------------------------------------------------------------------------

def badge_html(text: str, badge_class: str) -> str:
    """Return HTML for a styled badge pill."""
    return f'<span class="mc-badge {badge_class}">{text}</span>'


def source_badge(source: str) -> str:
    """Return HTML badge for a finding source (AI, Manual, AI Modified)."""
    class_map = {
        "AI": "mc-badge-ai",
        "AI (Modified)": "mc-badge-modified",
        "Manual": "mc-badge-manual",
    }
    return badge_html(source, class_map.get(source, "mc-badge-ai"))


def adequacy_badge(adequacy: str) -> str:
    """Return HTML badge for adequacy status."""
    if adequacy == "Adequate":
        return badge_html("✓ Adequate", "mc-badge-adequate")
    elif adequacy == "Inadequate":
        return badge_html("✗ Inadequate", "mc-badge-inadequate")
    return ""


def category_badge(category: str) -> str:
    """Return HTML badge for a finding category."""
    class_map = {
        "RCT": "mc-badge-rct",
        "Coronal Restoration": "mc-badge-cr",
        "Lesion": "mc-badge-lesion",
    }
    return badge_html(category, class_map.get(category, "mc-badge-rct"))


def review_badge(status: str) -> str:
    """Return HTML badge for review status."""
    if status == "Reviewed":
        return badge_html("✓ Reviewed", "mc-badge-reviewed")
    return badge_html("Pending", "mc-badge-pending")


def no_findings_badge() -> str:
    """Return HTML badge for no findings detected."""
    return badge_html("No Findings", "mc-badge-no-findings")


def stat_card_html(value, label: str) -> str:
    """Return HTML for a compact stat card."""
    return f'''<div class="mc-stat-card">
        <div class="mc-stat-value">{value}</div>
        <div class="mc-stat-label">{label}</div>
    </div>'''


def stat_row_html(*cards: str) -> str:
    """Wrap stat cards in a flex row."""
    return f'<div class="mc-stat-row">{"".join(cards)}</div>'
