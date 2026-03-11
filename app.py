"""
Quant Platform · Main Entry
===========================
Run with: streamlit run app.py
"""

import streamlit as st

st.set_page_config(
    page_title="Quant Platform",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── THEME TOKENS ─────────────────────────────────────────────────
BG_PRIMARY   = "#0A0F1E"
BG_SECONDARY = "#0F172A"
BG_CARD      = "#1E293B"
NAVY         = "#0F3460"
NAVY_LIGHT   = "#1A4A7A"
BLUE_ACCENT  = "#1D6FA4"
BLUE_BRIGHT  = "#38BDF8"
TEXT_PRIMARY = "#F1F5F9"
TEXT_MUTED   = "#94A3B8"
BORDER       = "#1E3A5F"
GREEN        = "#10B981"
RED          = "#F43F5E"

# ── GLOBAL CSS ───────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap');

*, *::before, *::after {{ box-sizing: border-box; }}

html, body, [data-testid="stAppViewContainer"] {{
    background-color: {BG_PRIMARY} !important;
    color: {TEXT_PRIMARY};
    font-family: 'Outfit', sans-serif;
}}
[data-testid="stHeader"] {{
    background-color: {BG_PRIMARY} !important;
    border-bottom: 1px solid {BORDER};
}}
[data-testid="stToolbar"] {{ display: none !important; }}
.block-container {{
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1400px;
}}

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {BG_SECONDARY} 0%, {BG_PRIMARY} 100%) !important;
    border-right: 1px solid {BORDER} !important;
}}
[data-testid="stSidebar"] * {{
    color: {TEXT_PRIMARY} !important;
    font-family: 'Outfit', sans-serif !important;
}}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stMarkdown p {{
    color: {TEXT_MUTED} !important;
    font-size: 0.78rem !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}}
[data-testid="stSidebar"] .stSelectbox > div > div,
[data-testid="stSidebar"] .stTextArea textarea,
[data-testid="stSidebar"] .stNumberInput input {{
    background-color: {BG_CARD} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
    color: {TEXT_PRIMARY} !important;
}}
[data-testid="stSidebar"] hr {{
    border-color: {BORDER} !important;
    margin: 1.2rem 0 !important;
}}
[data-testid="stSidebar"] [data-testid="stSlider"] > div > div > div > div {{
    background-color: {BLUE_BRIGHT} !important;
}}

/* ── BUTTONS ── */
.stButton > button {{
    background: linear-gradient(135deg, {NAVY} 0%, {BLUE_ACCENT} 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid {BLUE_BRIGHT}40 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.04em;
    padding: 0.55rem 1.4rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 15px rgba(29,111,164,0.35) !important;
    font-family: 'Outfit', sans-serif !important;
}}
.stButton > button:hover {{
    background: linear-gradient(135deg, {NAVY_LIGHT} 0%, {BLUE_BRIGHT} 100%) !important;
    box-shadow: 0 6px 20px rgba(56,189,248,0.4) !important;
    transform: translateY(-1px) !important;
}}
div.stDownloadButton > button {{
    background: transparent !important;
    color: {BLUE_BRIGHT} !important;
    border: 1px solid {BLUE_BRIGHT} !important;
    border-radius: 10px !important;
}}

/* ── TABS ── */
[data-testid="stTabs"] [role="tablist"] {{
    background: {BG_CARD};
    border-radius: 12px;
    border: 1px solid {BORDER};
    padding: 4px;
    gap: 4px;
}}
[data-testid="stTabs"] button[role="tab"] {{
    border-radius: 9px !important;
    color: {TEXT_MUTED} !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
    padding: 7px 18px !important;
    font-family: 'Outfit', sans-serif !important;
}}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
    background: linear-gradient(135deg, {NAVY} 0%, {BLUE_ACCENT} 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 2px 10px rgba(29,111,164,0.4) !important;
}}

/* ── METRICS / KPI ── */
[data-testid="stMetric"] {{
    background: {BG_CARD} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 12px !important;
    padding: 1rem 1.3rem !important;
}}
[data-testid="stMetricLabel"] {{
    color: {TEXT_MUTED} !important;
    font-size: 0.72rem !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-family: 'Outfit', sans-serif !important;
}}
[data-testid="stMetricValue"] {{
    color: {TEXT_PRIMARY} !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 1.5rem !important;
    font-weight: 700 !important;
}}

