import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from data.data_loader import (
    load_all_financials, get_current_prices,
    compute_valuation_multiples, COMPANY_NAMES, COLORS,
)
from components.charts import radar_chart, grouped_bars, _apply
from components.metrics import normalize_0_100
from components.styles import inject_css, page_header

st.set_page_config(page_title="Comparativo Integrado | Dashboard", layout="wide")
inject_css()
page_header("Análise Comparativa Integrada", "Radar chart · Ranking · Score ponderado · Exportação")

financials = load_all_financials()
prices = get_current_prices()

with st.sidebar:
    st.header("Score Ponderado")
    st.markdown("Ajuste os pesos por categoria (soma = 100%)")
    w_rent = st.slider("Rentabilidade", 0, 50, 20)
    w_caixa = st.slider("Geração de Caixa", 0, 50, 20)
    w_retorno = st.slider("Retorno ao Capital", 0, 50, 15)
    w_debt = st.slider("Endividamento (menor = melhor)", 0, 50, 20)
    w_val = st.slider("Valuation (menor múltiplo = melhor)", 0, 50, 15)
    w_dy = st.slider("Dividendos", 0, 50, 10)
    total_w = w_rent + w_caixa + w_retorno + w_debt + w_val + w_dy
    if total_w != 100:
        st.warning(f"Soma dos pesos: {total_w}% (ideal = 100%)")

last = {name: df.iloc[-1] for name, df in financials.items()}

# ── Raw metric values for all companies ──────────────────────────────────────
try:
    mult = compute_valuation_multiples(financials, prices)
    ev_ebitda_vals = [mult.loc[n, "EV/EBITDA"] if n in mult.index else np.nan
                      for n in COMPANY_NAMES]
    fcl_yield_vals = [mult.loc[n, "FCL Yield (%)"] if n in mult.index else np.nan
                      for n in COMPANY_NAMES]
    dy_vals = [mult.loc[n, "DY Implícito (%)"] if n in mult.index else np.nan
               for n in COMPANY_NAMES]
except Exception:
    ev_ebitda_vals = [np.nan] * 3
    fcl_yield_vals = [np.nan] * 3
    dy_vals = [np.nan] * 3

mg_ebitda = [last[n]["Margem_EBITDA"] for n in COMPANY_NAMES]
roe_vals = [last[n]["ROE"] for n in COMPANY_NAMES]
roic_vals = [last[n]["ROIC"] for n in COMPANY_NAMES]
fcl_vals = [last[n]["FCL"] for n in COMPANY_NAMES]
conv_caixa = [last[n]["Conversao_Caixa"] for n in COMPANY_NAMES]
div_ebitda = [last[n]["DivLiq_EBITDA"] for n in COMPANY_NAMES]

# Normalize to 0-100
n_mg_ebitda = normalize_0_100(mg_ebitda, higher_is_better=True)
n_roe = normalize_0_100(roe_vals, higher_is_better=True)
n_roic = normalize_0_100(roic_vals, higher_is_better=True)
n_fcl = normalize_0_100(fcl_vals, higher_is_better=True)
n_conv = normalize_0_100(conv_caixa, higher_is_better=True)
n_div_debt = normalize_0_100(div_ebitda, higher_is_better=False)  # lower = better
n_ev_ebitda = normalize_0_100(
    [v if not np.isnan(v) else 0 for v in ev_ebitda_vals], higher_is_better=False
)
n_fcl_yield = normalize_0_100(
    [v if not np.isnan(v) else 0 for v in fcl_yield_vals], higher_is_better=True
)
n_dy = normalize_0_100(
    [v if not np.isnan(v) else 0 for v in dy_vals], higher_is_better=True
)

# ── Radar chart ───────────────────────────────────────────────────────────────
st.subheader("Radar Chart — Comparação Multi-Dimensional")

categories = [
    "Mg EBITDA", "ROE", "ROIC",
    "FCL", "Conv. Caixa",
    "Endividamento", "Valuation", "DY",
]

companies_scores = {}
for i, name in enumerate(COMPANY_NAMES):
    companies_scores[name] = [
        n_mg_ebitda[i], n_roe[i], n_roic[i],
        n_fcl[i], n_conv[i],
        n_div_debt[i], n_ev_ebitda[i], n_dy[i],
    ]

