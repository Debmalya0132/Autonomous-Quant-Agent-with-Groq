"""
Technical indicator computation for OHLCV DataFrames.
All functions operate in-place and return the enriched DataFrame.
"""
import pandas as pd
import numpy as np


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add a comprehensive set of technical indicators to a raw OHLCV DataFrame."""
    close = df["Close"]
    high  = df["High"]
    low   = df["Low"]

    # ── Moving Averages ──────────────────────────────────────────────
    df["SMA_10"] = close.rolling(10).mean()
    df["SMA_20"] = close.rolling(20).mean()
    df["SMA_50"] = close.rolling(50).mean()
    df["EMA_12"] = close.ewm(span=12, adjust=False).mean()
    df["EMA_26"] = close.ewm(span=26, adjust=False).mean()

    # ── MACD ─────────────────────────────────────────────────────────
    df["MACD"]        = df["EMA_12"] - df["EMA_26"]
    df["MACD_signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    # ── RSI ──────────────────────────────────────────────────────────
    df["RSI"] = _compute_rsi(close, 14)

    # ── Bollinger Bands ───────────────────────────────────────────────
    df["BB_mid"]   = close.rolling(20).mean()
    df["BB_std"]   = close.rolling(20).std()
    df["BB_upper"] = df["BB_mid"] + 2 * df["BB_std"]
    df["BB_lower"] = df["BB_mid"] - 2 * df["BB_std"]
    df["BB_pct"]   = (close - df["BB_lower"]) / (df["BB_upper"] - df["BB_lower"] + 1e-8)

    # ── ATR ───────────────────────────────────────────────────────────
    df["ATR"] = _compute_atr(high, low, close, 14)

    # ── Donchian Channels (breakout) ──────────────────────────────────
    df["DC_high"] = high.rolling(20).max()
    df["DC_low"]  = low.rolling(20).min()

    # ── Daily Returns ─────────────────────────────────────────────────
    df["returns"] = close.pct_change()

    df.dropna(inplace=True)
    return df


def _compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta     = series.diff()
    gain      = delta.clip(lower=0)
    loss      = (-delta).clip(lower=0)
    avg_gain  = gain.ewm(com=period - 1, adjust=False).mean()
    avg_loss  = loss.ewm(com=period - 1, adjust=False).mean()
    rs        = avg_gain / (avg_loss + 1e-8)
    return 100 - (100 / (1 + rs))


def _compute_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low  - close.shift()).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(com=period - 1, adjust=False).mean()
