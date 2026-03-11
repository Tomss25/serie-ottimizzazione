# 📐 Quant Platform

Piattaforma di analisi quantitativa multi-modello: estrazione serie storiche + ottimizzazione portafoglio.

## Struttura

```
quant_platform/
├── app.py                              ← Home page (navigazione)
├── requirements.txt
└── pages/
    ├── 1_📊_Serie_Storiche.py          ← Data Engine: Yahoo + Morningstar
    ├── 2_🎯_Optimizer_-_Markowitz.py   ← Markowitz SLSQP + Montecarlo
    ├── 3_🛡️_Optimizer_-_Antifragile.py ← Min-CVaR + GMV Shrinkage
    ├── 4_📉_Optimizer_-_Backtest_GBM.py← Walk-Forward Backtest + GBM
    └── 5_📖_Nota_Metodologica.py       ← Documentazione tecnica
```

## Installazione

```bash
pip install -r requirements.txt
```

## Avvio

```bash
streamlit run app.py
```

## Workflow consigliato

1. **Serie Storiche** → Inserisci i ticker, scarica CSV
2. **Portfolio Optimizer** → Carica il CSV, ottimizza
3. **Backtest** → Carica lo stesso CSV, confronta i modelli
4. **Note Metodologiche** → Documentazione tecnica

## Note

- Usare sempre **Adjusted Close** per i prezzi
- Il CSV in output da Serie Storiche è direttamente compatibile con tutti i moduli Optimizer
- Per i fondi comuni (ISIN), il modulo utilizza Morningstar come fallback automatico
