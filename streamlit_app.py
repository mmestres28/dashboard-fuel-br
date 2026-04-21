import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd

from data.data_loader import (
    load_all_financials, get_current_prices, get_market_caps,
    compute_valuation_multiples, COMPANY_NAMES, COMPANIES, COLORS,
)

st.set_page_config(
    page_title="Dashboard Financeiro | Distribuidoras BR",
    page_icon="⛽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Executive CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Global ── */
html, body, [class*="css"] {
    font-family: 'Arial', 'Helvetica', sans-serif;
}

/* ── Top header bar ── */
.exec-header {
    background: linear-gradient(90deg, #0C1829 0%, #112240 100%);
    border-bottom: 2px solid #2E86AB;
    padding: 18px 28px 14px 28px;
    margin: -1rem -1rem 1.5rem -1rem;
}
.exec-header h1 {
    font-size: 1.55rem;
    font-weight: 700;
    color: #E8EDF4;
    margin: 0 0 4px 0;
    letter-spacing: -0.3px;
}
.exec-header .subtitle {
    font-size: 0.82rem;
    color: #6B90B8;
    letter-spacing: 0.4px;
    text-transform: uppercase;
}

/* ── KPI metric cards ── */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #111F36 0%, #0D1829 100%);
    border-radius: 6px;
    padding: 14px 16px 12px 16px;
    border: 1px solid rgba(46,134,171,0.18);
    border-top: 3px solid #2E86AB;
    min-height: 88px;
}
[data-testid="stMetricValue"] {
    font-size: 1.25rem !important;
    font-weight: 700 !important;
    color: #E8EDF4 !important;
    line-height: 1.2 !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.68rem !important;
    color: #6B90B8 !important;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    font-weight: 500 !important;
}
[data-testid="stMetricDelta"] {
    font-size: 0.78rem !important;
}

/* ── Company name tags ── */
.company-tag {
    display: inline-block;
    padding: 5px 14px;
    border-radius: 4px;
    font-size: 0.88rem;
    font-weight: 600;
    letter-spacing: 0.3px;
    margin-bottom: 10px;
    margin-top: 14px;
}

/* ── Section headers ── */
h2 {
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    color: #C8D8E8 !important;
    border-bottom: 1px solid #1A2D47;
    padding-bottom: 6px;
    letter-spacing: 0.2px;
}
h3 {
    font-size: 0.92rem !important;
    font-weight: 500 !important;
    color: #8FA8C8 !important;
}

/* ── Divider ── */
hr {
    border: none !important;
    border-top: 1px solid #1A2D47 !important;
    margin: 1rem 0 !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #091422 !important;
    border-right: 1px solid #1A2D47;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    border-bottom: none !important;
}

/* ── DataFrames ── */
[data-testid="stDataFrame"] {
    border-radius: 5px;
    border: 1px solid #1A2D47;
}

/* ── Info/warning boxes ── */
[data-testid="stInfo"] {
    background: rgba(46,134,171,0.1) !important;
    border-left: 3px solid #2E86AB !important;
    border-radius: 4px;
    font-size: 0.83rem;
}

/* ── Caption ── */
[data-testid="stCaptionContainer"] p {
    font-size: 0.72rem !important;
    color: #4A6280 !important;
}

/* ── Expander ── */
details summary {
    font-size: 0.85rem;
    color: #6B90B8;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #0C1829; }
::-webkit-scrollbar-thumb { background: #2A3E5A; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="exec-header">
  <h1>⛽ &nbsp; Análise Financeira — Distribuidoras de Combustível</h1>
  <div class="subtitle">Raízen (RAIZ4) &nbsp;·&nbsp; Vibra Energia (VBBR3) &nbsp;·&nbsp; Ultrapar / Ipiranga (UGPA3) &nbsp;·&nbsp; Dados: 2020–2025</div>
</div>
""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
with st.spinner("Carregando dados..."):
    financials = load_all_financials()
    prices = get_current_prices()
    market_caps = get_market_caps(prices)

last = {name: df.iloc[-1] for name, df in financials.items()}

# ── KPI section ───────────────────────────────────────────────────────────────
st.markdown("### Indicadores-Chave — Último Exercício Disponível (2025)")

for name in COMPANY_NAMES:
    color = COLORS[name]
    d = last[name]
    price = prices.get(name)
    mc = market_caps.get(name)

    # Company tag
    st.markdown(
        f'<div class="company-tag" style="background:{color}22;'
        f'border-left:3px solid {color};color:{color}">'
        f'{name} &nbsp;—&nbsp; {COMPANIES[name]["short"]}</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(9)
    ll_val = d["Lucro_Liquido"]
    ll_str = f"R$ {ll_val:,.0f}M" if ll_val >= 0 else f"(R$ {abs(ll_val):,.0f}M)"

    cols[0].metric("Receita Líq.", f"R$ {d['Receita_Liquida']/1000:.1f}B")
    cols[1].metric("EBITDA", f"R$ {d['EBITDA_Ajustado']/1000:.1f}B")
    cols[2].metric("Mg. EBITDA", f"{d['Margem_EBITDA']:.1f}%")
    cols[3].metric("Lucro Líquido", ll_str)
    cols[4].metric("Mg. Líquida", f"{d['Margem_Liquida']:.1f}%")
    cols[5].metric("ROE", f"{d['ROE']:.1f}%")
    cols[6].metric("Dív.Líq/EBITDA", f"{d['DivLiq_EBITDA']:.1f}x")
    cols[7].metric("Cotação", f"R$ {price:.2f}" if price else "—")
    cols[8].metric("Mkt Cap", f"R$ {mc/1_000_000:.1f}B" if mc else "—")
    st.write("")

st.divider()

# ── Comparative table ─────────────────────────────────────────────────────────
st.markdown("### Tabela Comparativa — 2025")

rows = []
for name in COMPANY_NAMES:
    d = last[name]
    ll = d["Lucro_Liquido"]
    rows.append({
        "Empresa": name,
        "Ticker": COMPANIES[name]["short"],
        "Receita (R$MM)": f"{d['Receita_Liquida']:,.0f}",
        "EBITDA (R$MM)": f"{d['EBITDA_Ajustado']:,.0f}",
        "Mg EBITDA": f"{d['Margem_EBITDA']:.1f}%",
        "Lucro Líq. (R$MM)": f"({abs(ll):,.0f})" if ll < 0 else f"{ll:,.0f}",
        "Mg Líquida": f"{d['Margem_Liquida']:.1f}%",
        "ROE": f"{d['ROE']:.1f}%",
        "ROIC": f"{d['ROIC']:.1f}%",
        "Dív.Liq/EBITDA": f"{d['DivLiq_EBITDA']:.1f}x",
        "ICJ": f"{d['ICJ']:.1f}x",
        "FCL (R$MM)": f"{d['FCL']:,.0f}",
    })

st.dataframe(pd.DataFrame(rows).set_index("Empresa"), use_container_width=True)

st.divider()

# ── Multiples ─────────────────────────────────────────────────────────────────
st.markdown("### Múltiplos de Mercado — Cotações Atuais (Yahoo Finance)")

try:
    mult_df = compute_valuation_multiples(financials, prices)
    st.dataframe(mult_df.style.format(na_rep="—", precision=1), use_container_width=True)
    st.caption("EV = Market Cap + Dívida Líquida. Múltiplos calculados com dados financeiros de 2025 e cotação atual.")
except Exception as e:
    st.warning(f"Múltiplos indisponíveis: {e}")

st.divider()

# ── Navigation cards ──────────────────────────────────────────────────────────
st.markdown("### Módulos de Análise")

nav = [
    ("Rentabilidade", "Margens (EBITDA, Líquida, Bruta), ROE, ROA, ROIC e CAGR histórico."),
    ("Caixa & Dividendos", "FCL, FCO vs Capex, Dividend Yield, Payout e conversão de caixa."),
    ("Endividamento", "Alavancagem, ICJ, perfil da dívida, estrutura de capital e WACC."),
    ("Valuation", "Múltiplos históricos, DCF interativo e análise de sensibilidade."),
    ("Performance das Ações", "Candlestick, retorno acumulado, volatilidade, beta, Sharpe e VaR."),
    ("Comparativo Integrado", "Radar chart, ranking por indicador, score ponderado e exportação."),
]

c1, c2, c3 = st.columns(3)
for i, (title, desc) in enumerate(nav):
    col = [c1, c2, c3][i % 3]
    col.info(f"**{title}**\n\n{desc}")

st.divider()
st.caption(
    "Dados financeiros 2020–2025 baseados em relatórios públicos (CVM/DFP/ITR) e releases de resultados. "
    "Dados 2020–2023 são estimativas — atualizar via CVM (rad.cvm.gov.br). "
    "Dados 2024–2025 verificados em fontes públicas (Infomoney, Bloomberg Línea, Seudinherio). "
    "Cotações via Yahoo Finance (RAIZ4.SA · VBBR3.SA · UGPA3.SA)."
)