/* ── DATAFRAME ── */
.stDataFrame, .stTable {{
    border-radius: 12px !important;
    overflow: hidden !important;
    border: 1px solid {BORDER} !important;
}}
thead tr th {{
    background: {NAVY} !important;
    color: #FFFFFF !important;
    font-size: 0.72rem !important;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    border-bottom: 1px solid {BORDER} !important;
    font-family: 'Outfit', sans-serif !important;
}}
tbody tr td {{
    color: {TEXT_PRIMARY} !important;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem !important;
    border-bottom: 1px solid {BORDER}55 !important;
}}
tbody tr:hover td {{ background: {NAVY}30 !important; }}

/* ── ALERTS ── */
[data-testid="stAlert"] {{ border-radius: 12px !important; }}

/* ── FILE UPLOADER ── */
[data-testid="stFileUploader"] {{
    background: {BG_CARD} !important;
    border: 1.5px dashed {BORDER} !important;
    border-radius: 12px !important;
}}
[data-testid="stFileUploader"]:hover {{ border-color: {BLUE_BRIGHT} !important; }}

/* ── SELECTBOX / MULTISELECT ── */
[data-testid="stMultiSelect"] > div,
[data-testid="stSelectbox"] > div {{
    background: {BG_CARD} !important;
    border-color: {BORDER} !important;
    border-radius: 10px !important;
}}

/* ── PROGRESS ── */
[data-testid="stProgress"] > div > div {{
    background: linear-gradient(90deg, {BLUE_ACCENT}, {BLUE_BRIGHT}) !important;
    border-radius: 4px !important;
}}

/* ── DIVIDER ── */
hr {{
    border: none;
    border-top: 1px solid {BORDER};
    margin: 1.5rem 0;
}}

/* ── CUSTOM KPI CARDS ── */
.kpi-card {{
    background: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 14px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    position: relative;
    overflow: hidden;
}}
.kpi-card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, {BLUE_ACCENT}, {BLUE_BRIGHT});
    border-radius: 14px 14px 0 0;
}}
.kpi-label {{
    font-size: 0.7rem;
    font-weight: 600;
    color: {TEXT_MUTED};
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 0.5rem;
}}
.kpi-value {{
    font-size: 1.65rem;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    color: {TEXT_PRIMARY};
    line-height: 1.1;
}}
.kpi-value.pos {{ color: {GREEN}; }}
.kpi-value.neg {{ color: {RED}; }}
.kpi-sub {{ font-size: 0.7rem; color: {TEXT_MUTED}; margin-top: 0.3rem; }}

/* ── SECTION HEADER ── */
.section-header {{
    font-size: 0.7rem;
    font-weight: 700;
    color: {TEXT_MUTED};
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 0.8rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid {BORDER};
}}

/* ── PAGE HEADER ── */
.page-header {{
    background: linear-gradient(135deg, {NAVY} 0%, {BLUE_ACCENT} 60%, {NAVY_LIGHT} 100%);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    border: 1px solid {BLUE_BRIGHT}30;
    box-shadow: 0 8px 32px rgba(15,52,96,0.6);
    position: relative;
    overflow: hidden;
}}
.page-header::after {{
    content: '';
    position: absolute;
    top: -40px; right: -40px;
    width: 160px; height: 160px;
    background: radial-gradient(circle, {BLUE_BRIGHT}15, transparent 70%);
    border-radius: 50%;
}}
.page-header h1 {{
    color: #FFFFFF !important;
    font-size: 1.8rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    margin: 0 0 0.3rem 0;
}}
.page-header p {{
    color: {BLUE_BRIGHT}CC !important;
    font-size: 0.85rem;
    margin: 0;
    letter-spacing: 0.02em;
}}

/* ── METHODOLOGY BOX ── */
.method-box {{
    background: {BG_CARD};
    border: 1px solid {BORDER};
    border-left: 4px solid {BLUE_BRIGHT};
    border-radius: 12px;
    padding: 1.5rem 1.8rem;
    margin-bottom: 1.2rem;
}}
.method-box h4 {{
    color: {BLUE_BRIGHT} !important;
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0 0 0.6rem 0;
}}
.method-box p {{
    color: {TEXT_MUTED};
    font-size: 0.85rem;
    line-height: 1.75;
    margin: 0;
}}

