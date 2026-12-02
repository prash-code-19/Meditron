"""
Meditron — Clinical CSS Design System (Light & Dark Mode).
Renders a fixed, pure-CSS animated Stethoscope & ECG Pulse background layer
that never gets clipped by Streamlit containers, plus startup splash screen
and full-hitbox clickable navigation controls.
"""

import streamlit as st


def inject_styles(dark_mode: bool = False):
    """Inject the Meditron CSS design system AND fixed animated stethoscope background layer."""
    st.markdown(f"<style>{get_css(dark_mode)}</style>", unsafe_allow_html=True)
    st.markdown(get_stethoscope_bg_html(dark_mode), unsafe_allow_html=True)


def get_stethoscope_bg_html(dark_mode: bool = False) -> str:
    """Return a fixed full-viewport HTML/SVG layer with pure CSS animations (guaranteed visible)."""
    if dark_mode:
        steth_stroke = "rgba(45, 212, 191, 0.22)"
        pulse_stroke = "rgba(56, 189, 248, 0.34)"
        diaphragm_fill = "rgba(20, 184, 166, 0.14)"
    else:
        steth_stroke = "rgba(13, 115, 119, 0.18)"
        pulse_stroke = "rgba(13, 115, 119, 0.28)"
        diaphragm_fill = "rgba(13, 115, 119, 0.10)"

    return f"""
<div class="mc-bg-stethoscope-layer" aria-hidden="true">
  <svg class="mc-bg-steth-svg" viewBox="0 0 460 440" fill="none" xmlns="http://www.w3.org/2000/svg">
    <!-- Binaural Earpieces & Y-Tube -->
    <g stroke="{steth_stroke}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">
      <path d="M130 65 V150 C130 205 172 238 215 238 C258 238 300 205 300 150 V65"/>
      <path d="M112 65 H148"/>
      <path d="M282 65 H318"/>
      <path d="M215 238 V316 C215 362 264 385 308 362 C346 343 354 298 336 268"/>
      <circle cx="328" cy="248" r="28" fill="{diaphragm_fill}"/>
      <circle cx="328" cy="248" r="11"/>
    </g>

    <!-- Expanding Acoustic Pulse Rings around Diaphragm -->
    <circle class="mc-steth-ring-1" cx="328" cy="248" r="28" stroke="{pulse_stroke}" stroke-width="3.2"/>
    <circle class="mc-steth-ring-2" cx="328" cy="248" r="28" stroke="{pulse_stroke}" stroke-width="2.4"/>

    <!-- Animated ECG Heartbeat Waveform -->
    <path class="mc-steth-ecg"
          d="M16 398 H110 L132 366 L154 426 L176 346 L198 414 L218 398 H444"
          stroke="{pulse_stroke}"
          stroke-width="4.5"
          stroke-linecap="round"
          stroke-linejoin="round"/>
  </svg>
</div>
"""


