"""
Nota Metodologica · Quant Platform
"""

import streamlit as st

BG_PRIMARY  = "#0A0F1E"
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

st.markdown("""
<div class="page-header">
    <h1>📖 Nota Metodologica</h1>
    <p>Documentazione tecnica completa · Modelli, Fonti Dati, Ipotesi & Limitazioni</p>
</div>
""", unsafe_allow_html=True)

# ── SECTION 1: DATA ENGINE ────────────────────────────────────────
st.markdown(f'<div class="section-header">1. Asset Historical Data Engine — Serie Storiche</div>', unsafe_allow_html=True)

col_a, col_b = st.columns(2, gap="large")

with col_a:
    st.markdown(f"""
    <div class="method-box">
        <h4>1.1 · Sorgenti Dati</h4>
        <p>
        Il modulo di raccolta dati integra due sorgenti complementari in cascata:<br><br>
        <b style="color:{BLUE_BRIGHT};">Yahoo Finance (yfinance)</b> viene interrogato come fonte primaria per tutti i ticker.
        Supporta indici azionari, ETF quotati, azioni singole, commodity futures, coppie di valuta e criptovalute.
        I dati estratti sono prezzi <i>Adjusted Close</i> — rettificati per dividendi, split e operazioni sul capitale —
        che rappresentano il Total Return dell'investimento.<br><br>
        <b style="color:{GREEN};">Morningstar (mstarpy)</b> è il fallback attivato automaticamente per codici ISIN
        non riconosciuti da Yahoo. Consente di recuperare i NAV storici di fondi comuni di investimento e SICAV
        non negoziati su mercati regolamentati accessibili a Yahoo.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="method-box">
        <h4>1.3 · Alias & Normalizzazione</h4>
        <p>
        Un dizionario di alias traduce automaticamente nomi comuni (es. "SP500", "GOLD", "BTC") nei
        corrispondenti ticker tecnici (es. "^GSPC", "GC=F", "BTC-USD"). Questo riduce l'errore umano
        in fase di inserimento.<br><br>
        Tutti i dati vengono normalizzati a frequenza comune tramite <code>resample().last()</code>,
        che seleziona il prezzo di chiusura dell'ultimo periodo disponibile. I valori mancanti vengono
        propagati in avanti (<i>forward fill</i>) per gestire festività locali e mercati con orari differenti.
        Un <code>dropna()</code> finale elimina le righe con dati incompleti.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col_b:
    st.markdown(f"""
    <div class="method-box">
        <h4>1.2 · Frequenze & Fattori di Annualizzazione</h4>
        <p>
        Il motore supporta tre frequenze di campionamento con i rispettivi fattori di annualizzazione
        per volatilità e rendimenti:<br><br>
        &bull; <b style="color:{BLUE_BRIGHT};">Giornaliero (D)</b> → factor = 252 (giorni di trading convenzionali)<br>
        &bull; <b style="color:{GOLD};">Settimanale (W)</b> → factor = 52<br>
        &bull; <b style="color:{GREEN};">Mensile (ME)</b> → factor = 12<br><br>
        La volatilità annualizzata è calcolata come <code>σ_daily × √factor</code>. Il Max Drawdown
        è il rapporto tra il minimo rolling e il massimo rolling precedente:
        <code>DD = (NAV - cummax(NAV)) / cummax(NAV)</code>.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="method-box">
        <h4>1.4 · Vincolo Critico: Adjusted Close</h4>
        <p>
        L'utilizzo di prezzi "grezzi" (non rettificati) produce una distorsione sistematica
        nella valutazione degli asset con rendimento cedolare o da dividendo. Un ETF obbligazionario
        che stacca cedole mensili mostrerà una performance apparentemente inferiore al suo rendimento reale
        se valutato con prezzi non adjusted.<br><br>
        La piattaforma richiede esplicitamente la conferma dell'utilizzo di dati Adjusted Close
        come presidio contro questa trappola metodologica, particolarmente rilevante per confronti
        <b>azionario vs obbligazionario</b> e per strategie di <b>lungo periodo</b>.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ── SECTION 2: OPTIMIZER ─────────────────────────────────────────
st.markdown(f'<div class="section-header">2. Strategic Portfolio Optimizer — Modelli di Ottimizzazione</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown(f"""
    <div class="method-box">
        <h4>2.1 · Markowitz Mean-Variance (SLSQP)</h4>
        <p>
        Il modello classico di Markowitz (1952) cerca i pesi del portafoglio che massimizzano
        l'<b>Indice di Sharpe</b>: <code>(μ_p − r_f) / σ_p</code>.<br><br>
        L'ottimizzazione viene eseguita con il solutore <b>SLSQP</b> (Sequential Least Squares
        Programming) di SciPy, imponendo:<br>
        &bull; Somma dei pesi = 1 (vincolo di bilancio)<br>
        &bull; Limiti inferiore e superiore per singolo asset (box constraint)<br><br>
        <b style="color:{RED};">Criticità:</b> Il modello è estremamente sensibile agli errori di stima
        di μ (rendimento atteso), che vengono calcolati dalla media storica — un indicatore
        notoriamente instabile. La tendenza a posizioni concentrate in pochi asset
        ("corner solutions") è intrinseca al metodo.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="method-box">
        <h4>2.3 · Global Minimum Variance + Ledoit-Wolf Shrinkage</h4>
        <p>
        Il GMV rimuove completamente la dipendenza dalla stima di μ, ottimizzando
        esclusivamente la varianza del portafoglio: <code>min w'Σw</code>.<br><br>
        La matrice di covarianza Σ viene stimata con l'algoritmo <b>Ledoit-Wolf (2004)</b>,
        che applica uno "shrinkage" verso una matrice target strutturata, riducendo
        il <i>noise</i> statistico dovuto alla finestra di stima finita. Questo è
        particolarmente rilevante con molti asset e pochi dati (<i>small T, large N</i> problem).<br><br>
        Il risultato è il portafoglio con la <b style="color:{GREEN};">minima varianza realizzabile</b>,
        indipendentemente dalla direzione del mercato.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="method-box">
        <h4>2.2 · Simulazione Montecarlo</h4>
        <p>
        Alternativa non analitica alla soluzione SLSQP. Vengono generati <b>N portafogli casuali</b>
        (default: 10.000) con pesi estratti da una distribuzione uniforme e normalizzati.<br><br>
        Per ogni simulazione valida (che rispetta i vincoli box) viene calcolato lo Sharpe Ratio.
        Il portafoglio con Sharpe massimo è restituito come soluzione ottimale.<br><br>
        <b style="color:{GOLD};">Vantaggi:</b> Non richiede la convessità della funzione obiettivo,
        mappa visivamente la frontiera efficiente, è robusto a funzioni discontinue.<br>
        <b style="color:{RED};">Limitazioni:</b> La qualità della soluzione dipende dal numero
        di simulazioni. Con vincoli stringenti e molti asset la densità di campionamento cala
        esponenzialmente (curse of dimensionality).
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="method-box">
        <h4>2.4 · Min-CVaR (Expected Shortfall)</h4>
        <p>
        Il <b>Conditional Value at Risk</b> (o Expected Shortfall) al livello α rappresenta
        la <i>perdita media</i> nei peggiori α% degli scenari storici.<br><br>
        La formulazione di Rockafellar-Uryasev (2000) converte il problema in un programma
        lineare: <code>min γ + (1/αT) Σ max(−r_t'w − γ, 0)</code>,
        dove γ è il VaR implicito e la sommatoria copre tutti gli scenari.<br><br>
        <b style="color:{BLUE_BRIGHT};">A differenza della varianza</b>, il CVaR penalizza
        esclusivamente i rendimenti al di sotto del quantile α, ignorando le fluttuazioni
        "positive". Il risultato è un portafoglio che si comporta meglio durante i
        <b>mercati in crisi, crash e cigni neri</b>.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ── SECTION 3: BACKTEST ───────────────────────────────────────────
st.markdown(f'<div class="section-header">3. Walk-Forward Backtest</div>', unsafe_allow_html=True)

col3, col4 = st.columns(2, gap="large")

with col3:
    st.markdown(f"""
    <div class="method-box">
        <h4>3.1 · Metodologia Walk-Forward</h4>
        <p>
        Il backtest adotta una metodologia <b>walk-forward</b> (rolling out-of-sample) per
        simulare l'applicazione dinamica degli algoritmi di ottimizzazione nel tempo.<br><br>
        Per ogni passo temporale <i>t</i>:<br>
        &bull; La finestra di stima copre i dati da <code>t-W</code> a <code>t-1</code><br>
        &bull; I pesi vengono ricalcolati su questa finestra<br>
        &bull; Il rendimento del periodo <i>t</i> è calcolato con i pesi appena stimati<br><br>
        Questo approccio evita il <b>lookahead bias</b> (utilizzo di informazioni future
        non disponibili al momento della decisione), garantendo una simulazione realistica.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="method-box">
        <h4>3.2 · Metriche di Valutazione</h4>
        <p>
        I quattro modelli (Markowitz, Montecarlo, GMV Shrinkage, Min-CVaR) vengono confrontati
        su quattro dimensioni:<br><br>
        &bull; <b style="color:{BLUE_BRIGHT};">Return Totale:</b> <code>(NAV_finale / 100) − 1</code><br>
        &bull; <b style="color:{RED};">Max Drawdown:</b> picco-a-valle massimo durante il periodo<br>
        &bull; <b style="color:{GOLD};">Volatilità Ann.:</b> std deviazione annualizzata dei ritorni<br>
        &bull; <b style="color:{GREEN};">Sharpe:</b> rendimento per unità di rischio assunto<br><br>
        Le equity line e i grafici di drawdown consentono di identificare visivamente
        la coerenza comportamentale di ciascun modello nei diversi regimi di mercato.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ── SECTION 4: GBM ────────────────────────────────────────────────
st.markdown(f'<div class="section-header">4. Proiezione Stocastica — Geometric Brownian Motion (GBM)</div>', unsafe_allow_html=True)

col5, col6 = st.columns(2, gap="large")

with col5:
    st.markdown(f"""
    <div class="method-box">
        <h4>4.1 · Formulazione GBM</h4>
        <p>
        La proiezione utilizza il processo stocastico di <b>Moto Browniano Geometrico</b>,
        standard nell'industria finanziaria per la modellazione di prezzi:<br><br>
        <code style="display:block; background:{BG_CARD}; padding:0.5rem; border-radius:6px; font-size:0.8rem; color:{BLUE_BRIGHT}; margin:0.5rem 0;">
        S(t+dt) = S(t) · exp[(μ − σ²/2)dt + σ√dt · Z]
        </code><br>
        dove Z ~ N(0,1), μ è il drift annualizzato del portafoglio e σ la volatilità
        annualizzata. Il termine di correzione <code>−σ²/2</code> (Itô correction)
        garantisce che il valore atteso corrisponda all'exponential del drift.<br><br>
        I parametri μ e σ vengono stimati direttamente dai dati storici con i pesi
        dell'allocazione CVaR come portafoglio di riferimento.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col6:
    st.markdown(f"""
    <div class="method-box">
        <h4>4.2 · Interpretazione del Cono di Incertezza</h4>
        <p>
        La simulazione genera N traiettorie indipendenti (default: 1.000–10.000).
        I percentili estratti definiscono il <b>"cono di probabilità"</b>:<br><br>
        &bull; <b style="color:{BLUE_BRIGHT};">P50 (Mediana):</b> scenario con probabilità 50% di essere superato<br>
        &bull; <b style="color:{GOLD};">Banda 25%-75%:</b> intervallo interquartile — il "cuore" della distribuzione<br>
        &bull; <b style="color:{RED};">P05 (Worst Case):</b> perdita superata solo nel 5% degli scenari<br><br>
        <b style="color:{RED};">Limitazioni critiche:</b> Il GBM assume distribuzioni log-normali
        (code gaussiane), assenza di salti, e stazionarietà dei parametri.
        Nella realtà le code delle distribuzioni finanziarie sono più spesse (<i>fat tails</i>),
        il che implica che il P05 tende a sottostimare la gravità degli scenari avversi reali.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ── SECTION 5: DISCLAIMER ─────────────────────────────────────────
st.markdown(f'<div class="section-header">5. Disclaimer & Limitazioni</div>', unsafe_allow_html=True)

st.markdown(f"""
<div style="background:{BG_CARD}; border:1px solid {RED}40; border-left:4px solid {RED};
            border-radius:12px; padding:1.5rem 1.8rem;">
    <p style="color:{TEXT_MUTED}; font-size:0.85rem; line-height:1.8; margin:0;">
    <b style="color:{RED};">⚠️ AVVERTENZA IMPORTANTE:</b> Quant Platform è uno strumento di
    <b style="color:{TEXT_PRIMARY};">analisi quantitativa puramente accademica e dimostrativa</b>.
    Non costituisce, in nessuna forma, consulenza finanziaria, raccomandazione di investimento,
    né sollecitazione all'acquisto o alla vendita di strumenti finanziari.<br><br>
    Tutti i modelli implementati si basano su <b>dati storici</b>. Le performance passate non sono
    garanzia di risultati futuri. I modelli di ottimizzazione sono soggetti a <b>errore di stima</b>,
    <b>overfitting</b> e <b>instabilità dei parametri</b> nel tempo.<br><br>
    Prima di prendere qualsiasi decisione di investimento, si raccomanda di consultare un
    <b>consulente finanziario abilitato</b> e di effettuare una valutazione indipendente
    della propria situazione patrimoniale e degli obiettivi di investimento.
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="margin-top:2rem; padding-top:1rem; border-top:1px solid {BORDER};
            font-size:0.72rem; color:{TEXT_MUTED}; text-align:center;">
    Quant Platform v4.0 · Modelli: Markowitz (1952) · Ledoit-Wolf (2004) · Rockafellar-Uryasev (2000) · Black-Scholes GBM (1973)
</div>
""", unsafe_allow_html=True)
