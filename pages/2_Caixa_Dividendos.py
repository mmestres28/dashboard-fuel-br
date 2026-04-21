import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data.data_loader import (
    load_all_financials, get_current_prices, COMPANY_NAMES, COMPANIES, COLORS,
)
from components.charts import grouped_bars, multi_line, _apply
from components.styles import inject_css, page_header

st.set_page_config(page_title="Caixa & Dividendos | Dashboard", layout="wide")
inject_css()
page_header("Geração de Caixa & Retorno ao Acionista", "FCL · FCO vs Capex · Dividendos · Payout")

financials = load_all_financials()
prices = get_current_prices()

with st.sidebar:
    st.header("Filtros")
    all_years = sorted({y for df in financials.values() for y in df["Periodo"].tolist()})
    yr_start, yr_end = st.select_slider("Período", options=all_years,
                                         value=(all_years[0], all_years[-1]))
    selected = st.multiselect("Empresas", COMPANY_NAMES, default=COMPANY_NAMES)

data = {
    name: df[df["Periodo"].between(yr_start, yr_end)]
    for name, df in financials.items() if name in selected
}

# ── FCO vs Capex ─────────────────────────────────────────────────────────────
st.subheader("FCO vs Capex (R$ MM)")
col1, col2 = st.columns(2)

with col1:
    fig = go.Figure()
    for name, df in data.items():
        fig.add_trace(go.Bar(name=f"{name} FCO", x=df["Periodo"], y=df["FCO"],
                             marker_color=COLORS[name], opacity=0.9))
        fig.add_trace(go.Bar(name=f"{name} Capex", x=df["Periodo"], y=-df["Capex"],
                             marker_color=COLORS[name], opacity=0.4,
                             marker_pattern_shape="x"))
    fig.update_layout(barmode="group", title="FCO vs Capex (negativo)",
                      yaxis_title="R$ MM")
    st.plotly_chart(_apply(fig), use_container_width=True)

with col2:
    st.plotly_chart(
        multi_line(data, "FCL", "Fluxo de Caixa Livre — FCL (R$ MM)", "R$ MM"),
        use_container_width=True,
    )

# ── Conversão de Caixa ────────────────────────────────────────────────────────
col3, col4 = st.columns(2)
with col3:
    st.plotly_chart(
        grouped_bars(data, "Conversao_Caixa",
                     "Conversão de Caixa — FCO / EBITDA (%)", "%", pct=True),
        use_container_width=True,
    )
with col4:
    st.plotly_chart(
        grouped_bars(data, "FCL_Margin",
                     "Margem FCL — FCL / Receita (%)", "%", pct=True),
        use_container_width=True,
    )

# ── Dividendos ────────────────────────────────────────────────────────────────
st.subheader("Dividendos & Retorno ao Acionista")
col5, col6 = st.columns(2)

with col5:
    st.plotly_chart(
        grouped_bars(data, "Dividendos_Pagos",
                     "Total Dividendos + JCP Pagos (R$ MM)", "R$ MM"),
        use_container_width=True,
    )

with col6:
    st.plotly_chart(
        grouped_bars(data, "Payout", "Payout Ratio (%)", "%", pct=True),
        use_container_width=True,
    )

# ── Dividend Yield com preço atual ────────────────────────────────────────────
st.subheader("Dividend Yield Implícito (Dividendos 2024 / Preço Atual)")
dy_rows = []
for name in selected:
    df = data.get(name)
    if df is None or df.empty:
        continue
    last = df.iloc[-1]
    price = prices.get(name)
    shares = COMPANIES[name]["shares_mm"]
    dpa = last["Dividendos_Pagos"] / shares * 1000  # R$ por ação
    dy = dpa / price * 100 if price else None
    dy_rows.append({
        "Empresa": name,
        "Ticker": COMPANIES[name]["short"],
        "Dividendos Pagos (R$MM)": f"{last['Dividendos_Pagos']:,.0f}",
        "DPA (R$/ação)": f"{dpa:.2f}" if dpa else "N/D",
        "Preço Atual (R$)": f"{price:.2f}" if price else "N/D",
        "DY Implícito": f"{dy:.1f}%" if dy else "N/D",
        "Payout": f"{last['Payout']:.0f}%",
        "FCL (R$MM)": f"{last['FCL']:,.0f}",
    })

if dy_rows:
    st.dataframe(pd.DataFrame(dy_rows).set_index("Empresa"), use_container_width=True)

# ── Detailed table ────────────────────────────────────────────────────────────
st.subheader("Tabela Detalhada de Fluxo de Caixa")
with st.expander("Ver dados completos"):
    cols_show = ["Periodo", "FCO", "Capex", "FCL", "Dividendos_Pagos",
                 "Payout", "Conversao_Caixa", "FCL_Margin"]
    for name, df in data.items():
        st.markdown(f"**{name}**")
        st.dataframe(df[cols_show].set_index("Periodo"), use_container_width=True)
