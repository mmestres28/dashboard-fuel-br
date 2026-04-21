import numpy as np
import pandas as pd


def cagr(series: pd.Series) -> float | None:
    """Compound Annual Growth Rate across a series of annual values."""
    clean = series.dropna()
    if len(clean) < 2 or clean.iloc[0] <= 0:
        return None
    n = len(clean) - 1
    return round(((clean.iloc[-1] / clean.iloc[0]) ** (1 / n) - 1) * 100, 2)


def annualized_volatility(prices: pd.Series) -> float | None:
    """Annualized historical volatility (%) from a price series."""
    returns = np.log(prices / prices.shift(1)).dropna()
    if len(returns) < 10:
        return None
    return round(returns.std() * np.sqrt(252) * 100, 2)


def beta(stock_prices: pd.Series, market_prices: pd.Series) -> float | None:
    """Beta of stock vs market using daily log-returns."""
    sr = np.log(stock_prices / stock_prices.shift(1)).dropna()
    mr = np.log(market_prices / market_prices.shift(1)).dropna()
    combined = pd.concat([sr, mr], axis=1).dropna()
    if len(combined) < 30:
        return None
    cov = combined.cov().iloc[0, 1]
    var = combined.iloc[:, 1].var()
    return round(cov / var, 3) if var != 0 else None


def sharpe(prices: pd.Series, rf_annual: float = 0.1075) -> float | None:
    """Annualized Sharpe Ratio."""
    daily_rf = (1 + rf_annual) ** (1 / 252) - 1
    returns = prices.pct_change().dropna()
    excess = returns - daily_rf
    if excess.std() == 0 or len(excess) < 30:
        return None
    return round((excess.mean() / excess.std()) * np.sqrt(252), 2)


def max_drawdown(prices: pd.Series) -> float | None:
    """Maximum drawdown (%) from peak."""
    if prices.empty:
        return None
    peak = prices.expanding().max()
    dd = (prices - peak) / peak
    return round(dd.min() * 100, 2)


def var_historical(prices: pd.Series, confidence: float = 0.95) -> float | None:
    """1-day historical VaR at given confidence level (%)."""
    returns = prices.pct_change().dropna()
    if len(returns) < 30:
        return None
    return round(np.percentile(returns, (1 - confidence) * 100) * 100, 2)


def period_return(prices: pd.Series, days: int) -> float | None:
    """Return (%) over the last N calendar days."""
    if len(prices) < 2:
        return None
    cutoff = prices.index[-1] - pd.Timedelta(days=days)
    subset = prices[prices.index >= cutoff]
    if len(subset) < 2:
        return None
    return round((subset.iloc[-1] / subset.iloc[0] - 1) * 100, 2)


def dcf(
    ebitda_base: float,
    growth_rates: list[float],
    wacc: float,
    terminal_g: float,
    da: float,
    capex: float,
    delta_wc: float,
    tax_rate: float,
    net_debt: float,
    shares_mm: float,
) -> dict:
    """
    Simplified 5-year DCF model.
    Returns dict with per-year FCF, PV sums, EV, equity value, and price/share.
    """
    fcfs, pvs = [], []
    ebitda = ebitda_base

    for i, g in enumerate(growth_rates):
        ebitda *= (1 + g)
        ebit = ebitda - da
        nopat = ebit * (1 - tax_rate)
        fcf = nopat + da - capex - delta_wc
        pv = fcf / (1 + wacc) ** (i + 1)
        fcfs.append(round(fcf, 1))
        pvs.append(round(pv, 1))

    # Terminal value (Gordon Growth)
    terminal_fcf = fcfs[-1] * (1 + terminal_g)
    if wacc <= terminal_g:
        return {"error": "WACC deve ser maior que g"}
    tv = terminal_fcf / (wacc - terminal_g)
    pv_tv = tv / (1 + wacc) ** len(growth_rates)

    ev = sum(pvs) + pv_tv
    equity = ev - net_debt
    price = equity / shares_mm * 1000  # R$ MM → R$ por ação

    return {
        "fcf_by_year": fcfs,
        "pv_by_year": pvs,
        "pv_fcf_total": round(sum(pvs), 1),
        "pv_terminal": round(pv_tv, 1),
        "terminal_value_pct": round(pv_tv / ev * 100, 1),
        "enterprise_value": round(ev, 1),
        "equity_value": round(equity, 1),
        "price_per_share": round(price, 2),
    }


def sensitivity_grid(
    ebitda_base, base_growth, da, capex, delta_wc, tax_rate, net_debt, shares_mm,
    wacc_range, g_range, years=5,
) -> np.ndarray:
    """2D grid of implied share prices for DCF sensitivity table."""
    grid = np.zeros((len(wacc_range), len(g_range)))
    growths = [base_growth] * years
    for i, w in enumerate(wacc_range):
        for j, g in enumerate(g_range):
            result = dcf(ebitda_base, growths, w, g, da, capex, delta_wc,
                         tax_rate, net_debt, shares_mm)
            if "error" in result:
                grid[i, j] = np.nan
            else:
                grid[i, j] = result["price_per_share"]
    return grid


def normalize_0_100(values: list[float], higher_is_better: bool = True) -> list[float]:
    """Normalize a list of values to 0-100 scale."""
    arr = np.array(values, dtype=float)
    mn, mx = np.nanmin(arr), np.nanmax(arr)
    if mx == mn:
        return [50.0] * len(values)
    normed = (arr - mn) / (mx - mn) * 100
    return list(100 - normed if not higher_is_better else normed)
