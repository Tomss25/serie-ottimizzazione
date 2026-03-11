"""
Portfolio Optimizer · Markowitz & Montecarlo
"""

import streamlit as st
import pandas as pd
import numpy as np
from scipy.optimize import minimize
import plotly.graph_objects as go
from sklearn.covariance import LedoitWolf

# ── THEME ─────────────────────────────────────────────────────────
BG_PRIMARY  = "#0A0F1E"
BG_SECONDARY= "#0F172A"
BG_CARD     = "#1E293B"
NAVY        = "#0F3460"
NAVY_LIGHT  = "#1A4A7A"
BLUE_ACCENT = "#1D6FA4"
BLUE_BRIGHT = "#38BDF8"
TEXT_PRIMARY= "#F1F5F9"
TEXT_MUTED  = "#94A3B8"
BORDER      = "#1E3A5F"
GREEN       = "#10B981"
RED         = "#F43F5E"
GOLD        = "#F59E0B"
CHART_COLORS= ["#38BDF8","#10B981","#F59E0B","#F43F5E","#A78BFA","#2DD4BF","#FB923C","#86EFAC"]

PLOTLY_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor=BG_SECONDARY,
    font=dict(color=TEXT_PRIMARY, family="Outfit, sans-serif", size=12),
    xaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickcolor=BORDER,
               tickfont=dict(color=TEXT_MUTED), zerolinecolor=BORDER),
    yaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickcolor=BORDER,
               tickfont=dict(color=TEXT_MUTED), zerolinecolor=BORDER),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=BORDER, font=dict(color=TEXT_MUTED)),
    margin=dict(l=40, r=20, t=40, b=40),
    hoverlabel=dict(bgcolor=BG_CARD, bordercolor=BORDER, font=dict(color=TEXT_PRIMARY)),
    colorway=CHART_COLORS,
)

# ── HELPERS ───────────────────────────────────────────────────────
def hex_rgba(h, a=0.15):
    h = h.lstrip("#")
    r,g,b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f"rgba({r},{g},{b},{a})"

def kpi_row(metrics):
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            pos = m.get("positive")
            cls = "pos" if pos is True else "neg" if pos is False else ""
            sub = f'<div class="kpi-sub">{m["sub"]}</div>' if m.get("sub") else ""
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">{m['label']}</div>
                <div class="kpi-value {cls}">{m['value']}</div>
                {sub}
            </div>""", unsafe_allow_html=True)

def pie_chart(labels, values, title="Allocazione"):
    fig = go.Figure()
    fig.add_trace(go.Pie(
        labels=labels, values=values, hole=0.52,
        marker=dict(line=dict(color=BG_CARD, width=2)),
        textinfo="label+percent", textfont=dict(size=11),
        hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>",
        sort=True, direction="clockwise",
    ))
    fig.update_layout(**{**PLOTLY_LAYOUT,
        "title": dict(text=title, font=dict(size=12, color=TEXT_PRIMARY), x=0.5, xanchor="center"),
        "showlegend": True, "margin": dict(l=10, r=10, t=50, b=10),
    })
    return fig

def alloc_table(assets, weights):
    df = pd.DataFrame({"Asset": assets, "Peso": weights})\
           .sort_values("Peso", ascending=False).reset_index(drop=True)
    df["Allocazione"] = (df["Peso"] * 100).map(lambda x: f"{x:.2f} %")
    st.table(df[["Asset", "Allocazione"]])

# ── CORE MATH ─────────────────────────────────────────────────────
def get_optimal_weights(mu, sigma, wmin, wmax, rf):
    n = len(mu)
    actual_max = max(wmax, 1.0/n + 0.01)
    def neg_sharpe(w):
        r = np.sum(mu * w)
        v = np.sqrt(np.dot(w.T, np.dot(sigma, w)))
        return -(r - rf) / v if v > 0 else 1e6
    try:
        res = minimize(neg_sharpe, [1/n]*n, bounds=[(wmin, actual_max)]*n,
                       constraints=[{"type":"eq","fun":lambda x: np.sum(x)-1}],
                       method="SLSQP", options={"ftol":1e-9})
        return res.x if res.success else None
    except:
        return None

def get_montecarlo_weights(mu, sigma, wmin, wmax, rf, sims=10_000):
    n = len(mu)
    w = np.random.random((sims, n))
    w /= w.sum(axis=1, keepdims=True)
    mask = (w.max(axis=1) <= wmax+0.01) & (w.min(axis=1) >= wmin-0.01)
    vw = w[mask]
    if len(vw) == 0: return None
    rets = np.dot(vw, mu)
    vols = np.sqrt(np.sum(np.dot(vw, sigma) * vw, axis=1))
    return vw[np.argmax((rets - rf) / vols)]

def portfolio_metrics(w, mu, sigma, rf):
    r = float(np.sum(mu * w))
    v = float(np.sqrt(np.dot(w.T, np.dot(sigma, w))))
    s = (r - rf) / v if v > 0 else 0.0
    return {"return": r, "volatility": v, "sharpe": s}

def prep_data(df, assets, freq):
    valid = [c for c in assets if c in df.columns]
    if not valid: return None, None, None, None
    df = df[valid].resample(freq).last().dropna()
    ret = df.pct_change().dropna()
    if ret.empty: return None, None, None, None
    af = 252 if freq == "D" else 52 if freq == "W" else 12
    mu = ret.mean() * af
    sigma = ret.cov() * af
    return mu, sigma, ret, af

# ── PAGE HEADER ───────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>🎯 Portfolio Optimizer</h1>
    <p>Markowitz Mean-Variance · Simulazione Montecarlo · Portafogli Efficienti</p>
</div>
""", unsafe_allow_html=True)

