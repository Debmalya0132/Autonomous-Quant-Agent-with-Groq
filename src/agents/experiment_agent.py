"""
ExperimentAgent — runs the vectorised backtest and wraps results in a Pydantic model.
"""
from __future__ import annotations
import pandas as pd
from agents.base_agent import BaseAgent
from schemas import Hypothesis, BacktestMetrics, ExperimentResult
from backtesting.engine import run_backtest


class ExperimentAgent(BaseAgent):
    """Executes a backtest and returns a fully-typed ExperimentResult."""

    def run(self, df: pd.DataFrame, hypothesis: Hypothesis) -> ExperimentResult:
        self.logger.info(
            f"Running backtest: {hypothesis.strategy_type} on {hypothesis.symbol} "
            f"(lookback={hypothesis.lookback})"
        )
        raw = run_backtest(df, hypothesis)

        metrics = BacktestMetrics(
            sharpe=raw["sharpe"],
            cagr=raw["cagr"],
            max_drawdown=raw["max_drawdown"],
            win_rate=raw["win_rate"],
            total_trades=raw["total_trades"],
        )

        self.logger.info(
            f"Sharpe={metrics.sharpe:.3f} | CAGR={metrics.cagr:.2%} | "
            f"MaxDD={metrics.max_drawdown:.2%} | WinRate={metrics.win_rate:.2%} | "
            f"Trades={metrics.total_trades}"
        )

        return ExperimentResult(
            hypothesis=hypothesis,
            metrics=metrics,
            equity_curve=raw["equity_curve"],
        )

    def mock_response(self, prompt: str) -> str:
        return ""
