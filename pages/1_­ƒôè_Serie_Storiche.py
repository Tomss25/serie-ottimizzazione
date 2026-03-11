"""
Serie Storiche · Analisi & Grafici
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import re
from datetime import datetime, timedelta

try:
    import mstarpy
    MSTAR_AVAILABLE = True
except ImportError:
    MSTAR_AVAILABLE = False

# ── THEME (mirrors app.py) ────────────────────────────────────────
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

# ── PAGE HEADER ───────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>📊 Serie Storiche</h1>
    <p>Asset Historical Data Engine · Yahoo Finance + Morningstar · Multi-Asset Multi-Frequency</p>
</div>
""", unsafe_allow_html=True)

# ── ALIAS MAP ─────────────────────────────────────────────────────
ALIAS_MAP = {
    "SP500": "^GSPC", "S&P500": "^GSPC", "NASDAQ": "^NDX", "NASDAQ100": "^NDX",
    "DOWJONES": "^DJI", "DAX": "^GDAXI", "CAC40": "^FCHI", "ESTX50": "^STOXX50E",
    "EUROSTOXX": "^STOXX50E", "VIX": "^VIX", "GOLD": "GC=F", "OIL": "CL=F",
    "BITCOIN": "BTC-USD", "BTC": "BTC-USD", "EURUSD": "EURUSD=X"
}

# ── SIDEBAR ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f'<div class="sb-nav-title">📊 Serie Storiche</div>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<div class="section-header">Universo Investibile</div>', unsafe_allow_html=True)
    raw_input = st.text_area(
        "Tickers / ISIN",
        value="SP500\nSWDA.MI\nGOLD",
        height=140,
        help="Un codice per riga. Alias supportati: SP500, GOLD, BTC, EURUSD ecc."
    )

    st.markdown('<div class="section-header">Parametri Temporali</div>', unsafe_allow_html=True)
    years = st.selectbox("Orizzonte", [1, 3, 5, 10, 20], index=1,
                         format_func=lambda x: f"{x} ann{'o' if x==1 else 'i'}")
    freq_options = {"Giornaliero": "D", "Settimanale": "W", "Mensile": "ME"}
    selected_freq_label = st.selectbox("Frequenza", list(freq_options.keys()))
    selected_freq_code  = freq_options[selected_freq_label]

    st.markdown("---")
    run_btn = st.button("🔍  ESEGUI ANALISI", use_container_width=True)

# ── PROCESS TOKENS ───────────────────────────────────────────────
raw_tokens    = re.findall(r"[\w\.\-\^\=]+", raw_input.upper())
tickers_input = [ALIAS_MAP.get(t, t) for t in raw_tokens]

start_date = datetime.now() - timedelta(days=years * 365)
end_date   = datetime.now()

# ── DATA FUNCTIONS ────────────────────────────────────────────────
def get_data_yahoo(ticker, start_dt):
    try:
        df = yf.download(ticker, start=start_dt, progress=False, auto_adjust=True)
        if not df.empty:
            col = "Close" if "Close" in df.columns else df.columns[0]
            series = df[col].squeeze()
            if isinstance(series, pd.Series):
                return series.ffill()
    except:
        pass
    return None

def get_data_morningstar(isin, start_dt, end_dt):
    if not MSTAR_AVAILABLE:
        return None
    try:
        fund    = mstarpy.Funds(term=isin, country="it")
        history = fund.nav(start_date=start_dt, end_date=end_dt, frequency="daily")
        if history:
            df = pd.DataFrame(history)
            df["date"] = pd.to_datetime(df["date"])
            df.set_index("date", inplace=True)
            series = df["nav"]
            series.index = series.index.normalize().tz_localize(None)
            return series
    except:
        pass
    return None

# ── TABS ──────────────────────────────────────────────────────────
tab_analysis, tab_codes = st.tabs(["  📉  Analisi & Grafici  ", "  📋  Codici Utili  "])