# ── SIDEBAR ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f'<div class="sb-nav-title">🎯 Portfolio Optimizer</div>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<div class="section-header">📂 Dati Input</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("CSV Prezzi / NAV", type=["csv"],
                                help="CSV con colonna data e una colonna per asset. Sep ; o ,")
    if not uploaded:
        st.info("💡 Usa **Serie Storiche** per generare e scaricare il CSV, poi caricalo qui.")

    st.markdown('<div class="section-header">⚙️ Parametri</div>', unsafe_allow_html=True)
    freq = st.selectbox("Frequenza", ["D","W","M"], index=2,
                        format_func=lambda x: {"D":"Giornaliero","W":"Settimanale","M":"Mensile"}[x])
    rf   = st.number_input("Risk-Free Rate (%)", 0.0, 10.0, 3.0, 0.1) / 100

    st.markdown('<div class="section-header">🔒 Vincoli</div>', unsafe_allow_html=True)
    wmin = st.slider("Peso Minimo", 0.0, 0.2, 0.0, 0.01)
    wmax = st.slider("Peso Massimo", 0.1, 1.0, 0.40, 0.05)

    adj_confirm = st.checkbox("✅ Dati Adjusted Close (Total Return)")
    st.markdown("---")
    run = st.button("🚀  OTTIMIZZA", use_container_width=True)

