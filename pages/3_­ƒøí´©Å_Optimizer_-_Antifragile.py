"""
Portfolio Optimizer · Antifragile (CVaR & GMV Shrinkage)
"""

import streamlit as st
import pandas as pd
import numpy as np
from scipy.optimize import minimize
import plotly.graph_objects as go
from sklearn.covariance import LedoitWolf

BG_PRIMARY  = "#0A0F1E"
BG_SECONDARY= "#0F172A"
BG_CARD     = "#1E293B"
NAVY        = "#0F3460"
BLUE_ACCENT = "#1D6FA4"
BLUE_BRIGHT = "#38BDF8"
TEXT_PRIMARY= "#F1F5F9"
TEXT_MUTED  = "#94A3B8"
BORDER      = "#1E3A5F"
GREEN       = "#10B981"
RED         = "#F43F5E"
CHART_COLORS= ["#38BDF8","#10B981","#F59E0B","#F43F5E","#A78BFA","#2DD4BF","#FB923C","#86EFAC"]

PLOTLY_LAYOUT = dict(
    template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=BG_SECONDARY,
    font=dict(color=TEXT_PRIMARY, family="Outfit, sans-serif", size=12),
    xaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickfont=dict(color=TEXT_MUTED)),
    yaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickfont=dict(color=TEXT_MUTED)),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=BORDER, font=dict(color=TEXT_MUTED)),
    margin=dict(l=40, r=20, t=40, b=40),
    hoverlabel=dict(bgcolor=BG_CARD, bordercolor=BORDER, font=dict(color=TEXT_PRIMARY)),
    colorway=CHART_COLORS,
)

def kpi_row(metrics):
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            cls = "pos" if m.get("positive") is True else "neg" if m.get("positive") is False else ""
            sub = f'<div class="kpi-sub">{m["sub"]}</div>' if m.get("sub") else ""
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">{m['label']}</div>
                <div class="kpi-value {cls}">{m['value']}</div>{sub}
            </div>""", unsafe_allow_html=True)

def pie_chart(labels, values, title=""):
    fig = go.Figure()
    fig.add_trace(go.Pie(labels=labels, values=values, hole=0.52,
        marker=dict(line=dict(color=BG_CARD, width=2)),
        textinfo="label+percent", textfont=dict(size=11),
        hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>",
        sort=True, direction="clockwise"))
    fig.update_layout(**{**PLOTLY_LAYOUT,
        "title": dict(text=title, font=dict(size=12, color=TEXT_PRIMARY), x=0.5, xanchor="center"),
        "showlegend": True, "margin": dict(l=10, r=10, t=50, b=10)})
    return fig

def alloc_table(assets, weights):
    df = pd.DataFrame({"Asset": assets, "Peso": weights})\
           .sort_values("Peso", ascending=False).reset_index(drop=True)
    df["Allocazione"] = (df["Peso"] * 100).map(lambda x: f"{x:.2f} %")
    st.table(df[["Asset", "Allocazione"]])

def get_gmv_weights(sigma, wmin, wmax):
    n = len(sigma)
    amax = max(wmax, 1.0/n + 0.01)
    def var(w): return np.dot(w.T, np.dot(sigma, w))
    try:
        res = minimize(var, [1/n]*n, bounds=[(wmin, amax)]*n,
                       constraints=[{"type":"eq","fun":lambda x: np.sum(x)-1}],
                       method="SLSQP", options={"ftol":1e-9})
        return res.x if res.success else None
    except: return None

def get_cvar_weights(ret_matrix, wmin, wmax, alpha=0.05):
    n = ret_matrix.shape[1]
    T = ret_matrix.shape[0]
    amax = max(wmax, 1.0/n + 0.01)
    def obj(p):
        w, g = p[:-1], p[-1]
        return g + np.sum(np.maximum(-np.dot(ret_matrix, w) - g, 0)) / (alpha * T)
    w0 = np.array([1/n]*n)
    g0 = -np.percentile(np.dot(ret_matrix, w0), alpha*100)
    try:
        res = minimize(obj, np.append(w0, g0),
                       bounds=[(wmin, amax)]*n + [(None, None)],
                       constraints=[{"type":"eq","fun":lambda x: np.sum(x[:-1])-1}],
                       method="SLSQP", options={"ftol":1e-7})
        return res.x[:-1] if res.success else None
    except: return None

def portfolio_metrics(w, mu, sigma, rf):
    r = float(np.sum(mu * w))
    v = float(np.sqrt(np.dot(w.T, np.dot(sigma, w))))
    return {"return": r, "volatility": v, "sharpe": (r - rf)/v if v > 0 else 0.0}

def prep_data(df, assets, freq):
    valid = [c for c in assets if c in df.columns]
    if not valid: return None, None, None, None
    df = df[valid].resample(freq).last().dropna()
    ret = df.pct_change().dropna()
    if ret.empty: return None, None, None, None
    af = 252 if freq == "D" else 52 if freq == "W" else 12
    return ret.mean()*af, ret.cov()*af, ret, af

# ── PAGE HEADER ───────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>🛡️ Antifragile Optimizer</h1>
    <p>Min-CVaR (Expected Shortfall 95%) · Global Minimum Variance · Ledoit-Wolf Shrinkage</p>
</div>
""", unsafe_allow_html=True)