# ── TAB 1: ANALYSIS ───────────────────────────────────────────────
with tab_analysis:
    if not run_btn:
        st.markdown(f"""
        <div style="text-align:center; padding:4rem 2rem; color:{TEXT_MUTED};">
            <div style="font-size:3rem; margin-bottom:1rem;">🔍</div>
            <div style="font-size:1rem; font-weight:600; color:{TEXT_PRIMARY};">Configura nella sidebar e premi <span style="color:{BLUE_BRIGHT};">ESEGUI ANALISI</span></div>
            <div style="font-size:0.82rem; margin-top:0.5rem;">Inserisci i ticker, seleziona orizzonte e frequenza</div>
        </div>
        """, unsafe_allow_html=True)
    elif not tickers_input:
        st.error("Inserisci almeno un ticker valido.")
    else:
        all_series = {}
        with st.spinner("Raccolta dati in corso…"):
            for t in tickers_input:
                series = get_data_yahoo(t, start_date)
                if series is None:
                    series = get_data_morningstar(t, start_date, end_date)
                if series is not None:
                    series.name = t
                    all_series[t] = series
                else:
                    st.warning(f"⚠️ Nessun dato per **{t}**")

        if not all_series:
            st.error("Nessun dato estratto.")
            st.stop()

        df_daily = pd.DataFrame(all_series).ffill().dropna()

        if selected_freq_code == "D":
            df_final   = df_daily
            ann_factor = 252
        else:
            df_final   = df_daily.resample(selected_freq_code).last()
            ann_factor = 52 if selected_freq_code == "W" else 12

        # KPI row
        metrics = []
        for col in df_final.columns:
            s = df_final[col]
            if len(s) > 1:
                ret  = s.pct_change().dropna()
                tot  = (s.iloc[-1] / s.iloc[0] - 1) * 100
                vol  = ret.std() * np.sqrt(ann_factor) * 100
                dd   = ((s - s.cummax()) / s.cummax()).min() * 100
                metrics.append({"Ticker": col, "Prezzo": round(s.iloc[-1], 2),
                                 "Rend %": round(tot, 2), "Volat %": round(vol, 2),
                                 "Max DD %": round(dd, 2)})

        st.markdown('<div class="section-header">Riepilogo Performance</div>', unsafe_allow_html=True)
        kpi_cols = st.columns(min(len(metrics), 4))
        for i, m in enumerate(metrics[:4]):
            col_i = kpi_cols[i % 4]
            pos = m["Rend %"] >= 0
            with col_i:
                st.markdown(f"""
                <div class="kpi-card">
                    <div class="kpi-label">{m["Ticker"]}</div>
                    <div class="kpi-value {'pos' if pos else 'neg'}">{m['Rend %']:+.2f}%</div>
                    <div class="kpi-sub">Vol: {m['Volat %']:.1f}% · DD: {m['Max DD %']:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        col_chart, col_table = st.columns([3, 2], gap="large")
        with col_chart:
            st.markdown('<div class="section-header">Performance Base 100</div>', unsafe_allow_html=True)
            df_b100 = (df_final / df_final.iloc[0]) * 100
            st.line_chart(df_b100, use_container_width=True)

        with col_table:
            st.markdown('<div class="section-header">Statistiche</div>', unsafe_allow_html=True)
            df_metrics = pd.DataFrame(metrics).set_index("Ticker")
            st.dataframe(df_metrics, use_container_width=True)

        st.markdown("---")

        # Correlation
        if len(df_final.columns) > 1:
            st.markdown('<div class="section-header">Matrice di Correlazione</div>', unsafe_allow_html=True)
            corr = df_final.pct_change().corr()
            plt.style.use("dark_background")
            fig, ax = plt.subplots(figsize=(min(12, 2 + len(df_final.columns) * 1.5), 4))
            fig.patch.set_facecolor("#1E293B")
            ax.set_facecolor("#1E293B")
            sns.heatmap(corr, annot=True, cmap="RdYlGn", fmt=".2f",
                        vmin=-1, vmax=1, ax=ax,
                        cbar_kws={"label": "Corr", "shrink": 0.8},
                        annot_kws={"size": 9})
            plt.tight_layout()
            st.pyplot(fig)
            plt.close()

        st.markdown("---")
        st.markdown('<div class="section-header">Serie Storica Completa</div>', unsafe_allow_html=True)
        st.dataframe(df_final.sort_index(ascending=False).round(2),
                     use_container_width=True, height=400)

        # Download
        st.markdown("---")
        st.markdown('<div class="section-header">Download</div>', unsafe_allow_html=True)
        csv = df_final.to_csv(sep=";", decimal=",", encoding="utf-8-sig")
        col_dl, col_info = st.columns([2, 5])
        with col_dl:
            st.download_button(
                label=f"📥 Scarica CSV ({selected_freq_label})",
                data=csv,
                file_name=f"serie_storiche_{selected_freq_label.lower()}.csv",
                mime="text/csv",
                use_container_width=True
            )
        with col_info:
            st.markdown(f"""
            <div style="padding:0.55rem 0; font-size:0.78rem; color:{TEXT_MUTED};">
                Il CSV può essere caricato direttamente nel <b style="color:{BLUE_BRIGHT};">Portfolio Optimizer</b>
                per l'ottimizzazione quantitativa.
            </div>
            """, unsafe_allow_html=True)

# ── TAB 2: CHEAT SHEET ────────────────────────────────────────────
with tab_codes:
    st.markdown(f"""
    <div style="font-size:0.82rem; color:{TEXT_MUTED}; margin-bottom:1.5rem;">
        Copia questi codici nella barra laterale. Ogni blocco ha il tasto copia integrato.
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin-bottom:0.8rem;">🇺🇸 Indici USA</div>', unsafe_allow_html=True)
        for label, code in [("S&P 500", "^GSPC"), ("NASDAQ 100", "^NDX"),
                             ("Dow Jones", "^DJI"), ("VIX", "^VIX"), ("Russell 2000", "^RUT")]:
            st.caption(label); st.code(code, language="text")

        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin:1rem 0 0.8rem;">🇪🇺 Europa</div>', unsafe_allow_html=True)
        for label, code in [("FTSE MIB", "FTSEMIB.MI"), ("DAX", "^GDAXI"),
                             ("CAC 40", "^FCHI"), ("Euro Stoxx 50", "^STOXX50E"),
                             ("FTSE 100", "^FTSE")]:
            st.caption(label); st.code(code, language="text")

    with col_b:
        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin-bottom:0.8rem;">🛢️ Materie Prime</div>', unsafe_allow_html=True)
        for label, code in [("Oro", "GC=F"), ("Petrolio WTI", "CL=F"),
                             ("Argento", "SI=F"), ("Gas Naturale", "NG=F"),
                             ("Rame", "HG=F")]:
            st.caption(label); st.code(code, language="text")

        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin:1rem 0 0.8rem;">₿ Crypto & Forex</div>', unsafe_allow_html=True)
        for label, code in [("Bitcoin", "BTC-USD"), ("Ethereum", "ETH-USD"),
                             ("EUR/USD", "EURUSD=X"), ("USD/JPY", "USDJPY=X"),
                             ("GBP/USD", "GBPUSD=X")]:
            st.caption(label); st.code(code, language="text")

    with col_c:
        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin-bottom:0.8rem;">🇮🇹 ETF Milano (.MI)</div>', unsafe_allow_html=True)
        for label, code in [("MSCI World", "SWDA.MI"), ("EM IMI", "EIMI.MI"),
                             ("S&P 500 EUR H", "CSPX.MI"), ("EUR Gov Bond", "XGLE.MI"),
                             ("ENEL", "ENEL.MI"), ("ISP", "ISP.MI"),
                             ("STM", "STM.MI"), ("ENI", "ENI.MI")]:
            st.caption(label); st.code(code, language="text")

        st.markdown(f'<div style="font-weight:700; color:{BLUE_BRIGHT}; font-size:0.9rem; margin:1rem 0 0.8rem;">🔑 ISIN (Morningstar)</div>', unsafe_allow_html=True)
        st.caption("Fondo Esempio Obbligazionario")
        st.code("LU1287022708", language="text")
        st.caption("Fondo Esempio Azionario")
        st.code("LU0323578657", language="text")
