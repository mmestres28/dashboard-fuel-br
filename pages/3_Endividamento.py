import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data.data_loader import load_all_financials, COMPANY_NAMES, COLORS
from components.charts import (
    grouped_bars, multi_line, multi_line_threshold,
    donut_capital_structure, _apply,
)
from components.styles import inject_css, page_header

st.set_page_config(page_title="Endividamento | Dashboard", layout="wide")
inject_css()
page_header("Endividamento & Estrutura de Capital", "Alavancagem · ICJ · Perfil da dívida · WACC")

financials = load_all_financials()

with st.sidebar:
    st.header("Filtros")
    all_years = sorted({y for df in financials.values() for y in df["Periodo"].tolist()})
    yr_start, yr_end = st.select_slider("Período", options=all_years,
                                         value=(all_years[0], all_years[-1]))
    selected = st.multiselect("Empresas", COMPANY_NAMES, default=COMPANY_NAMES)

    st.divider()
    st.subheader("Premissas WACC")
    selic = st.number_input("Selic / Rf (% a.a.)", value=10.75, step=0.25) / 100
    erp = st.number_input("Prêmio de Risco Mercado (% a.a.)", value=5.5, step=0.5) / 100
    spread = st.number_input("Spread de Crédito (% a.a.)", value=2.5, step=0.25) / 100
    ir = 0.34

data = {
    name: df[df["Periodo"].between(yr_start, yr_end)]
    for name, df in financials.items() if name in selected
}

# ── Alavancagem ───────────────────────────────────────────────────────────────
st.subheader("Alavancagem — Dívida Líquida / EBITDA")
fig_lev = multi_line_threshold(
    data, "DivLiq_EBITDA",
    "Dívida Líquida / EBITDA (x)", "Vezes (x)",
    thresholds=[
        (2.0, "#2ecc71", "2,0x — Baixo"),
        (3.5, "#e67e22", "3,5x — Alerta"),
        (5.0, "#e74c3c", "5,0x — Alto"),
    ],
)
st.plotly_chart(fig_lev, use_container_width=True)

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(
        multi_line(data, "DivLiq_PL", "Dívida Líquida / Patrimônio Líquido", "Vezes (x)"),
        use_container_width=True,
    )
with col2:
    st.plotly_chart(
        multi_line(data, "ICJ", "ICJ — Cobertura de Juros (EBITDA / Desp. Financeira)", "Vezes (x)"),
        use_container_width=True,
    )

# ── Perfil da Dívida ──────────────────────────────────────────────────────────
st.subheader("Dívida Bruta vs Caixa (R$ MM)")
col3, col4 = st.columns(2)
with col3:
    fig_debt = go.Figure()
    for name, df in data.items():
        fig_debt.add_trace(go.Bar(
            name=f"{name} Dívida Bruta", x=df["Periodo"], y=df["Divida_Bruta"],
            marker_color=COLORS[name], opacity=0.85,
        ))
        fig_debt.add_trace(go.Scatter(
            name=f"{name} Dívida Líquida", x=df["Periodo"], y=df["Divida_Liquida"],
            mode="lines+markers",
            line=dict(color=COLORS[name], dash="dash", width=2),
        ))
    fig_debt.update_layout(barmode="group", title="Dívida Bruta e Líquida",
                           yaxis_title="R$ MM")
    st.plotly_chart(_apply(fig_debt), use_container_width=True)

with col4:
    st.plotly_chart(
        multi_line(data, "Custo_Divida", "Custo Implícito da Dívida (%)", "%", pct=True),
        use_container_width=True,
    )

# ── Patrimônio Líquido ────────────────────────────────────────────────────────
st.plotly_chart(
    multi_line(data, "PL", "Evolução do Patrimônio Líquido (R$ MM)", "R$ MM"),
    use_container_width=True,
)

# ── Estrutura de Capital (Donut) ──────────────────────────────────────────────
st.subheader("Estrutura de Capital — Último Exercício (2024)")
last_data_cap = {}
for name in selected:
    df = financials[name]
    last = df.iloc[-1]
    last_data_cap[name] = {"PL": last["PL"], "Divida_Bruta": last["Divida_Bruta"]}

if last_data_cap:
    st.plotly_chart(donut_capital_structure(last_data_cap), use_container_width=True)

# ── WACC Estimado ─────────────────────────────────────────────────────────────
st.subheader("WACC Estimado")
st.markdown("""
O WACC (Custo Médio Ponderado de Capital) é estimado com as premissas informadas na barra lateral.
Beta calculado aproximado com base em volatilidade histórica vs IBOV — ajuste nas páginas de ações.
""")

wacc_rows = []
for name in selected:
    last = financials[name].iloc[-1]
    total = last["PL"] + last["Divida_Bruta"]
    we = last["PL"] / total
    wd = last["Divida_Bruta"] / total
    beta_est = 0.85  # placeholder — calculado dinamicamente na pág. de ações
    ke = selic + beta_est * erp
    kd = (selic + spread) * (1 - ir)
    wacc_val = we * ke + wd * kd
    wacc_rows.append({
        "Empresa": name,
        "% Capital Próprio": f"{we*100:.1f}%",
        "% Dívida": f"{wd*100:.1f}%",
        "Ke (Custo PL)": f"{ke*100:.2f}%",
        "Kd (Custo Dívida, líq. IR)": f"{kd*100:.2f}%",
        "WACC Estimado": f"{wacc_val*100:.2f}%",
    })

if wacc_rows:
    st.dataframe(pd.DataFrame(wacc_rows).set_index("Empresa"), use_container_width=True)
    st.caption(f"Premissas: Rf={selic*100:.2f}% | ERP={erp*100:.1f}% | Spread={spread*100:.2f}% | IR=34% | Beta≈0,85 (use aba Ações para beta calculado)")

# ── Detailed table ────────────────────────────────────────────────────────────
st.subheader("Tabela de Endividamento")
with st.expander("Ver dados completos"):
    cols_show = ["Periodo", "Divida_Bruta", "Caixa", "Divida_Liquida",
                 "PL", "DivLiq_EBITDA", "DivLiq_PL", "ICJ", "Custo_Divida"]
    for name, df in data.items():
        st.markdown(f"**{name}**")
        st.dataframe(df[cols_show].set_index("Periodo"), use_container_width=True)
