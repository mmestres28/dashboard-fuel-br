import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from data.data_loader import (
    load_all_financials, get_current_prices,
    compute_valuation_multiples, COMPANY_NAMES, COMPANIES, COLORS,
)
from components.charts import grouped_bars, _apply, dcf_sensitivity_heatmap
from components.metrics import dcf, sensitivity_grid
from components.styles import inject_css, page_header

st.set_page_config(page_title="Valuation | Dashboard", layout="wide")
inject_css()
page_header("Valuation & Múltiplos", "EV/EBITDA · P/L · P/VP · DCF interativo · Análise de sensibilidade")

financials = load_all_financials()
prices = get_current_prices()

with st.sidebar:
    st.header("Empresa para DCF")
    dcf_company = st.selectbox("Selecione", COMPANY_NAMES)

# ── Current multiples ─────────────────────────────────────────────────────────
st.subheader("Múltiplos de Mercado — Preços Atuais")

try:
    mult_df = compute_valuation_multiples(financials, prices)
    st.dataframe(mult_df.style.format(na_rep="N/D", precision=1), use_container_width=True)
except Exception as e:
    st.warning(f"Erro ao calcular múltiplos: {e}")

# ── Bar charts for multiples ──────────────────────────────────────────────────
st.subheader("Comparação de Múltiplos")

