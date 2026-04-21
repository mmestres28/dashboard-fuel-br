import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from data.data_loader import load_all_financials, COMPANY_NAMES
from components.charts import grouped_bars, multi_line
from components.metrics import cagr
from components.styles import inject_css, page_header

st.set_page_config(page_title="Rentabilidade | Dashboard", layout="wide")
inject_css()
page_header("Rentabilidade", "Margens operacionais · Retorno sobre capital · Evolução histórica")

financials = load_all_financials()

# ── Sidebar filters ──────────────────────────────────────────────────────────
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

# ── Margens (%) ─────────────────────────────────────────────────────────────
st.subheader("Margens (%)")
col1, col2 = st.columns(2)

with col1:
    st.plotly_chart(
        grouped_bars(data, "Margem_EBITDA", "Margem EBITDA (%)", "%", pct=True),
        use_container_width=True,
    )
with col2:
    st.plotly_chart(
        grouped_bars(data, "Margem_Liquida", "Margem Líquida (%)", "%", pct=True),
        use_container_width=True,
    )

col3, col4 = st.columns(2)
with col3:
    st.plotly_chart(
        grouped_bars(data, "Margem_Bruta", "Margem Bruta (%)", "%", pct=True),
        use_container_width=True,
    )
with col4:
    st.plotly_chart(
        grouped_bars(data, "Margem_EBIT", "Margem EBIT (%)", "%", pct=True),
        use_container_width=True,
    )

# ── Absolutos ────────────────────────────────────────────────────────────────
st.subheader("Valores Absolutos (R$ MM)")
col5, col6 = st.columns(2)

with col5:
    st.plotly_chart(
        multi_line(data, "EBITDA_Ajustado", "EBITDA Ajustado (R$ MM)", "R$ MM"),
        use_container_width=True,
    )
with col6:
    st.plotly_chart(
        multi_line(data, "Lucro_Liquido", "Lucro Líquido (R$ MM)", "R$ MM"),
        use_container_width=True,
    )

col7, col8 = st.columns(2)
with col7:
    st.plotly_chart(
        multi_line(data, "Receita_Liquida", "Receita Líquida (R$ MM)", "R$ MM"),
        use_container_width=True,
    )
with col8:
    st.plotly_chart(
        multi_line(data, "Lucro_Bruto", "Lucro Bruto (R$ MM)", "R$ MM"),
        use_container_width=True,
    )

# ── Retorno sobre capital ────────────────────────────────────────────────────
st.subheader("Retorno sobre Capital (%)")
col9, col10 = st.columns(2)

with col9:
    st.plotly_chart(
        grouped_bars(data, "ROE", "ROE — Retorno sobre Patrimônio Líquido (%)", "%", pct=True),
        use_container_width=True,
    )
with col10:
    st.plotly_chart(
        grouped_bars(data, "ROIC", "ROIC — Retorno sobre Capital Investido (%)", "%", pct=True),
        use_container_width=True,
    )

st.plotly_chart(
    grouped_bars(data, "ROA", "ROA — Retorno sobre Ativos (%)", "%", pct=True),
    use_container_width=True,
)

# ── CAGR summary ─────────────────────────────────────────────────────────────
st.subheader("CAGR (Crescimento Anual Composto) — Período Selecionado")
cagr_rows = []
for name, df in data.items():
    cagr_rows.append({
        "Empresa": name,
        "CAGR Receita": f"{cagr(df['Receita_Liquida']):.1f}%" if cagr(df['Receita_Liquida']) else "N/D",
        "CAGR EBITDA": f"{cagr(df['EBITDA_Ajustado']):.1f}%" if cagr(df['EBITDA_Ajustado']) else "N/D",
        "CAGR Lucro Líquido": f"{cagr(df['Lucro_Liquido']):.1f}%" if cagr(df['Lucro_Liquido']) else "N/D",
    })
st.dataframe(pd.DataFrame(cagr_rows).set_index("Empresa"), use_container_width=True)

# ── Detailed table ────────────────────────────────────────────────────────────
st.subheader("Tabela de Margens e Retornos — Detalhe")
with st.expander("Ver tabela completa"):
    cols_show = ["Periodo", "Receita_Liquida", "EBITDA_Ajustado", "Lucro_Liquido",
                 "Margem_Bruta", "Margem_EBITDA", "Margem_EBIT", "Margem_Liquida",
                 "ROE", "ROA", "ROIC"]
    for name, df in data.items():
        st.markdown(f"**{name}**")
        st.dataframe(df[cols_show].set_index("Periodo"), use_container_width=True)