def get_css(dark_mode: bool = False) -> str:
    if dark_mode:
        bg_page = "#0B1220"
        bg_card = "rgba(19, 28, 46, 0.92)"
        bg_input = "#1E293B"
        bg_input_hover = "#263449"
        border_col = "#334155"
        text_main = "#F1F5F9"
        text_muted = "#94A3B8"
        btn_sec_bg = "#1E293B"
        btn_sec_text = "#F8FAFC"
        btn_sec_border = "#475569"
        btn_sec_hover_bg = "#0D7377"
        btn_sec_hover_text = "#FFFFFF"
        splash_bg = "#0B1220"
        splash_text = "#F1F5F9"
    else:
        bg_page = "#F4F7FA"
        bg_card = "rgba(255, 255, 255, 0.92)"
        bg_input = "#FFFFFF"
        bg_input_hover = "#F8FAFC"
        border_col = "#CBD5E1"
        text_main = "#0F172A"
        text_muted = "#475569"
        btn_sec_bg = "#FFFFFF"
        btn_sec_text = "#0F172A"
        btn_sec_border = "#94A3B8"
        btn_sec_hover_bg = "#E6F4F4"
        btn_sec_hover_text = "#0D7377"
        splash_bg = "#F4F7FA"
        splash_text = "#0F172A"

    return f"""
/* =====================================================================
   FIXED ANIMATED STETHOSCOPE & ECG BACKGROUND LAYER (ALWAYS VISIBLE)
   ===================================================================== */

@keyframes mcStethFloat {{
  0%, 100% {{ transform: translateY(0px) rotate(-4deg); }}
  50%      {{ transform: translateY(-14px) rotate(-1.5deg); }}
}}

@keyframes mcAcousticPulse {{
  0%   {{ transform: scale(1);   opacity: 0.9; }}
  70%  {{ transform: scale(2.1); opacity: 0; }}
  100% {{ transform: scale(2.1); opacity: 0; }}
}}

@keyframes mcEcgSweep {{
  0%   {{ stroke-dashoffset: 520; }}
  100% {{ stroke-dashoffset: 0; }}
}}

.mc-bg-stethoscope-layer {{
  position: fixed;
  right: 2.5%;
  bottom: 3.5%;
  width: 390px;
  height: 375px;
  z-index: 1;
  pointer-events: none !important;
  user-select: none !important;
  animation: mcStethFloat 5.5s ease-in-out infinite;
}}

.mc-bg-steth-svg {{
  width: 100%;
  height: 100%;
  overflow: visible;
}}

.mc-steth-ring-1 {{
  transform-box: fill-box;
  transform-origin: center;
  animation: mcAcousticPulse 3s ease-out infinite;
}}

.mc-steth-ring-2 {{
  transform-box: fill-box;
  transform-origin: center;
  animation: mcAcousticPulse 3s ease-out 1.1s infinite;
}}

.mc-steth-ecg {{
  stroke-dasharray: 220 300;
  animation: mcEcgSweep 3.4s linear infinite;
}}

/* =====================================================================
   STARTUP LOADING SCREEN
   ===================================================================== */

@keyframes mcSplashFade {{
  0%   {{ opacity: 1; visibility: visible; pointer-events: all; }}
  72%  {{ opacity: 1; visibility: visible; pointer-events: all; }}
  100% {{ opacity: 0; visibility: hidden; pointer-events: none; }}
}}

@keyframes mcPulseRing {{
  0%   {{ transform: scale(0.95); opacity: 0.7; }}
  50%  {{ transform: scale(1.06); opacity: 1; }}
  100% {{ transform: scale(0.95); opacity: 0.7; }}
}}

@keyframes mcLoadBar {{
  0%   {{ width: 10%; }}
  60%  {{ width: 78%; }}
  100% {{ width: 100%; }}
}}

.mc-startup-overlay {{
  position: fixed;
  inset: 0;
  z-index: 999999;
  background: {splash_bg};
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  animation: mcSplashFade 1.5s ease-out forwards;
}}

.mc-startup-logo {{
  width: 78px;
  height: 78px;
  animation: mcPulseRing 1.2s ease-in-out infinite;
}}

.mc-startup-title {{
  font-size: 1.9rem;
  font-weight: 800;
  color: #0D7377;
  letter-spacing: -0.02em;
}}

.mc-startup-sub {{
  font-size: 0.9rem;
  font-weight: 600;
  color: {splash_text};
  opacity: 0.8;
}}

.mc-startup-track {{
  width: 240px;
  height: 6px;
  background: rgba(13, 115, 119, 0.2);
  border-radius: 999px;
  overflow: hidden;
  margin-top: 4px;
}}

.mc-startup-fill {{
  height: 100%;
  background: linear-gradient(90deg, #0D7377, #2DD4BF);
  border-radius: 999px;
  animation: mcLoadBar 1.3s ease-out forwards;
}}

/* =====================================================================
   COMPLETELY REMOVE TOP HEADER OVERLAY SO TOP BUTTONS ARE 100% CLICKABLE
   ===================================================================== */

header[data-testid="stHeader"],
[data-testid="stHeader"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"] {{
  display: none !important;
  height: 0px !important;
  pointer-events: none !important;
}}

.block-container,
[data-testid="stMainBlockContainer"] {{
  max-width: 1360px !important;
  padding-top: 2.2rem !important;
  padding-bottom: 2.5rem !important;
  position: relative !important;
  z-index: 10 !important;
  background: transparent !important;
}}

#MainMenu {{visibility: hidden;}}
footer {{visibility: hidden;}}

/* =====================================================================
   MAIN CANVAS (TRANSPARENT OVERLAY SO FIXED STETHOSCOPE SHOWS THROUGH)
   ===================================================================== */

[data-testid="stAppViewContainer"] {{
  background-color: {bg_page} !important;
  color: {text_main} !important;
}}

[data-testid="stMain"],
[data-testid="stAppViewBlockContainer"] {{
  background-color: transparent !important;
  color: {text_main} !important;
}}

/* =====================================================================
   SIDEBAR (CONSISTENT HIGH-CONTRAST CLINICAL RAIL)
   ===================================================================== */

[data-testid="stSidebar"] {{
  background-color: #0F172A !important;
  border-right: 1px solid #334155 !important;
  z-index: 20 !important;
}}

[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
  padding-top: 1.5rem !important;
}}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] div {{
  color: #F8FAFC;
}}

[data-testid="stSidebar"] .mc-logo {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 0 14px 0;
  border-bottom: 1px solid #334155;
  margin-bottom: 14px;
}}

[data-testid="stSidebar"] .mc-logo-icon {{
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  border-radius: 10px;
}}

[data-testid="stSidebar"] .mc-logo-text {{
  font-size: 1.45rem;
  font-weight: 800;
  color: #2DD4BF !important;
  letter-spacing: -0.02em;
  line-height: 1.15;
}}

[data-testid="stSidebar"] .mc-logo-sub {{
  font-size: 0.74rem;
  font-weight: 500;
  color: #CBD5E1 !important;
}}

[data-testid="stSidebar"] .mc-inst-pill {{
  display: inline-block;
  margin-top: 5px;
  padding: 2px 9px;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #99F6E4 !important;
  background: rgba(20, 184, 166, 0.18);
  border: 1px solid rgba(45, 212, 191, 0.45);
  border-radius: 999px;
}}

/* Sidebar File Uploader */
[data-testid="stSidebar"] [data-testid="stFileUploader"] > div:first-child {{
  background-color: #1E293B !important;
  border: 1.5px dashed #2DD4BF !important;
  border-radius: 10px !important;
}}

[data-testid="stSidebar"] [data-testid="stFileUploader"] button {{
  background-color: #0D7377 !important;
  color: #FFFFFF !important;
  border: 1px solid #14B8A6 !important;
}}

[data-testid="stSidebar"] [data-testid="stFileUploader"] button * {{
  color: #FFFFFF !important;
}}

/* Sidebar Stat Cards */
[data-testid="stSidebar"] .mc-stat-row {{
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}}

[data-testid="stSidebar"] .mc-stat-card {{
  flex: 1;
  background: #1E293B;
  border: 1px solid #334155;
  border-radius: 8px;
  padding: 8px 4px;
  text-align: center;
}}

[data-testid="stSidebar"] .mc-stat-value {{
  font-size: 1.25rem;
  font-weight: 800;
  color: #2DD4BF !important;
  line-height: 1.2;
}}

[data-testid="stSidebar"] .mc-stat-label {{
  font-size: 0.65rem;
  font-weight: 700;
  color: #CBD5E1 !important;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}}

/* Sidebar Expander */
[data-testid="stSidebar"] [data-testid="stExpander"] {{
  background-color: #1E293B !important;
  border: 1px solid #334155 !important;
  border-radius: 10px !important;
}}

[data-testid="stSidebar"] [data-testid="stExpander"] summary,
[data-testid="stSidebar"] [data-testid="stExpander"] summary * {{
  color: #F8FAFC !important;
  font-weight: 700 !important;
}}

/* =====================================================================
   FULL-AREA CLICKABLE BUTTONS (100% HITBOX + HIGH CONTRAST)
   ===================================================================== */

[data-testid="stHorizontalBlock"],
[data-testid="column"],
[data-testid="stVerticalBlock"],
[data-testid="stElementContainer"],
[data-testid="stButton"],
[data-testid="stFormSubmitButton"],
[data-testid="stDownloadButton"] {{
  position: relative !important;
  z-index: 15 !important;
  overflow: visible !important;
}}

[data-testid="stButton"] > button,
[data-testid="stFormSubmitButton"] > button,
[data-testid="stDownloadButton"] > button {{
  position: relative !important;
  z-index: 20 !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  min-height: 44px !important;
  height: auto !important;
  padding: 0.55rem 0.9rem !important;
  border-radius: 8px !important;
  font-weight: 700 !important;
  font-size: 0.88rem !important;
  line-height: 1.25 !important;
  cursor: pointer !important;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
  opacity: 1 !important;
  transform: none !important;
}}

[data-testid="stButton"] > button *,
[data-testid="stFormSubmitButton"] > button *,
[data-testid="stDownloadButton"] > button * {{
  pointer-events: none !important;
}}

/* Primary Buttons */
[data-testid="stButton"] > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button,
[data-testid="stDownloadButton"] > button {{
  background-color: #0D7377 !important;
  border: 1.5px solid #14B8A6 !important;
  color: #FFFFFF !important;
}}

[data-testid="stButton"] > button[kind="primary"] p,
[data-testid="stButton"] > button[kind="primary"] span,
[data-testid="stFormSubmitButton"] > button p,
[data-testid="stFormSubmitButton"] > button span,
[data-testid="stDownloadButton"] > button p,
[data-testid="stDownloadButton"] > button span {{
  color: #FFFFFF !important;
}}

[data-testid="stButton"] > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] > button:hover,
[data-testid="stDownloadButton"] > button:hover {{
  background-color: #095457 !important;
  border-color: #2DD4BF !important;
}}

/* Secondary Buttons in Sidebar */
[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="secondary"] {{
  background-color: #1E293B !important;
  border: 1.5px solid #475569 !important;
  color: #F8FAFC !important;
}}

[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="secondary"] p,
[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="secondary"] span {{
  color: #F8FAFC !important;
}}

[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="secondary"]:hover {{
  background-color: #334155 !important;
  border-color: #2DD4BF !important;
}}

/* Secondary Buttons in Main Area */
[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"] {{
  background-color: {btn_sec_bg} !important;
  border: 1.5px solid {btn_sec_border} !important;
  color: {btn_sec_text} !important;
}}

[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"] p,
[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"] span {{
  color: {btn_sec_text} !important;
}}

[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"]:hover {{
  background-color: {btn_sec_hover_bg} !important;
  border-color: #14B8A6 !important;
  color: {btn_sec_hover_text} !important;
}}

[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"]:hover p,
[data-testid="stMain"] [data-testid="stButton"] > button[kind="secondary"]:hover span {{
  color: {btn_sec_hover_text} !important;
}}

/* =====================================================================
   STRICT INPUT, TEXTBOX & SELECTBOX CONTRAST
   ===================================================================== */

[data-testid="stMain"] input[type="text"],
[data-testid="stMain"] textarea,
[data-testid="stMain"] [data-baseweb="input"] > div,
[data-testid="stMain"] [data-baseweb="select"] > div {{
  background-color: {bg_input} !important;
  border: 1.5px solid {border_col} !important;
  color: {text_main} !important;
  border-radius: 8px !important;
}}

[data-testid="stMain"] input[type="text"]::placeholder,
[data-testid="stMain"] textarea::placeholder {{
  color: {text_muted} !important;
  opacity: 0.85 !important;
}}

[data-testid="stMain"] [data-baseweb="select"] span,
[data-testid="stMain"] [data-baseweb="select"] div {{
  color: {text_main} !important;
}}

[data-baseweb="popover"] ul,
[data-baseweb="menu"] {{
  background-color: {bg_card} !important;
  border: 1px solid {border_col} !important;
}}

[data-baseweb="menu"] li,
[data-baseweb="menu"] li * {{
  color: {text_main} !important;
  background-color: transparent !important;
}}

[data-baseweb="menu"] li:hover {{
  background-color: {bg_input_hover} !important;
}}

[data-testid="stMain"] [data-testid="stExpander"] {{
  background-color: {bg_card} !important;
  border: 1px solid {border_col} !important;
  border-radius: 10px !important;
}}

[data-testid="stMain"] [data-testid="stExpander"] summary,
[data-testid="stMain"] [data-testid="stExpander"] summary * {{
  color: {text_main} !important;
  font-weight: 700 !important;
}}

[data-testid="stMain"] label,
[data-testid="stMain"] [data-testid="stCheckbox"] span,
[data-testid="stMain"] [data-testid="stMetricValue"],
[data-testid="stMain"] [data-testid="stMetricLabel"] {{
  color: {text_main} !important;
}}

/* =====================================================================
   CARDS, BADGES & WELCOME PANEL
   ===================================================================== */

.mc-card {{
  background: {bg_card};
  backdrop-filter: blur(4px);
  border: 1px solid {border_col};
  border-left: 4px solid #0D7377;
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 12px;
  box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
}}

.mc-card-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}}

.mc-card-filename {{
  font-size: 0.98rem;
  font-weight: 700;
  color: {text_main} !important;
  margin: 0;
}}

.mc-badge {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 0.73rem;
  font-weight: 700;
  color: #FFFFFF !important;
  white-space: nowrap;
}}

.mc-badge-adequate    {{ background: #15803D; }}
.mc-badge-inadequate  {{ background: #DC2626; }}
.mc-badge-lesion      {{ background: #D97706; }}
.mc-badge-rct         {{ background: #0D7377; }}
.mc-badge-cr          {{ background: #1D4ED8; }}
.mc-badge-ai          {{ background: #2563EB; }}
.mc-badge-manual      {{ background: #7C3AED; }}
.mc-badge-modified    {{ background: #0891B2; }}
.mc-badge-no-findings {{ background: #64748B; }}
.mc-badge-reviewed    {{ background: #15803D; }}
.mc-badge-pending     {{ background: #64748B; }}

.mc-finding-conf {{
  color: {text_muted} !important;
  font-size: 0.76rem;
  font-weight: 700;
}}

.mc-welcome {{
  text-align: center;
  padding: 32px 24px;
  max-width: 720px;
  margin: 12px auto;
  background: {bg_card};
  backdrop-filter: blur(4px);
  border: 1px solid {border_col};
  border-radius: 16px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.07);
}}

.mc-welcome-banner {{
  width: 100%;
  max-width: 620px;
  height: auto;
  border-radius: 12px;
  margin: 0 auto 20px auto;
  display: block;
}}

.mc-welcome-brand {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-bottom: 8px;
}}

.mc-welcome h1 {{
  font-size: 2rem;
  font-weight: 800;
  color: #0D7377 !important;
  margin: 0;
}}

.mc-welcome p {{
  font-size: 0.96rem;
  color: {text_muted} !important;
  line-height: 1.6;
  max-width: 560px;
  margin: 0 auto 6px auto;
}}

.mc-empty-state {{
  text-align: center;
  padding: 40px 20px;
  background: {bg_card};
  backdrop-filter: blur(4px);
  border: 1.5px dashed {border_col};
  border-radius: 12px;
  margin-top: 8px;
}}

.mc-empty-state p {{
  color: {text_main} !important;
  font-size: 0.94rem;
  margin: 10px 0 0 0;
}}

.mc-section-header {{
  font-size: 1.15rem;
  font-weight: 800;
  color: {text_main} !important;
  padding-bottom: 6px;
  border-bottom: 2px solid #0D7377;
  margin-bottom: 12px;
}}

.mc-section-subheader {{
  font-size: 0.92rem;
  font-weight: 700;
  color: {text_main} !important;
  margin-bottom: 8px;
}}

.mc-flex-row {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
.mc-gap-sm {{ gap: 4px; }}
.mc-mt-sm {{ margin-top: 6px; }}
.mc-text-secondary {{ color: {text_muted} !important; font-size: 0.85rem; font-weight: 500; }}
"""


