import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import numpy as np
from data.data_loader import (
    load_stock_data, load_ibov_data, COMPANY_NAMES, COLORS, COMPANIES,
)
from components.charts import (
    candlestick_chart, normalized_returns, correlation_heatmap, _apply,
)
from components.metrics import (
    annualized_volatility, beta, sharpe, max_drawdown, var_historical, period_return,
)
from components.styles import inject_css, page_header
import plotly.graph_objects as go

st.set_page_config(page_title="Performance das Ações | Dashboard", layout="wide")
inject_css()
page_header("Performance das Ações", "Preços · Retornos · Volatilidade · Beta · VaR · Correlação")

with st.sidebar:
    st.header("Filtros")
    period_map = {"6 meses": "6mo", "1 ano": "1y", "2 anos": "2y", "5 anos": "5y"}
    period_label = st.selectbox("Período", list(period_map.keys()), index=2)
    period = period_map[period_label]
    selected = st.multiselect("Empresas", COMPANY_NAMES, default=COMPANY_NAMES)
    show_ibov = st.checkbox("Incluir IBOV na comparação", value=True)
    candle_company = st.selectbox("Empresa para Candlestick", selected if selected else COMPANY_NAMES)

with st.spinner("Carregando dados de mercado..."):
    stock_data = load_stock_data(period)
    ibov = load_ibov_data(period) if show_ibov else pd.DataFrame()

stock_sel = {n: stock_data[n] for n in selected if not stock_data.get(n, pd.DataFrame()).empty}

if not stock_sel:
    st.warning("Nenhum dado de preço disponível. Verifique a conexão com o Yahoo Finance.")
    st.stop()

# ── Candlestick ───────────────────────────────────────────────────────────────
st.subheader(f"Candlestick — {candle_company} ({COMPANIES[candle_company]['short']})")
candle_df = stock_data.get(candle_company, pd.DataFrame())
if not candle_df.empty:
    st.plotly_chart(candlestick_chart(candle_df, candle_company), use_container_width=True)
else:
    st.info(f"Dados indisponíveis para {candle_company}.")

# ── Retorno acumulado ─────────────────────────────────────────────────────────
st.subheader("Retorno Acumulado (Base 100)")
st.plotly_chart(
    normalized_returns(stock_sel, ibov if show_ibov else None),
    use_container_width=True,
)

# ── Tabela de retornos por período ────────────────────────────────────────────
st.subheader("Retornos por Período")
ret_rows = []
for name, df in stock_sel.items():
    prices = df["Close"]
    ret_rows.append({
        "Empresa": name,
        "Ticker": COMPANIES[name]["short"],
        "1 Mês": f"{period_return(prices, 30):+.1f}%" if period_return(prices, 30) else "N/D",
        "3 Meses": f"{period_return(prices, 90):+.1f}%" if period_return(prices, 90) else "N/D",
        "6 Meses": f"{period_return(prices, 180):+.1f}%" if period_return(prices, 180) else "N/D",
        "1 Ano": f"{period_return(prices, 365):+.1f}%" if period_return(prices, 365) else "N/D",
        "2 Anos": f"{period_return(prices, 730):+.1f}%" if period_return(prices, 730) else "N/D",
    })
if ret_rows:
    st.dataframe(pd.DataFrame(ret_rows).set_index("Empresa"), use_container_width=True)

# ── Métricas de risco ─────────────────────────────────────────────────────────
st.subheader("Métricas de Risco e Retorno")
ibov_prices = ibov["Close"] if not ibov.empty else None

risk_rows = []
for name, df in stock_sel.items():
    prices = df["Close"]
    b = beta(prices, ibov_prices) if ibov_prices is not None else None
    risk_rows.append({
        "Empresa": name,
        "Ticker": COMPANIES[name]["short"],
        "Volatilidade Anual": f"{annualized_volatility(prices):.1f}%" if annualized_volatility(prices) else "N/D",
        "Beta vs IBOV": f"{b:.2f}" if b else "N/D",
        "Sharpe Ratio": f"{sharpe(prices):.2f}" if sharpe(prices) else "N/D",
        "Max Drawdown": f"{max_drawdown(prices):.1f}%" if max_drawdown(prices) else "N/D",
        "VaR 95% (1 dia)": f"{var_historical(prices):.2f}%" if var_historical(prices) else "N/D",
    })

if risk_rows:
    st.dataframe(pd.DataFrame(risk_rows).set_index("Empresa"), use_container_width=True)
    st.caption("Sharpe calculado com Rf = Selic ~10,75% a.a. | VaR histórico 95% (1 dia)")

# ── Rolling volatility ────────────────────────────────────────────────────────
st.subheader("Volatilidade Histórica — Rolling 30 dias (anualizada)")
fig_vol = go.Figure()
for name, df in stock_sel.items():
    log_ret = np.log(df["Close"] / df["Close"].shift(1))
    rolling_vol = log_ret.rolling(30).std() * np.sqrt(252) * 100
    fig_vol.add_trace(go.Scatter(
        x=df.index, y=rolling_vol, name=name,
        line=dict(color=COLORS[name], width=2),
    ))
fig_vol.update_layout(title="Volatilidade Rolling 30d (% a.a.)", yaxis_title="% a.a.")
st.plotly_chart(_apply(fig_vol), use_container_width=True)

# ── Correlation heatmap ───────────────────────────────────────────────────────
st.subheader("Correlação — Retornos Diários")
combined_prices = {}
for name, df in stock_sel.items():
    combined_prices[name] = df["Close"]
if show_ibov and not ibov.empty:
    combined_prices["IBOV"] = ibov["Close"]

if len(combined_prices) >= 2:
    price_df = pd.DataFrame(combined_prices).dropna()
    ret_df = price_df.pct_change().dropna()
    corr = ret_df.corr()
    st.plotly_chart(correlation_heatmap(corr), use_container_width=True)

# ── Volume médio ──────────────────────────────────────────────────────────────
st.subheader("Volume Médio Diário (Negociado)")
vol_rows = []
for name, df in stock_sel.items():
    if "Volume" in df.columns:
        vol_rows.append({
            "Empresa": name,
            "Volume Médio (30d)": f"{df['Volume'].tail(30).mean():,.0f}",
            "Volume Médio (90d)": f"{df['Volume'].tail(90).mean():,.0f}",
            "Volume Médio (Período)": f"{df['Volume'].mean():,.0f}",
        })
if vol_rows:
    st.dataframe(pd.DataFrame(vol_rows).set_index("Empresa"), use_container_width=True)