# ── LOAD DATA ─────────────────────────────────────────────────────
if uploaded is None:
    st.markdown(f"""
    <div style="text-align:center; padding:4rem 2rem; color:{TEXT_MUTED};">
        <div style="font-size:3rem; margin-bottom:1rem;">📂</div>
        <div style="font-size:1rem; font-weight:600; color:{TEXT_PRIMARY};">Carica un CSV nella sidebar per iniziare</div>
        <div style="font-size:0.82rem; margin-top:0.5rem;">
            Usa <b style="color:{BLUE_BRIGHT};">Serie Storiche → Analisi & Grafici</b> per generare il file, oppure carica dati esterni.
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

try:
    uploaded.seek(0)
    try:
        df = pd.read_csv(uploaded, sep=";", decimal=",", thousands=".")
        if df.shape[1] < 2: raise ValueError
    except:
        uploaded.seek(0)
        df = pd.read_csv(uploaded, sep=",", decimal=".")
    df.columns = df.columns.str.strip()
    date_col = next((c for c in df.columns if c.lower() in
                     ["data","date","timestamp","time","datetime"]), None)
    if date_col is None:
        st.error("Colonna data non trovata. Deve chiamarsi 'data', 'date' o 'timestamp'.")
        st.stop()
    df[date_col] = pd.to_datetime(df[date_col], dayfirst=True, errors="coerce")
    df = df.dropna(subset=[date_col]).set_index(date_col).sort_index().select_dtypes(include=[np.number])
    if df.empty:
        st.error("Nessun dato numerico nel CSV.")
        st.stop()
except Exception as e:
    st.error(f"Errore parsing CSV: {e}")
    st.stop()

all_assets = df.columns.tolist()
st.success(f"✅ **{len(all_assets)} asset** · {df.index[0].strftime('%d/%m/%Y')} → {df.index[-1].strftime('%d/%m/%Y')}")

selected = st.multiselect("Seleziona Asset", options=all_assets,
                          default=all_assets[:min(6, len(all_assets))])

if not run: st.stop()

if not adj_confirm:
    st.error("🛑 Conferma l'utilizzo di dati **Adjusted Close** nella sidebar prima di procedere.")
    st.stop()
if not selected:
    st.warning("Seleziona almeno un asset.")
    st.stop()

# ── COMPUTE ───────────────────────────────────────────────────────
with st.spinner("Calcolo ottimizzazione…"):
    mu, sigma, rets, af = prep_data(df, selected, freq)

if mu is None:
    st.error("Impossibile calcolare i rendimenti. Controlla i dati.")
    st.stop()

eq_w = np.array([1.0/len(selected)]*len(selected))

tab_mk, tab_mc = st.tabs(["  📊  Markowitz (SLSQP)  ", "  🎲  Montecarlo  "])

# ── MARKOWITZ ─────────────────────────────────────────────────────
with tab_mk:
    st.markdown('<div class="section-header">Mean-Variance Optimization · SLSQP</div>', unsafe_allow_html=True)
    w = get_optimal_weights(mu, sigma, wmin, wmax, rf) or eq_w
    m = portfolio_metrics(w, mu, sigma, rf)
    kpi_row([
        {"label":"Rendimento Atteso","value":f"{m['return']*100:.2f}%","positive":m['return']>0,"sub":"Annualizzato"},
        {"label":"Volatilità Attesa","value":f"{m['volatility']*100:.2f}%","sub":"Std Dev Ann."},
        {"label":"Sharpe Ratio","value":f"{m['sharpe']:.3f}","positive":m['sharpe']>1,"sub":f"RF={rf*100:.1f}%"},
    ])
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1: alloc_table(selected, w)
    with c2: st.plotly_chart(pie_chart(selected, w, "Markowitz Allocation"), use_container_width=True)

# ── MONTECARLO ────────────────────────────────────────────────────
with tab_mc:
    st.markdown('<div class="section-header">Simulazione Montecarlo · 10,000 Portafogli</div>', unsafe_allow_html=True)
    with st.spinner("Simulazione in corso…"):
        w_mc = get_montecarlo_weights(mu, sigma, wmin, wmax, rf, 10_000) or eq_w
    m_mc = portfolio_metrics(w_mc, mu, sigma, rf)
    kpi_row([
        {"label":"Rendimento Atteso","value":f"{m_mc['return']*100:.2f}%","positive":m_mc['return']>0,"sub":"Best Montecarlo"},
        {"label":"Volatilità Attesa","value":f"{m_mc['volatility']*100:.2f}%","sub":"Std Dev Ann."},
        {"label":"Sharpe Ratio","value":f"{m_mc['sharpe']:.3f}","positive":m_mc['sharpe']>1,"sub":f"RF={rf*100:.1f}%"},
    ])
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1: alloc_table(selected, w_mc)
    with c2: st.plotly_chart(pie_chart(selected, w_mc, "Montecarlo Allocation"), use_container_width=True)