def badge_html(text: str, badge_class: str) -> str:
    return f'<span class="mc-badge {badge_class}">{text}</span>'


def source_badge(source: str) -> str:
    class_map = {
        "AI": "mc-badge-ai",
        "AI (Modified)": "mc-badge-modified",
        "Manual": "mc-badge-manual",
    }
    return badge_html(source, class_map.get(source, "mc-badge-ai"))


def adequacy_badge(adequacy: str) -> str:
    if adequacy == "Adequate":
        return badge_html("✓ Adequate", "mc-badge-adequate")
    elif adequacy == "Inadequate":
        return badge_html("✕ Inadequate", "mc-badge-inadequate")
    return ""


def category_badge(category: str) -> str:
    symbols = {
        "RCT": "⚕ RCT",
        "Coronal Restoration": "◈ Restoration",
        "Lesion": "▲ Lesion",
    }
    class_map = {
        "RCT": "mc-badge-rct",
        "Coronal Restoration": "mc-badge-cr",
        "Lesion": "mc-badge-lesion",
    }
    return badge_html(symbols.get(category, category), class_map.get(category, "mc-badge-rct"))


def review_badge(status: str) -> str:
    if status == "Reviewed":
        return badge_html("✓ Reviewed", "mc-badge-reviewed")
    return badge_html("● Pending", "mc-badge-pending")


def no_findings_badge() -> str:
    return badge_html("○ No Findings", "mc-badge-no-findings")


def stat_card_html(value, label: str) -> str:
    return f"""<div class="mc-stat-card">
      <div class="mc-stat-value">{value}</div>
      <div class="mc-stat-label">{label}</div>
    </div>"""


def stat_row_html(*cards: str) -> str:
    return f'<div class="mc-stat-row">{"".join(cards)}</div>'
