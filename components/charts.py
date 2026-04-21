import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# ── Brand colours ────────────────────────────────────────────────────────────
COLORS = {
    "Raízen":  "#FF6B35",
    "Vibra":   "#4DA8DA",
    "Ipiranga": "#F4C430",
    "IBOV":    "#6B7F96",
}

# ── Executive base layout ─────────────────────────────────────────────────────
_BG      = "#0C1829"
_GRID    = "#1A2D47"
_AXIS    = "#2A3E5A"
_TEXT    = "#E8EDF4"
_SUBTEXT = "#8FA8C8"

_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor=_BG,
    plot_bgcolor=_BG,
    font=dict(family="Arial, Helvetica, sans-serif", color=_TEXT, size=12),
    title_font=dict(size=14, color=_TEXT, family="Arial, Helvetica, sans-serif"),
    legend=dict(
        orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
        bgcolor="rgba(0,0,0,0)",
        bordercolor="rgba(255,255,255,0.08)", borderwidth=1,
        font=dict(size=11, color=_TEXT),
    ),
    margin=dict(l=55, r=25, t=70, b=50),
    hoverlabel=dict(bgcolor="#152035", font_size=12, bordercolor="#2E86AB"),
    xaxis=dict(
        gridcolor=_GRID, linecolor=_AXIS, zerolinecolor=_AXIS,
        tickfont=dict(size=11, color=_SUBTEXT),
        showgrid=False,
    ),
    yaxis=dict(
        gridcolor=_GRID, linecolor=_AXIS, zerolinecolor=_AXIS,
        tickfont=dict(size=11, color=_SUBTEXT),
        showgrid=True,
    ),
)


def _apply(fig, height=420):
    fig.update_layout(**_LAYOUT, height=height)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor=_GRID, gridwidth=0.5)
    return fig


# ── Chart helpers ─────────────────────────────────────────────────────────────

def grouped_bars(data_dict, y_col, title, yaxis_title, pct=False, height=400):
    fig = go.Figure()
    for company, df in data_dict.items():
        vals = df[y_col]
        text = [f"{v:.1f}%" if pct else f"{v:,.0f}" for v in vals]
        fig.add_trace(go.Bar(
            name=company, x=df["Periodo"], y=vals,
            marker_color=COLORS.get(company, "#aaa"),
            marker_line_width=0,
            text=text, textposition="outside",
            textfont=dict(size=9, color=_SUBTEXT),
        ))
    fig.update_layout(
        barmode="group", title=title,
        yaxis_title=yaxis_title,
        yaxis_ticksuffix="%" if pct else "",
    )
    return _apply(fig, height)


def multi_line(data_dict, y_col, title, yaxis_title, pct=False, height=400):
    fig = go.Figure()
    for company, df in data_dict.items():
        fig.add_trace(go.Scatter(
            name=company, x=df["Periodo"], y=df[y_col],
            mode="lines+markers",
            line=dict(color=COLORS.get(company, "#aaa"), width=2.5),
            marker=dict(size=7, line=dict(width=1.5, color=_BG)),
        ))
    fig.update_layout(
        title=title, yaxis_title=yaxis_title,
        yaxis_ticksuffix="%" if pct else "",
    )
    return _apply(fig, height)


def multi_line_threshold(data_dict, y_col, title, yaxis_title,
                          thresholds=None, height=400):
    fig = multi_line(data_dict, y_col, title, yaxis_title, height=height)
    if thresholds:
        for val, color, label in thresholds:
            fig.add_hline(
                y=val, line_dash="dash", line_color=color, opacity=0.55,
                annotation_text=f"  {label}", annotation_position="right",
                annotation_font=dict(color=color, size=10),
            )
    return fig


def donut_capital_structure(companies_data: dict, height=300):
    names = list(companies_data.keys())
    fig = make_subplots(
        rows=1, cols=len(names),
        specs=[[{"type": "pie"}] * len(names)],
        subplot_titles=names,
    )
    fig.update_annotations(font_color=_SUBTEXT, font_size=11)
    for i, (name, vals) in enumerate(companies_data.items()):
        fig.add_trace(go.Pie(
            labels=["Patrimônio Líquido", "Dívida Bruta"],
            values=[vals["PL"], vals["Divida_Bruta"]],
            hole=0.60,
            marker_colors=["#2ECC71", "#E74C3C"],
            marker_line=dict(color=_BG, width=2),
            textinfo="label+percent",
            textfont=dict(size=10),
            showlegend=(i == 0),
        ), row=1, col=i + 1)
    fig.update_layout(title="Estrutura de Capital — PL vs Dívida Bruta")
    return _apply(fig, height)


