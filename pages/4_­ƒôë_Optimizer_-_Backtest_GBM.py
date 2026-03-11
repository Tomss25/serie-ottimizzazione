"""
Portfolio Optimizer · Backtest Walk-Forward & Proiezione GBM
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
GOLD        = "#F59E0B"
CHART_COLORS= ["#38BDF8","#10B981","#F59E0B","#F43F5E","#A78BFA","#2DD4BF","#FB923C","#86EFAC"]

PLOTLY_LAYOUT = dict(
    template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=BG_SECONDARY,
    font=dict(color=TEXT_PRIMARY, family="Outfit, sans-serif", size=12),
    xaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickfont=dict(color=TEXT_MUTED), zerolinecolor=BORDER),
    yaxis=dict(gridcolor=BORDER, linecolor=BORDER, tickfont=dict(color=TEXT_MUTED), zerolinecolor=BORDER),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=BORDER, font=dict(color=TEXT_MUTED)),
    margin=dict(l=40, r=20, t=40, b=40),
    hoverlabel=dict(bgcolor=BG_CARD, bordercolor=BORDER, font=dict(color=TEXT_PRIMARY)),
    colorway=CHART_COLORS,
)

def hex_rgba(h, a=0.15):
    h = h.lstrip("#"); r,g,b = int(h[0:2],16),int(h[2:4],16),int(h[4:6],16)
    return f"rgba({r},{g},{b},{a})"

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

def get_optimal_weights(mu, sigma, wmin, wmax, rf):
    n = len(mu); amax = max(wmax, 1.0/n+0.01)
    def neg_sharpe(w):
        r = np.sum(mu*w); v = np.sqrt(np.dot(w.T, np.dot(sigma,w)))
        return -(r-rf)/v if v>0 else 1e6
    try:
        res = minimize(neg_sharpe, [1/n]*n, bounds=[(wmin,amax)]*n,
                       constraints=[{"type":"eq","fun":lambda x:np.sum(x)-1}],
                       method="SLSQP", options={"ftol":1e-9})
        return res.x if res.success else None
    except: return None

def get_montecarlo_weights(mu, sigma, wmin, wmax, rf, sims=2000):
    n = len(mu); w = np.random.random((sims,n)); w /= w.sum(axis=1,keepdims=True)
    mask = (w.max(axis=1)<=wmax+0.01)&(w.min(axis=1)>=wmin-0.01)
    vw = w[mask]
    if len(vw)==0: return None
    rets = np.dot(vw,mu); vols = np.sqrt(np.sum(np.dot(vw,sigma)*vw,axis=1))
    return vw[np.argmax((rets-rf)/vols)]

def get_gmv_weights(sigma, wmin, wmax):
    n = len(sigma); amax = max(wmax,1.0/n+0.01)
    def var(w): return np.dot(w.T,np.dot(sigma,w))
    try:
        res = minimize(var, [1/n]*n, bounds=[(wmin,amax)]*n,
                       constraints=[{"type":"eq","fun":lambda x:np.sum(x)-1}],
                       method="SLSQP", options={"ftol":1e-9})
        return res.x if res.success else None
    except: return None

def get_cvar_weights(ret_matrix, wmin, wmax, alpha=0.05):
    n = ret_matrix.shape[1]; T = ret_matrix.shape[0]; amax = max(wmax,1.0/n+0.01)
    def obj(p):
        w,g = p[:-1],p[-1]
        return g + np.sum(np.maximum(-np.dot(ret_matrix,w)-g,0))/(alpha*T)
    w0 = np.array([1/n]*n); g0 = -np.percentile(np.dot(ret_matrix,w0),alpha*100)
    try:
        res = minimize(obj, np.append(w0,g0),
                       bounds=[(wmin,amax)]*n+[(None,None)],
                       constraints=[{"type":"eq","fun":lambda x:np.sum(x[:-1])-1}],
                       method="SLSQP", options={"ftol":1e-7})
        return res.x[:-1] if res.success else None
    except: return None

def compute_nav(ret_df, base=100.0):
    return (1+ret_df).cumprod()*base

def max_drawdown(nav_series):
    return float(((nav_series - nav_series.cummax()) / nav_series.cummax()).min())

def prep_data(df, assets, freq):
    valid = [c for c in assets if c in df.columns]
    if not valid: return None,None,None,None
    df = df[valid].resample(freq).last().dropna()
    ret = df.pct_change().dropna()
    if ret.empty: return None,None,None,None
    af = 252 if freq=="D" else 52 if freq=="W" else 12
    return ret.mean()*af, ret.cov()*af, ret, af

# ── PAGE HEADER ───────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>📉 Backtest & Proiezione GBM</h1>
    <p>Walk-Forward Backtest · 4 Modelli a Confronto · Simulazione Stocastica GBM</p>
</div>
""", unsafe_allow_html=True)

