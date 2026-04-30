"""
Pure-pandas backtesting metrics.
All functions accept a pd.Series of daily strategy returns.
"""
import numpy as np
import pandas as pd


def sharpe_ratio(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Annualised Sharpe ratio (risk-free rate = 0)."""
    std = returns.std()
    if std == 0 or np.isnan(std):
        return 0.0
    return float((returns.mean() / std) * np.sqrt(periods_per_year))


def max_drawdown(returns: pd.Series) -> float:
    """Maximum peak-to-trough drawdown (negative value)."""
    equity   = (1 + returns).cumprod()
    peak     = equity.cummax()
    drawdown = (equity - peak) / (peak + 1e-8)
    return float(drawdown.min())


def cagr(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compound Annual Growth Rate."""
    n_years = len(returns) / periods_per_year
    if n_years == 0:
        return 0.0
    total = (1 + returns).prod()
    return float(total ** (1 / n_years) - 1)


def win_rate(returns: pd.Series) -> float:
    """Fraction of non-zero return periods that were positive."""
    active = returns[returns != 0]
    if len(active) == 0:
        return 0.0
    return float((active > 0).mean())


def compute_all_metrics(strategy_returns: pd.Series) -> dict:
    """Convenience wrapper that returns all metrics as a dict."""
    return {
        "sharpe":       sharpe_ratio(strategy_returns),
        "cagr":         cagr(strategy_returns),
        "max_drawdown": max_drawdown(strategy_returns),
        "win_rate":     win_rate(strategy_returns),
        "total_trades": int((strategy_returns != 0).sum()),
    }
