import os
import pandas as pd
import numpy as np
import yfinance as yf
import streamlit as st

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANIES = {
    "Raízen": {
        "ticker": "RAIZ4.SA",
        "file": os.path.join(DATA_DIR, "financials_raizen.csv"),
        "color": "#FF6B35",
        "shares_mm": 5989,
        "ir_rate": 0.34,
        "short": "RAIZ4",
    },
    "Vibra": {
        "ticker": "VBBR3.SA",
        "file": os.path.join(DATA_DIR, "financials_vibra.csv"),
        "color": "#0066CC",
        "shares_mm": 1052,
        "ir_rate": 0.34,
        "short": "VBBR3",
    },
    "Ipiranga": {
        "ticker": "UGPA3.SA",
        "file": os.path.join(DATA_DIR, "financials_ipiranga.csv"),
        "color": "#FFB800",
        "shares_mm": 1104,
        "ir_rate": 0.34,
        "short": "UGPA3",
    },
}

COMPANY_NAMES = list(COMPANIES.keys())
COLORS = {name: info["color"] for name, info in COMPANIES.items()}


@st.cache_data(ttl=3600)
def load_financials(company_name: str) -> pd.DataFrame:
    info = COMPANIES[company_name]
    df = pd.read_csv(info["file"])
    df["Periodo"] = df["Periodo"].astype(str)
    ir = info["ir_rate"]

    # Derived margin metrics (%)
    df["Margem_Bruta"] = (df["Lucro_Bruto"] / df["Receita_Liquida"] * 100).round(2)
    df["Margem_EBITDA"] = (df["EBITDA_Ajustado"] / df["Receita_Liquida"] * 100).round(2)
    df["Margem_EBIT"] = (df["EBIT"] / df["Receita_Liquida"] * 100).round(2)
    df["Margem_Liquida"] = (df["Lucro_Liquido"] / df["Receita_Liquida"] * 100).round(2)

    # Return metrics (%)
    df["ROE"] = (df["Lucro_Liquido"] / df["PL"] * 100).round(2)
    df["ROA"] = (df["Lucro_Liquido"] / df["Ativos_Total"] * 100).round(2)
    capital_investido = df["Divida_Liquida"] + df["PL"]
    df["ROIC"] = (df["EBIT"] * (1 - ir) / capital_investido * 100).round(2)

    # Leverage
    df["DivLiq_EBITDA"] = (df["Divida_Liquida"] / df["EBITDA_Ajustado"]).round(2)
    df["DivLiq_PL"] = (df["Divida_Liquida"] / df["PL"]).round(2)
    df["ICJ"] = (df["EBITDA_Ajustado"] / df["Resultado_Financeiro"].abs()).round(2)
    df["Custo_Divida"] = (df["Resultado_Financeiro"].abs() / df["Divida_Bruta"] * 100).round(2)

    # Cash & dividends
    df["Payout"] = (df["Dividendos_Pagos"] / df["Lucro_Liquido"] * 100).round(2)
    df["Conversao_Caixa"] = (df["FCO"] / df["EBITDA_Ajustado"] * 100).round(2)
    df["FCL_Margin"] = (df["FCL"] / df["Receita_Liquida"] * 100).round(2)

    return df


@st.cache_data(ttl=3600)
def load_all_financials() -> dict:
    return {name: load_financials(name) for name in COMPANY_NAMES}


@st.cache_data(ttl=1800)
def load_stock_data(period: str = "2y") -> dict:
    stock_data = {}
    for name, info in COMPANIES.items():
        try:
            hist = yf.Ticker(info["ticker"]).history(period=period)
            if not hist.empty:
                hist.index = pd.to_datetime(hist.index).tz_localize(None)
            stock_data[name] = hist
        except Exception:
            stock_data[name] = pd.DataFrame()
    return stock_data


@st.cache_data(ttl=1800)
def get_current_prices() -> dict:
    prices = {}
    for name, info in COMPANIES.items():
        try:
            hist = yf.Ticker(info["ticker"]).history(period="5d")
            prices[name] = round(float(hist["Close"].iloc[-1]), 2) if not hist.empty else None
        except Exception:
            prices[name] = None
    return prices


@st.cache_data(ttl=1800)
def load_ibov_data(period: str = "2y") -> pd.DataFrame:
    try:
        hist = yf.Ticker("^BVSP").history(period=period)
        hist.index = pd.to_datetime(hist.index).tz_localize(None)
        return hist
    except Exception:
        return pd.DataFrame()


def get_market_caps(prices: dict | None = None) -> dict:
    if prices is None:
        prices = get_current_prices()
    return {
        name: round(prices[name] * COMPANIES[name]["shares_mm"], 0)
        if prices.get(name) else None
        for name in COMPANY_NAMES
    }


def compute_valuation_multiples(fin_data: dict, prices: dict | None = None) -> pd.DataFrame:
    if prices is None:
        prices = get_current_prices()

    rows = []
    for name, df in fin_data.items():
        last = df.iloc[-1]
        price = prices.get(name)
        shares = COMPANIES[name]["shares_mm"]
        mc_mm = price * shares / 1000 if price else None  # R$ MM
        ev_mm = mc_mm + last["Divida_Liquida"] if mc_mm is not None else None
        lpa = last["Lucro_Liquido"] / shares * 1000
        vpa = last["PL"] / shares * 1000
        dpa = last["Dividendos_Pagos"] / shares * 1000

        rows.append({
            "Empresa": name,
            "Ticker": COMPANIES[name]["short"],
            "Preço (R$)": price,
            "Market Cap (R$MM)": round(mc_mm, 0) if mc_mm else None,
            "EV (R$MM)": round(ev_mm, 0) if ev_mm else None,
            "P/L": round(price / lpa, 1) if price and lpa > 0 else None,
            "P/VP": round(price / vpa, 1) if price else None,
            "EV/EBITDA": round(ev_mm / last["EBITDA_Ajustado"], 1) if ev_mm else None,
            "EV/EBIT": round(ev_mm / last["EBIT"], 1) if ev_mm else None,
            "P/FCL": round(mc_mm * 1000 / last["FCL"], 1) if (mc_mm and last["FCL"] > 0) else None,
            "FCL Yield (%)": round(last["FCL"] / (mc_mm * 1000) * 100, 1) if mc_mm else None,
            "DY Implícito (%)": round(dpa / price * 100, 1) if price else None,
        })

    return pd.DataFrame(rows).set_index("Empresa")