st.plotly_chart(
    radar_chart(companies_scores, categories, "Perfil Comparativo (0=pior, 100=melhor)"),
    use_container_width=True,
)
st.caption("Scores normalizados 0–100 dentro do grupo de 3 empresas. Não representam valor absoluto.")

# ── Ranking por indicador ─────────────────────────────────────────────────────
st.subheader("Ranking por Indicador")

ranking_data = {
    "Margem EBITDA (%)": [(n, last[n]["Margem_EBITDA"]) for n in COMPANY_NAMES],
    "Margem Líquida (%)": [(n, last[n]["Margem_Liquida"]) for n in COMPANY_NAMES],
    "ROE (%)": [(n, last[n]["ROE"]) for n in COMPANY_NAMES],
    "ROIC (%)": [(n, last[n]["ROIC"]) for n in COMPANY_NAMES],
    "FCL (R$MM)": [(n, last[n]["FCL"]) for n in COMPANY_NAMES],
    "Conversão Caixa (%)": [(n, last[n]["Conversao_Caixa"]) for n in COMPANY_NAMES],
    "Dív.Líq/EBITDA (menor=melhor)": [(n, last[n]["DivLiq_EBITDA"]) for n in COMPANY_NAMES],
    "ICJ (maior=melhor)": [(n, last[n]["ICJ"]) for n in COMPANY_NAMES],
}

ranking_rows = []
for metric, pairs in ranking_data.items():
    reverse = "menor" not in metric.lower()
    ranked = sorted(pairs, key=lambda x: x[1], reverse=reverse)
    medals = ["1", "2", "3"]
    ranking_rows.append({
        "Indicador": metric,
        **{f"{medal}°": f"{name} ({val:.1f})" for medal, (name, val) in zip(medals, ranked)},
    })

st.dataframe(pd.DataFrame(ranking_rows).set_index("Indicador"), use_container_width=True)

# ── Score Ponderado ───────────────────────────────────────────────────────────
st.subheader("Score Ponderado Customizável")

if total_w > 0:
    scores = {}
    for i, name in enumerate(COMPANY_NAMES):
        # Average normalized score per category
        s_rent = (n_mg_ebitda[i]) * w_rent / 100
        s_caixa = (n_fcl[i] + n_conv[i]) / 2 * w_caixa / 100
        s_retorno = (n_roe[i] + n_roic[i]) / 2 * w_retorno / 100
        s_debt = n_div_debt[i] * w_debt / 100
        s_val = n_ev_ebitda[i] * w_val / 100
        s_dy = n_dy[i] * w_dy / 100
        total = (s_rent + s_caixa + s_retorno + s_debt + s_val + s_dy)
        scores[name] = round(total * (100 / max(total_w, 1)), 1)

    score_cols = st.columns(3)
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    for col, (name, score) in zip(score_cols, sorted_scores):
        col.metric(
            label=name,
            value=f"{score:.1f} / 100",
            help=f"Score ponderado com os pesos definidos na barra lateral.",
        )

    fig_score = go.Figure(go.Bar(
        x=[s[0] for s in sorted_scores],
        y=[s[1] for s in sorted_scores],
        marker_color=[COLORS[s[0]] for s in sorted_scores],
        text=[f"{s[1]:.1f}" for s in sorted_scores],
        textposition="outside",
    ))
    fig_score.update_layout(title="Score Final Ponderado (0–100)",
                             yaxis=dict(range=[0, 110]), showlegend=False)
    st.plotly_chart(_apply(fig_score, 360), use_container_width=True)
    st.caption(f"Pesos aplicados: Rentabilidade {w_rent}% | Caixa {w_caixa}% | Retorno {w_retorno}% | "
               f"Endividamento {w_debt}% | Valuation {w_val}% | Dividendos {w_dy}%")

# ── Master export table ───────────────────────────────────────────────────────
st.subheader("Tabela Master — Todos os Indicadores")

all_rows = []
for name in COMPANY_NAMES:
    df = financials[name]
    for _, row in df.iterrows():
        all_rows.append({"Empresa": name, **row.to_dict()})

master_df = pd.DataFrame(all_rows).set_index(["Empresa", "Periodo"])

with st.expander("Ver tabela completa"):
    st.dataframe(master_df, use_container_width=True)

st.download_button(
    label="Exportar CSV (todos os dados)",
    data=master_df.reset_index().to_csv(index=False).encode("utf-8"),
    file_name="dashboard_financeiro_distribuidoras.csv",
    mime="text/csv",
)
