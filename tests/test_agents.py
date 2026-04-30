"""
Smoke tests for the agent layer — all run in mock mode (no LLM key required).
Run with: pytest tests/ -v (from the project root)
"""
import sys
import os
import pytest
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from schemas import Hypothesis, BacktestMetrics, ExperimentResult, CriticVerdict
from agents.research_agent   import ResearchAgent
from agents.critic_agent     import CriticAgent
from agents.strategy_agent   import StrategyAgent
from agents.experiment_agent import ExperimentAgent


# ── Shared fixtures ───────────────────────────────────────────────────────────

@pytest.fixture
def sample_hypothesis():
    return Hypothesis(
        symbol="SPY",
        strategy_type="momentum",
        lookback=10,
        entry_threshold=0.0,
        description="Test momentum strategy on SPY",
    )


@pytest.fixture
def good_metrics():
    return BacktestMetrics(sharpe=1.5, cagr=0.18, max_drawdown=-0.08, win_rate=0.55, total_trades=50)


@pytest.fixture
def bad_metrics():
    return BacktestMetrics(sharpe=0.2, cagr=0.03, max_drawdown=-0.35, win_rate=0.40, total_trades=10)


@pytest.fixture
def good_result(sample_hypothesis, good_metrics):
    return ExperimentResult(
        hypothesis=sample_hypothesis,
        metrics=good_metrics,
        equity_curve=[1.0, 1.01, 1.02],
    )


@pytest.fixture
def bad_result(sample_hypothesis, bad_metrics):
    return ExperimentResult(
        hypothesis=sample_hypothesis,
        metrics=bad_metrics,
        equity_curve=[1.0, 0.98, 0.95],
    )


# ── ResearchAgent ─────────────────────────────────────────────────────────────

class TestResearchAgent:
    def test_returns_hypothesis(self):
        agent      = ResearchAgent()
        hypothesis = agent.run("Find a momentum strategy for SPY")
        assert isinstance(hypothesis, Hypothesis)
        assert hypothesis.strategy_type in ("momentum", "mean_reversion", "breakout")
        assert 3 <= hypothesis.lookback <= 100

    def test_mean_reversion_keyword(self):
        agent = ResearchAgent()
        hyp   = agent.run("mean reversion RSI strategy")
        assert hyp.strategy_type == "mean_reversion"

    def test_breakout_keyword(self):
        agent = ResearchAgent()
        hyp   = agent.run("breakout strategy for NVDA")
        assert hyp.strategy_type == "breakout"

    def test_feedback_changes_strategy(self):
        agent    = ResearchAgent()
        feedback = {"suggested_mutation": {"strategy_type": "breakout"}}
        hyp      = agent.run("find a strategy", feedback=feedback)
        assert hyp.strategy_type == "breakout"


# ── CriticAgent ───────────────────────────────────────────────────────────────

class TestCriticAgent:
    def test_approves_good_result(self, good_result):
        agent   = CriticAgent()
        verdict = agent.run(good_result)
        assert isinstance(verdict, CriticVerdict)
        assert verdict.approved is True

    def test_rejects_bad_result(self, bad_result):
        agent   = CriticAgent()
        verdict = agent.run(bad_result)
        assert verdict.approved is False
        assert verdict.suggested_mutation is not None

    def test_verdict_has_reason(self, good_result):
        agent   = CriticAgent()
        verdict = agent.run(good_result)
        assert isinstance(verdict.reason, str)
        assert len(verdict.reason) > 0


# ── StrategyAgent ─────────────────────────────────────────────────────────────

class TestStrategyAgent:
    def test_returns_strategy_report(self, good_result):
        from schemas import StrategyReport
        agent   = StrategyAgent()
        verdict = CriticVerdict(approved=True, reason="All thresholds met.")
        report  = agent.run(good_result, verdict)
        assert isinstance(report, StrategyReport)
        assert report.status == "approved"
        assert len(report.description) > 0


# ── Orchestrator smoke test ───────────────────────────────────────────────────

class TestWorkflow:
    def test_workflow_returns_dict(self, monkeypatch):
        """End-to-end smoke test with mocked data fetch."""
        from orchestrator.workflow import QuantAgentWorkflow
        from agents.data_agent import DataAgent

        # Mock yfinance download
        n   = 300
        rng = np.random.default_rng(0)
        prices = 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, n))
        idx    = pd.date_range("2023-01-01", periods=n, freq="B")
        mock_df = pd.DataFrame({
            "Open":   prices * 0.999,
            "High":   prices * 1.005,
            "Low":    prices * 0.995,
            "Close":  prices,
            "Volume": rng.integers(1_000_000, 10_000_000, n),
        }, index=idx)

        from data.features import add_features
        mock_df = add_features(mock_df)

        monkeypatch.setattr(DataAgent, "run", lambda self, h: mock_df)

        wf     = QuantAgentWorkflow()
        result = wf.run("Test momentum strategy")
        assert "status" in result
        assert result["status"] in ("approved", "rejected")
        assert "history" in result
