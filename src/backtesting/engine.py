"""
Vectorised backtesting engine.
Supports momentum, mean_reversion, and breakout strategies.
No lookahead bias: signals are shifted by 1 bar before multiplying returns.
"""
import pandas as pd
import numpy as np
from schemas import Hypothesis
from backtesting.metrics import compute_all_metrics


# ── Signal Generators ─────────────────────────────────────────────────────────

def _momentum_signal(df: pd.DataFrame, lookback: int, threshold: float) -> pd.Series:
    """Long when N-day return > threshold, flat otherwise."""
    momentum = df["Close"].pct_change(lookback)
    return (momentum > threshold).astype(int)


def _mean_reversion_signal(df: pd.DataFrame, threshold: float) -> pd.Series:
    """Long when RSI < threshold (oversold), short when RSI > 100-threshold."""
    rsi    = df["RSI"]
    signal = pd.Series(0, index=df.index)
    signal[rsi < threshold]           =  1   # oversold → long
    signal[rsi > (100 - threshold)]   = -1   # overbought → short
    return signal


def _breakout_signal(df: pd.DataFrame, lookback: int) -> pd.Series:
    """Long when price breaks above Donchian high; short below low."""
    close    = df["Close"]
    dc_high  = close.rolling(lookback).max().shift(1)
    dc_low   = close.rolling(lookback).min().shift(1)
    signal   = pd.Series(0, index=df.index)
    signal[close > dc_high] =  1
    signal[close < dc_low]  = -1
    return signal


# ── Main Engine ───────────────────────────────────────────────────────────────

def generate_signals(df: pd.DataFrame, hypothesis: Hypothesis) -> pd.Series:
    """Dispatch to the correct signal generator based on strategy_type."""
    st  = hypothesis.strategy_type
    lb  = hypothesis.lookback
    thr = hypothesis.entry_threshold

    if st == "momentum":
        return _momentum_signal(df, lb, thr)
    elif st == "mean_reversion":
        return _mean_reversion_signal(df, thr if thr > 0 else 30.0)
    elif st == "breakout":
        return _breakout_signal(df, lb)
    else:
        return pd.Series(0, index=df.index)


def run_backtest(df: pd.DataFrame, hypothesis: Hypothesis) -> dict:
    """
    Run a full vectorised backtest.

    Returns
    -------
    dict with keys:
        sharpe, cagr, max_drawdown, win_rate, total_trades,
        equity_curve (list[float]), strategy_returns (pd.Series)
    """
    signals          = generate_signals(df, hypothesis)
    position         = signals.shift(1).fillna(0)           # remove lookahead
    daily_returns    = df["returns"].fillna(0)
    strategy_returns = (position * daily_returns).fillna(0)

    metrics       = compute_all_metrics(strategy_returns)
    equity_curve  = (1 + strategy_returns).cumprod()

    return {
        **metrics,
        "equity_curve":      equity_curve.tolist(),
        "strategy_returns":  strategy_returns,
    }
