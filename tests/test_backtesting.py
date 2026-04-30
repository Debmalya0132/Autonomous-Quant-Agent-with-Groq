"""
Unit tests for the backtesting metrics and engine.
Run with: pytest tests/ -v (from the project root)
"""
import sys
import os
import pytest
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from backtesting.metrics import sharpe_ratio, max_drawdown, cagr, win_rate, compute_all_metrics
from backtesting.engine  import run_backtest, generate_signals
from schemas import Hypothesis


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def flat_returns():
    """Zero-return series — all metrics should be 0."""
    return pd.Series([0.0] * 252)


@pytest.fixture
def positive_returns():
    """Consistent +0.1% daily returns — strong positive metrics."""
    return pd.Series([0.001] * 252)


@pytest.fixture
def synthetic_df():
    """Synthetic OHLCV DataFrame with all needed feature columns."""
    n   = 300
    rng = np.random.default_rng(42)
    prices = 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, n))
    idx    = pd.date_range("2023-01-01", periods=n, freq="B")
    df     = pd.DataFrame({
        "Open":   prices * 0.999,
        "High":   prices * 1.005,
        "Low":    prices * 0.995,
        "Close":  prices,
        "Volume": rng.integers(1_000_000, 10_000_000, n),
    }, index=idx)

    # Add minimum required feature columns
    df["RSI"]     = 50.0
    df["returns"] = df["Close"].pct_change().fillna(0)
    return df


@pytest.fixture
def momentum_hypothesis():
    return Hypothesis(
        symbol="SPY",
        strategy_type="momentum",
        lookback=10,
        entry_threshold=0.0,
        description="Test momentum",
    )


@pytest.fixture
def mean_rev_hypothesis():
    return Hypothesis(
        symbol="SPY",
        strategy_type="mean_reversion",
        lookback=14,
        entry_threshold=30.0,
        description="Test mean reversion",
    )


@pytest.fixture
def breakout_hypothesis():
    return Hypothesis(
        symbol="SPY",
        strategy_type="breakout",
        lookback=20,
        entry_threshold=0.0,
        description="Test breakout",
    )


# ── Metric Tests ──────────────────────────────────────────────────────────────

class TestMetrics:
    def test_sharpe_flat(self, flat_returns):
        assert sharpe_ratio(flat_returns) == 0.0

    def test_sharpe_positive(self, positive_returns):
        assert sharpe_ratio(positive_returns) > 1.0

    def test_max_drawdown_flat(self, flat_returns):
        assert max_drawdown(flat_returns) == pytest.approx(0.0, abs=1e-6)

    def test_max_drawdown_negative(self):
        bad = pd.Series([-0.01] * 50 + [0.01] * 50)
        assert max_drawdown(bad) < 0.0

    def test_cagr_flat(self, flat_returns):
        assert cagr(flat_returns) == pytest.approx(0.0, abs=1e-6)

    def test_cagr_positive(self, positive_returns):
        assert cagr(positive_returns) > 0.0

    def test_win_rate_flat(self, flat_returns):
        assert win_rate(flat_returns) == 0.0

    def test_win_rate_all_positive(self, positive_returns):
        assert win_rate(positive_returns) == pytest.approx(1.0)

    def test_compute_all_metrics_keys(self, positive_returns):
        result = compute_all_metrics(positive_returns)
        assert set(result.keys()) == {"sharpe", "cagr", "max_drawdown", "win_rate", "total_trades"}


# ── Engine Tests ──────────────────────────────────────────────────────────────

class TestEngine:
    def test_backtest_returns_required_keys(self, synthetic_df, momentum_hypothesis):
        result = run_backtest(synthetic_df, momentum_hypothesis)
        for key in ("sharpe", "cagr", "max_drawdown", "win_rate", "total_trades", "equity_curve"):
            assert key in result

    def test_equity_curve_starts_near_one(self, synthetic_df, momentum_hypothesis):
        result = run_backtest(synthetic_df, momentum_hypothesis)
        assert abs(result["equity_curve"][0] - 1.0) < 0.05

    def test_momentum_signal_shape(self, synthetic_df, momentum_hypothesis):
        signals = generate_signals(synthetic_df, momentum_hypothesis)
        assert len(signals) == len(synthetic_df)
        assert signals.isin([0, 1, -1]).all()

    def test_mean_reversion_signal(self, synthetic_df, mean_rev_hypothesis):
        signals = generate_signals(synthetic_df, mean_rev_hypothesis)
        assert len(signals) == len(synthetic_df)

    def test_breakout_signal(self, synthetic_df, breakout_hypothesis):
        signals = generate_signals(synthetic_df, breakout_hypothesis)
        assert len(signals) == len(synthetic_df)

    def test_no_lookahead_bias(self, synthetic_df, momentum_hypothesis):
        """Signals shifted by 1 — first position should be NaN→0 (no trade on day 0)."""
        result = run_backtest(synthetic_df, momentum_hypothesis)
        # equity_curve[0] should be 1.0 (no return on first bar)
        assert result["equity_curve"][0] == pytest.approx(1.0, abs=1e-6)