# ── SIDEBAR ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f'<div class="sb-nav-title">🛡️ Antifragile</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-header">📂 Dati Input</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("CSV Prezzi / NAV", type=["csv"])
    if not uploaded:
        st.info("💡 Genera il CSV da **Serie Storiche** o carica dati esterni.")

    st.markdown('<div class="section-header">⚙️ Parametri</div>', unsafe_allow_html=True)
    freq = st.selectbox("Frequenza", ["D","W","M"], index=2,
                        format_func=lambda x: {"D":"Giornaliero","W":"Settimanale","M":"Mensile"}[x])
    rf   = st.number_input("Risk-Free Rate (%)", 0.0, 10.0, 3.0, 0.1) / 100
    alpha = st.slider("CVaR Alpha (tail %)", 0.01, 0.10, 0.05, 0.01,
                      help="0.05 = ottimizza sul peggior 5% dei giorni storici")

    st.markdown('<div class="section-header">🔒 Vincoli</div>', unsafe_allow_html=True)
    wmin = st.slider("Peso Minimo", 0.0, 0.2, 0.0, 0.01)
    wmax = st.slider("Peso Massimo", 0.1, 1.0, 0.40, 0.05)
    adj_confirm = st.checkbox("✅ Dati Adjusted Close")
    st.markdown("---")
    run = st.button("🛡️  OTTIMIZZA (CVaR)", use_container_width=True)

if uploaded is None:
    st.markdown(f"""
    <div style="text-align:center; padding:4rem 2rem; color:{TEXT_MUTED};">
        <div style="font-size:3rem; margin-bottom:1rem;">🛡️</div>
        <div style="font-size:1rem; font-weight:600; color:{TEXT_PRIMARY};">Carica un CSV per iniziare</div>
    </div>""", unsafe_allow_html=True)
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
        st.error("Colonna data non trovata.")
        st.stop()
    df[date_col] = pd.to_datetime(df[date_col], dayfirst=True, errors="coerce")
    df = df.dropna(subset=[date_col]).set_index(date_col).sort_index().select_dtypes(include=[np.number])
except Exception as e:
    st.error(f"Errore parsing: {e}")
    st.stop()

all_assets = df.columns.tolist()
st.success(f"✅ **{len(all_assets)} asset** · {df.index[0].strftime('%d/%m/%Y')} → {df.index[-1].strftime('%d/%m/%Y')}")
selected = st.multiselect("Seleziona Asset", options=all_assets, default=all_assets[:min(6, len(all_assets))])

if not run: st.stop()
if not adj_confirm:
    st.error("🛑 Conferma l'utilizzo di dati Adjusted Close nella sidebar.")
    st.stop()
if not selected:
    st.warning("Seleziona almeno un asset.")
    st.stop()

with st.spinner("Calcolo CVaR e GMV Shrinkage (operazione pesante…)"):
    mu, sigma, rets, af = prep_data(df, selected, freq)

if mu is None:
    st.error("Impossibile calcolare i rendimenti.")
    st.stop()

eq_w = np.array([1.0/len(selected)]*len(selected))