if all(prices.get(n) for n in COMPANY_NAMES):
    mult_df_full = compute_valuation_multiples(financials, prices).reset_index()
    col1, col2 = st.columns(2)

    with col1:
        fig = go.Figure(go.Bar(
            x=mult_df_full["Empresa"], y=mult_df_full["EV/EBITDA"],
            marker_color=[COLORS[n] for n in mult_df_full["Empresa"]],
            text=mult_df_full["EV/EBITDA"].apply(lambda v: f"{v:.1f}x" if pd.notna(v) else "N/D"),
            textposition="outside",
        ))
        fig.update_layout(title="EV/EBITDA", yaxis_title="Vezes (x)", showlegend=False)
        st.plotly_chart(_apply(fig, 360), use_container_width=True)

    with col2:
        fig2 = go.Figure(go.Bar(
            x=mult_df_full["Empresa"], y=mult_df_full["P/L"],
            marker_color=[COLORS[n] for n in mult_df_full["Empresa"]],
            text=mult_df_full["P/L"].apply(lambda v: f"{v:.1f}x" if pd.notna(v) else "N/D"),
            textposition="outside",
        ))
        fig2.update_layout(title="P/L", yaxis_title="Vezes (x)", showlegend=False)
        st.plotly_chart(_apply(fig2, 360), use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        fig3 = go.Figure(go.Bar(
            x=mult_df_full["Empresa"], y=mult_df_full["P/VP"],
            marker_color=[COLORS[n] for n in mult_df_full["Empresa"]],
            text=mult_df_full["P/VP"].apply(lambda v: f"{v:.1f}x" if pd.notna(v) else "N/D"),
            textposition="outside",
        ))
        fig3.update_layout(title="P/VP", yaxis_title="Vezes (x)", showlegend=False)
        st.plotly_chart(_apply(fig3, 360), use_container_width=True)

    with col4:
        fig4 = go.Figure(go.Bar(
            x=mult_df_full["Empresa"], y=mult_df_full["FCL Yield (%)"],
            marker_color=[COLORS[n] for n in mult_df_full["Empresa"]],
            text=mult_df_full["FCL Yield (%)"].apply(lambda v: f"{v:.1f}%" if pd.notna(v) else "N/D"),
            textposition="outside",
        ))
        fig4.update_layout(title="FCL Yield (%)", yaxis_title="%", showlegend=False)
        st.plotly_chart(_apply(fig4, 360), use_container_width=True)
else:
    st.info("Preços de mercado indisponíveis no momento. Verifique conexão com Yahoo Finance.")

# ── DCF Interativo ────────────────────────────────────────────────────────────
st.divider()
st.subheader(f"Modelo DCF — {dcf_company}")

fin = financials[dcf_company]
last = fin.iloc[-1]
info = COMPANIES[dcf_company]
current_price = prices.get(dcf_company)

col_l, col_r = st.columns([1, 2])

with col_l:
    st.markdown("**Premissas**")
    base_ebitda = st.number_input("EBITDA Base (R$MM)", value=float(last["EBITDA_Ajustado"]),
                                   step=100.0)
    g1 = st.slider("Crescimento Ano 1 (%)", -20, 40, 5) / 100
    g2 = st.slider("Crescimento Ano 2 (%)", -20, 40, 5) / 100
    g3 = st.slider("Crescimento Ano 3 (%)", -20, 40, 5) / 100
    g4 = st.slider("Crescimento Ano 4 (%)", -20, 40, 3) / 100
    g5 = st.slider("Crescimento Ano 5 (%)", -20, 40, 3) / 100
    wacc_pct = st.slider("WACC (%)", 8.0, 20.0, 12.0, 0.5) / 100
    g_perp = st.slider("Taxa de Perpetuidade — g (%)", 0.0, 8.0, 3.5, 0.5) / 100
    capex_dcf = st.number_input("Capex (R$MM)", value=float(last["Capex"]), step=100.0)
    da_dcf = st.number_input("D&A (R$MM)", value=float(last["DA"]), step=50.0)
    delta_wc = st.number_input("Δ Capital de Giro (R$MM)", value=200.0, step=50.0)

with col_r:
    result = dcf(
        ebitda_base=base_ebitda,
        growth_rates=[g1, g2, g3, g4, g5],
        wacc=wacc_pct,
        terminal_g=g_perp,
        da=da_dcf,
        capex=capex_dcf,
        delta_wc=delta_wc,
        tax_rate=info["ir_rate"],
        net_debt=float(last["Divida_Liquida"]),
        shares_mm=info["shares_mm"],
    )

    if "error" in result:
        st.error(result["error"])
    else:
        fair_price = result["price_per_share"]
        upside = (fair_price / current_price - 1) * 100 if current_price else None

        metric_cols = st.columns(3)
        metric_cols[0].metric("Preço Justo Estimado", f"R$ {fair_price:.2f}")
        metric_cols[1].metric("Preço Atual (Mercado)",
                               f"R$ {current_price:.2f}" if current_price else "N/D")
        if upside is not None:
            metric_cols[2].metric(
                "Upside / Downside",
                f"{upside:+.1f}%",
                delta=f"{upside:+.1f}%",
            )

        ev_col = st.columns(3)
        ev_col[0].metric("Enterprise Value (R$MM)", f"{result['enterprise_value']:,.0f}")
        ev_col[1].metric("PV FCFs (R$MM)", f"{result['pv_fcf_total']:,.0f}")
        ev_col[2].metric("PV Terminal (R$MM)", f"{result['pv_terminal']:,.0f} "
                         f"({result['terminal_value_pct']:.0f}% do EV)")

        # FCF projection chart
        years = [f"Ano {i+1}" for i in range(5)]
        fig_dcf = go.Figure()
        fig_dcf.add_trace(go.Bar(name="FCF Projetado", x=years,
                                  y=result["fcf_by_year"],
                                  marker_color=COLORS[dcf_company]))
        fig_dcf.add_trace(go.Bar(name="PV do FCF", x=years,
                                  y=result["pv_by_year"],
                                  marker_color=COLORS[dcf_company], opacity=0.45))
        fig_dcf.update_layout(barmode="group", title="FCF Projetado vs Valor Presente",
                               yaxis_title="R$ MM")
        st.plotly_chart(_apply(fig_dcf, 340), use_container_width=True)

        # Sensitivity table
        st.markdown("**Análise de Sensibilidade — Preço Justo (WACC × g)**")
        wacc_range = np.arange(wacc_pct - 0.02, wacc_pct + 0.025, 0.01)
        g_range = np.arange(g_perp - 0.015, g_perp + 0.02, 0.005)
        base_g = (g1 + g2 + g3 + g4 + g5) / 5

        grid = sensitivity_grid(
            base_ebitda, base_g, da_dcf, capex_dcf, delta_wc,
            info["ir_rate"], float(last["Divida_Liquida"]), info["shares_mm"],
            wacc_range, g_range,
        )

        if current_price:
            st.plotly_chart(
                dcf_sensitivity_heatmap(wacc_range, g_range, grid, current_price),
                use_container_width=True,
            )

        sens_df = pd.DataFrame(
            grid.round(2),
            index=[f"{w*100:.1f}%" for w in wacc_range],
            columns=[f"{g*100:.1f}%" for g in g_range],
        )
        sens_df.index.name = "WACC \\ g"
        with st.expander("Ver tabela de sensibilidade completa"):
            st.dataframe(sens_df, use_container_width=True)