def radar_chart(companies_scores: dict, categories: list, title: str, height=460):
    fig = go.Figure()
    for name, vals in companies_scores.items():
        closed_vals = list(vals) + [vals[0]]
        closed_cats = categories + [categories[0]]
        color = COLORS.get(name, "#aaa")
        fig.add_trace(go.Scatterpolar(
            r=closed_vals, theta=closed_cats,
            fill="toself", name=name,
            line=dict(color=color, width=2),
            fillcolor=color,
            opacity=0.18,
        ))
    fig.update_layout(
        title=title,
        polar=dict(
            bgcolor="#0C1829",
            radialaxis=dict(
                visible=True, range=[0, 100],
                tickfont=dict(size=9, color=_SUBTEXT),
                gridcolor=_GRID, linecolor=_AXIS,
                tickangle=0,
            ),
            angularaxis=dict(gridcolor=_GRID, linecolor=_AXIS,
                             tickfont=dict(size=11, color=_TEXT)),
        ),
    )
    return _apply(fig, height)


def candlestick_chart(df: pd.DataFrame, company: str, height=500):
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        vertical_spacing=0.02, row_heights=[0.75, 0.25],
    )
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"], name=company,
        increasing_line_color="#2ECC71", decreasing_line_color="#E74C3C",
        increasing_fillcolor="#2ECC71", decreasing_fillcolor="#E74C3C",
    ), row=1, col=1)

    ma_styles = [(20, "#FF9F43", "solid"), (50, "#4DA8DA", "dot"), (200, "#F4C430", "dash")]
    for period, color, dash in ma_styles:
        if len(df) >= period:
            ma = df["Close"].rolling(period).mean()
            fig.add_trace(go.Scatter(
                x=df.index, y=ma, name=f"MM{period}",
                line=dict(color=color, width=1.5, dash=dash), opacity=0.85,
            ), row=1, col=1)

    vol_colors = ["#2ECC71" if c >= o else "#E74C3C"
                  for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(go.Bar(
        x=df.index, y=df["Volume"], name="Volume",
        marker_color=vol_colors, opacity=0.55, marker_line_width=0,
    ), row=2, col=1)

    fig.update_layout(
        title=f"Preço & Volume — {company}",
        xaxis_rangeslider_visible=False,
        yaxis2_title="Volume",
    )
    return _apply(fig, height)


def normalized_returns(stock_data: dict, ibov: pd.DataFrame | None = None, height=400):
    fig = go.Figure()
    for name, df in stock_data.items():
        if df.empty:
            continue
        norm = df["Close"] / df["Close"].iloc[0] * 100
        fig.add_trace(go.Scatter(
            x=df.index, y=norm, name=name,
            line=dict(color=COLORS.get(name, "#aaa"), width=2.5),
        ))
    if ibov is not None and not ibov.empty:
        norm = ibov["Close"] / ibov["Close"].iloc[0] * 100
        fig.add_trace(go.Scatter(
            x=ibov.index, y=norm, name="IBOV",
            line=dict(color=_SUBTEXT, width=1.5, dash="dash"),
        ))
    fig.add_hline(y=100, line_dash="dot", line_color=_AXIS, opacity=0.5)
    fig.update_layout(title="Retorno Acumulado (Base 100)", yaxis_title="Base 100")
    return _apply(fig, height)


def correlation_heatmap(corr_matrix: pd.DataFrame, height=360):
    fig = go.Figure(go.Heatmap(
        z=corr_matrix.values,
        x=corr_matrix.columns.tolist(),
        y=corr_matrix.index.tolist(),
        colorscale=[[0, "#E74C3C"], [0.5, "#1A2D47"], [1, "#2ECC71"]],
        zmid=0, zmin=-1, zmax=1,
        text=corr_matrix.round(2).values,
        texttemplate="%{text}",
        textfont=dict(size=12),
        showscale=True,
        colorbar=dict(title="Corr", tickfont=dict(color=_SUBTEXT)),
    ))
    fig.update_layout(title="Matriz de Correlação — Retornos Diários")
    return _apply(fig, height)


def dcf_sensitivity_heatmap(wacc_range, g_range, prices_grid: np.ndarray,
                             current_price: float, height=360):
    pct_grid = ((prices_grid - current_price) / current_price * 100).round(1)
    text = [[f"{v:.1f}%" for v in row] for row in pct_grid]
    fig = go.Figure(go.Heatmap(
        z=pct_grid,
        x=[f"{g*100:.1f}%" for g in g_range],
        y=[f"{w*100:.1f}%" for w in wacc_range],
        text=text, texttemplate="%{text}",
        colorscale=[[0, "#E74C3C"], [0.45, "#1A2D47"], [0.55, "#1A2D47"], [1, "#2ECC71"]],
        zmid=0,
        colorbar=dict(title="Upside %", tickfont=dict(color=_SUBTEXT)),
    ))
    fig.update_layout(
        title="Sensibilidade DCF — Upside/Downside vs Preço Atual (WACC × g)",
        xaxis_title="Taxa de Perpetuidade (g)",
        yaxis_title="WACC",
    )
    return _apply(fig, height)