# ── SIDEBAR ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f'<div class="sb-nav-title">📉 Backtest & GBM</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-header">📂 Dati Input</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("CSV Prezzi / NAV", type=["csv"])
    if not uploaded:
        st.info("💡 Genera il CSV da **Serie Storiche** o carica dati esterni.")

    st.markdown('<div class="section-header">⚙️ Parametri</div>', unsafe_allow_html=True)
    lookback = st.slider("Rolling Window (Anni)", 1, 10, 3)
    freq = st.selectbox("Frequenza", ["D","W","M"], index=2,
                        format_func=lambda x: {"D":"Giornaliero","W":"Settimanale","M":"Mensile"}[x])
    rf   = st.number_input("Risk-Free Rate (%)", 0.0, 10.0, 3.0, 0.1) / 100

    st.markdown('<div class="section-header">🔒 Vincoli</div>', unsafe_allow_html=True)
    wmin = st.slider("Peso Minimo", 0.0, 0.2, 0.0, 0.01)
    wmax = st.slider("Peso Massimo", 0.1, 1.0, 0.40, 0.05)
    adj_confirm = st.checkbox("✅ Dati Adjusted Close")
    st.markdown("---")
    run = st.button("🚀  ESEGUI BACKTEST", use_container_width=True)

if uploaded is None:
    st.markdown(f"""
    <div style="text-align:center; padding:4rem 2rem; color:{TEXT_MUTED};">
        <div style="font-size:3rem; margin-bottom:1rem;">📉</div>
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
    st.error(f"Errore parsing: {e}"); st.stop()

all_assets = df.columns.tolist()
st.success(f"✅ **{len(all_assets)} asset** · {df.index[0].strftime('%d/%m/%Y')} → {df.index[-1].strftime('%d/%m/%Y')}")
selected = st.multiselect("Seleziona Asset", options=all_assets, default=all_assets[:min(6, len(all_assets))])

if not run: st.stop()
if not adj_confirm:
    st.error("🛑 Conferma l'utilizzo di dati Adjusted Close."); st.stop()
if not selected:
    st.warning("Seleziona almeno un asset."); st.stop()

with st.spinner("Preparazione dati…"):
    mu, sigma, rets, af = prep_data(df, selected, freq)

if mu is None:
    st.error("Impossibile calcolare i rendimenti."); st.stop()

eq_w = np.array([1.0/len(selected)]*len(selected))
tab_bt, tab_gbm = st.tabs(["  📉  Walk-Forward Backtest  ", "  🔮  Proiezione GBM  "])

# ── BACKTEST ──────────────────────────────────────────────────────
with tab_bt:
    st.markdown('<div class="section-header">Walk-Forward Backtest · 4 Modelli Comparati</div>', unsafe_allow_html=True)
    window = int(lookback * af)

    if len(rets) <= window:
        st.error(f"Dati insufficienti. Richiesti {window} periodi, disponibili {len(rets)}. Abbassa il rolling window.")
    else:
        ret_mk, ret_mc, ret_gmv, ret_cv = [], [], [], []
        dates = []
        w_mk = w_mc = w_gmv = w_cv = eq_w.copy()
        prog = st.progress(0, text="Backtest walk-forward in corso…")
        n_steps = len(rets) - window

        for i in range(window, len(rets)):
            if i % 10 == 0:
                prog.progress(min((i-window)/n_steps, 1.0),
                              text=f"Step {i-window}/{n_steps} — ribilanciamento dinamico…")
            win = rets.iloc[i-window:i]
            if win.std().sum() > 0:
                mu_w = win.mean()*af; sig_w = win.cov()*af
                w_new = get_optimal_weights(mu_w, sig_w, wmin, wmax, rf)
                if w_new is not None: w_mk = w_new
                w_new = get_montecarlo_weights(mu_w, sig_w, wmin, wmax, rf, 2000)
                if w_new is not None: w_mc = w_new
                try:
                    lw = LedoitWolf(); ss = lw.fit(win).covariance_*af
                    w_new = get_gmv_weights(ss, wmin, wmax)
                    if w_new is not None: w_gmv = w_new
                except: pass
                w_new = get_cvar_weights(win.values, wmin, wmax, 0.05)
                if w_new is not None: w_cv = w_new
            nr = rets.iloc[i].values
            ret_mk.append(np.sum(w_mk*nr)); ret_mc.append(np.sum(w_mc*nr))
            ret_gmv.append(np.sum(w_gmv*nr)); ret_cv.append(np.sum(w_cv*nr))
            dates.append(rets.index[i])
        prog.empty()

        df_wf = pd.DataFrame({
            "Markowitz": ret_mk, "Montecarlo": ret_mc,
            "GMV Shrinkage": ret_gmv, "Min CVaR": ret_cv
        }, index=dates)
        nav = compute_nav(df_wf)

        # Equity line
        fig_eq = go.Figure(layout=go.Layout(**{**PLOTLY_LAYOUT,
            "title": dict(text="Equity Line Comparativa (Base 100)", font=dict(size=13), x=0)}))
        for i, col in enumerate(nav.columns):
            fig_eq.add_trace(go.Scatter(x=nav.index, y=nav[col], name=col,
                mode="lines", line=dict(width=2),
                hovertemplate=f"<b>{col}</b><br>%{{x|%b %Y}}<br>%{{y:.2f}}<extra></extra>"))
        fig_eq.update_layout(hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))

        # Drawdown
        fig_dd = go.Figure(layout=go.Layout(**{**PLOTLY_LAYOUT,
            "title": dict(text="Drawdown Analysis (%)", font=dict(size=13), x=0)}))
        for i, col in enumerate(nav.columns):
            dd = (nav[col] - nav[col].cummax()) / nav[col].cummax() * 100
            c  = CHART_COLORS[i % len(CHART_COLORS)]
            fig_dd.add_trace(go.Scatter(x=dd.index, y=dd.values, name=col,
                mode="lines", line=dict(color=c, width=1.5),
                fill="tozeroy", fillcolor=hex_rgba(c, 0.1)))
        fig_dd.update_layout(hovermode="x unified",
            yaxis=dict(**PLOTLY_LAYOUT["yaxis"], title="Drawdown (%)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))

        col_e, col_d = st.columns(2, gap="large")
        with col_e: st.plotly_chart(fig_eq, use_container_width=True)
        with col_d: st.plotly_chart(fig_dd, use_container_width=True)

        # Summary table
        st.markdown('<div class="section-header">Tabella Comparativa</div>', unsafe_allow_html=True)
        rows = []
        for col in df_wf.columns:
            tot = nav[col].iloc[-1]/100 - 1
            dd  = max_drawdown(nav[col])
            vol = df_wf[col].std() * np.sqrt(af)
            sh  = (tot - rf)/vol if vol>0 else 0
            rows.append({"Modello": col, "Return Totale": f"{tot*100:.2f}%",
                         "Max Drawdown": f"{dd*100:.2f}%",
                         "Volatilità Ann.": f"{vol*100:.2f}%",
                         "Sharpe (periodo)": f"{sh:.2f}"})
        st.table(pd.DataFrame(rows).set_index("Modello"))

# ── GBM PROJECTION ────────────────────────────────────────────────
with tab_gbm:
    st.markdown('<div class="section-header">Simulazione Stocastica · Geometric Brownian Motion</div>', unsafe_allow_html=True)

    col_p1, col_p2 = st.columns(2)
    with col_p1:
        anni = st.slider("Anni di Proiezione", 1, 10, 5, key="anni_gbm")
    with col_p2:
        n_sim = st.selectbox("Scenari Paralleli", [1000, 5000, 10_000], index=0, key="nsim_gbm")

    # Use CVaR weights if possible, else equal weight
    try:
        lw2 = LedoitWolf(); sig_proj = lw2.fit(rets).covariance_*af
    except:
        sig_proj = sigma.values if hasattr(sigma,"values") else sigma

    w_proj = get_cvar_weights(rets.values, wmin, wmax, 0.05) if rets is not None else eq_w
    if w_proj is None: w_proj = eq_w
    mu_arr  = mu.values if hasattr(mu,"values") else np.array(mu)
    p_mu  = float(np.sum(mu_arr * w_proj))
    p_vol = float(np.sqrt(np.dot(w_proj.T, np.dot(sig_proj, w_proj))))

    with st.spinner("Simulazione traiettorie GBM…"):
        giorni = 252 * anni
        dt     = 1/252
        sim    = np.zeros((giorni+1, n_sim))
        sim[0] = 100.0
        Z      = np.random.standard_normal((giorni, n_sim))
        drift  = (p_mu - 0.5*p_vol**2)*dt
        shock  = p_vol*np.sqrt(dt)*Z
        sim[1:]= np.exp(drift+shock)
        sim    = np.cumprod(sim, axis=0)
        pct    = np.percentile(sim, [5,25,50,75,95], axis=1)

    last_dt  = rets.index[-1] if rets is not None else pd.Timestamp.today()
    fut_dates= pd.date_range(start=last_dt, periods=giorni+1, freq="B")

    fig_gbm = go.Figure(layout=go.Layout(**{**PLOTLY_LAYOUT,
        "title": dict(text=f"Cono di Incertezza GBM — {anni} anni (Pesi CVaR)", font=dict(size=13), x=0)}))

    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[4], mode="lines", line=dict(width=0), showlegend=False))
    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[0], mode="lines", line=dict(width=0),
        fill="tonexty", fillcolor=hex_rgba(BLUE_BRIGHT, 0.10), name="Banda 5%-95%"))
    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[3], mode="lines", line=dict(width=0), showlegend=False))
    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[1], mode="lines", line=dict(width=0),
        fill="tonexty", fillcolor=hex_rgba(BLUE_BRIGHT, 0.20), name="Banda 25%-75%"))
    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[2], mode="lines",
        line=dict(color=BLUE_BRIGHT, width=2.5), name="Mediana (P50)"))
    fig_gbm.add_trace(go.Scatter(x=fut_dates, y=pct[0], mode="lines",
        line=dict(color=RED, width=1.5, dash="dot"), name="Worst Case (P05)"))
    fig_gbm.update_layout(hovermode="x unified",
        yaxis=dict(**PLOTLY_LAYOUT["yaxis"], title="Capitale (Base 100)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig_gbm, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    kpi_row([
        {"label":"Mediana P50","value":f"{pct[2][-1]:.1f}","positive":pct[2][-1]>100,"sub":"Scenario più probabile"},
        {"label":"Worst Case P05","value":f"{pct[0][-1]:.1f}","positive":pct[0][-1]>100,"sub":"Mercati ostili"},
        {"label":"Best Case P95","value":f"{pct[4][-1]:.1f}","positive":True,"sub":"Scenario ottimistico"},
    ])
    st.markdown("<br>", unsafe_allow_html=True)
    df_sc = pd.DataFrame({
        "Scenario": ["Worst Case (P05)", "Mediana (P50)", "Best Case (P95)"],
        "Capitale Finale": [f"{pct[0][-1]:.1f}", f"{pct[2][-1]:.1f}", f"{pct[4][-1]:.1f}"],
        "Rendimento Cumulato": [f"{(pct[0][-1]/100-1)*100:.2f}%",
                                 f"{(pct[2][-1]/100-1)*100:.2f}%",
                                 f"{(pct[4][-1]/100-1)*100:.2f}%"],
    })
    st.table(df_sc.set_index("Scenario"))