/* Nav pills on home */
.nav-pill {{
    background: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 14px;
    padding: 1.8rem;
    text-align: center;
    transition: all 0.2s ease;
    cursor: pointer;
}}
.nav-pill:hover {{
    border-color: {BLUE_BRIGHT};
    box-shadow: 0 0 20px {BLUE_BRIGHT}20;
}}

input[type="text"], .stTextInput input {{
    background: {BG_CARD} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
    color: {TEXT_PRIMARY} !important;
}}

/* status badge */
.badge {{
    display: inline-flex; align-items: center; gap: 6px;
    background: {BG_CARD}; border: 1px solid {BORDER};
    border-radius: 20px; padding: 3px 12px;
    font-size: 0.72rem; font-weight: 500; color: {TEXT_MUTED};
}}
.dot {{ width: 6px; height: 6px; border-radius: 50%; }}

/* Sidebar nav label */
.sb-nav-title {{
    font-size: 0.62rem !important;
    font-weight: 700 !important;
    color: {BLUE_BRIGHT} !important;
    text-transform: uppercase !important;
    letter-spacing: 0.14em !important;
}}
</style>
""", unsafe_allow_html=True)

# ── HOME PAGE ─────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>📐 Quant Platform</h1>
    <p>Asset Data Engine · Strategic Portfolio Optimizer · Institutional Grade Analytics</p>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:1.5rem; margin-bottom:2rem;">
    <div class="nav-pill">
        <div style="font-size:2.2rem; margin-bottom:0.8rem;">📊</div>
        <div style="font-weight:700; color:#F1F5F9; font-size:1rem; margin-bottom:0.4rem;">Serie Storiche</div>
        <div style="font-size:0.8rem; color:#94A3B8; line-height:1.6;">
            Estrazione dati multi-sorgente (Yahoo + Morningstar). Analisi performance, correlazione e download CSV.
        </div>
    </div>
    <div class="nav-pill">
        <div style="font-size:2.2rem; margin-bottom:0.8rem;">🎯</div>
        <div style="font-weight:700; color:#F1F5F9; font-size:1rem; margin-bottom:0.4rem;">Portfolio Optimizer</div>
        <div style="font-size:0.8rem; color:#94A3B8; line-height:1.6;">
            Markowitz, Montecarlo, CVaR, GMV Shrinkage. Backtest walk-forward e proiezioni GBM stocastiche.
        </div>
    </div>
    <div class="nav-pill">
        <div style="font-size:2.2rem; margin-bottom:0.8rem;">📖</div>
        <div style="font-weight:700; color:#F1F5F9; font-size:1rem; margin-bottom:0.4rem;">Nota Metodologica</div>
        <div style="font-size:0.8rem; color:#94A3B8; line-height:1.6;">
            Documentazione tecnica completa dei modelli quantitativi, fonti dati e ipotesi di calcolo.
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:{BG_CARD}; border:1px solid {BORDER}; border-radius:14px; padding:1.5rem 2rem; margin-top:1rem;">
    <div style="font-size:0.72rem; font-weight:700; color:{TEXT_MUTED}; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:1rem;">Come iniziare</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:1rem;">
        <div>
            <div style="font-size:0.85rem; color:{TEXT_PRIMARY}; font-weight:600; margin-bottom:0.4rem;">1 · Recupera i dati</div>
            <div style="font-size:0.8rem; color:{TEXT_MUTED}; line-height:1.6;">Usa <b style='color:{BLUE_BRIGHT}'>Serie Storiche → Analisi & Grafici</b> per scaricare le serie temporali degli asset via Yahoo Finance o Morningstar. Esporta il CSV.</div>
        </div>
        <div>
            <div style="font-size:0.85rem; color:{TEXT_PRIMARY}; font-weight:600; margin-bottom:0.4rem;">2 · Ottimizza il portafoglio</div>
            <div style="font-size:0.8rem; color:{TEXT_MUTED}; line-height:1.6;">Carica il CSV esportato (o un file esterno) in <b style='color:{BLUE_BRIGHT}'>Portfolio Optimizer → [qualsiasi modello]</b> per calcolare i pesi ottimali.</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="margin-top:2.5rem; padding-top:1rem; border-top:1px solid {BORDER}; font-size:0.72rem; color:{TEXT_MUTED}; text-align:center;">
    Quant Platform · Solo uso analitico · Non costituisce consulenza finanziaria
</div>
""", unsafe_allow_html=True)