try:
    lw = LedoitWolf()
    sigma_shrunk = lw.fit(rets).covariance_ * af
except:
    sigma_shrunk = sigma.values if hasattr(sigma, "values") else sigma

w_cvar = get_cvar_weights(rets.values, wmin, wmax, alpha) if rets is not None else None
if w_cvar is None:
    w_cvar = eq_w
    st.warning("CVaR non convergito → fallback Equal Weight.")

w_gmv = get_gmv_weights(sigma_shrunk, wmin, wmax)
if w_gmv is None:
    w_gmv = eq_w
    st.warning("GMV non convergito → fallback Equal Weight.")

tab_cvar, tab_gmv = st.tabs(["  🎯  Min-CVaR (Tail Risk)  ", "  🛡️  GMV + Shrinkage  "])

with tab_cvar:
    st.markdown(f'<div class="section-header">Ottimizzazione Min-CVaR · Alpha = {alpha*100:.0f}%</div>', unsafe_allow_html=True)
    m_cv = portfolio_metrics(w_cvar, mu.values if hasattr(mu,"values") else mu,
                             sigma.values if hasattr(sigma,"values") else sigma, rf)
    kpi_row([
        {"label":"Rendimento Atteso","value":f"{m_cv['return']*100:.2f}%","positive":m_cv['return']>0,"sub":"Annualizzato"},
        {"label":"Volatilità Attesa","value":f"{m_cv['volatility']*100:.2f}%","sub":"Std Dev Ann."},
        {"label":"Sharpe Ratio","value":f"{m_cv['sharpe']:.3f}","positive":m_cv['sharpe']>1,"sub":f"RF={rf*100:.1f}%"},
    ])
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1: alloc_table(selected, w_cvar)
    with c2: st.plotly_chart(pie_chart(selected, w_cvar, "Allocazione Min-CVaR"), use_container_width=True)
    st.markdown(f"""
    <div style="font-size:0.8rem; color:{TEXT_MUTED}; margin-top:1rem; padding:0.8rem 1rem;
                border-left:3px solid {BLUE_BRIGHT}; background:{BG_CARD}; border-radius:0 10px 10px 0;">
        Questo modello ignora il 95% dei giorni "tranquilli" e ottimizza i pesi esclusivamente
        per minimizzare le perdite nel peggior <b style="color:{BLUE_BRIGHT};">{alpha*100:.0f}%</b>
        dei giorni storici (Tail Risk / Cigni Neri).
    </div>""", unsafe_allow_html=True)

with tab_gmv:
    st.markdown('<div class="section-header">Global Minimum Variance · Ledoit-Wolf Shrinkage</div>', unsafe_allow_html=True)
    m_gmv = portfolio_metrics(w_gmv, mu.values if hasattr(mu,"values") else mu, sigma_shrunk, rf)
    kpi_row([
        {"label":"Rendimento Atteso","value":f"{m_gmv['return']*100:.2f}%","positive":m_gmv['return']>0,"sub":"Annualizzato"},
        {"label":"Volatilità Attesa","value":f"{m_gmv['volatility']*100:.2f}%","sub":"Std Dev Ann. (Minima)"},
        {"label":"Sharpe Ratio","value":f"{m_gmv['sharpe']:.3f}","positive":m_gmv['sharpe']>1,"sub":f"RF={rf*100:.1f}%"},
    ])
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1: alloc_table(selected, w_gmv)
    with c2: st.plotly_chart(pie_chart(selected, w_gmv, "Allocazione GMV Shrinkage"), use_container_width=True)
    st.markdown(f"""
    <div style="font-size:0.8rem; color:{TEXT_MUTED}; margin-top:1rem; padding:0.8rem 1rem;
                border-left:3px solid {GREEN}; background:{BG_CARD}; border-radius:0 10px 10px 0;">
        La matrice di covarianza è <b style="color:{GREEN};">purificata (shrunk)</b> con l'algoritmo
        Ledoit-Wolf per eliminare falsi positivi di decorrelazione causati da rumore statistico.
        Il portafoglio risultante minimizza la varianza indipendentemente dalla direzione del mercato.
    </div>""", unsafe_allow_html=True)
