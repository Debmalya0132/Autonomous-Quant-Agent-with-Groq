"""
CriticAgent — evaluates backtest results against configurable thresholds.
With LLM: generates a natural-language explanation for rejection/approval.
Without LLM: returns a structured rule-based verdict.
"""
from __future__ import annotations
import os
import json
from agents.base_agent import BaseAgent
from schemas import ExperimentResult, CriticVerdict

# Configurable thresholds (overridable via .env)
_SHARPE_THRESHOLD    = float(os.getenv("SHARPE_THRESHOLD",    "0.8"))
_MAX_DRAWDOWN_LIMIT  = float(os.getenv("MAX_DRAWDOWN_THRESHOLD", "0.20"))
_MIN_WIN_RATE        = float(os.getenv("MIN_WIN_RATE",         "0.45"))
_MIN_TRADES          = 20

_SYSTEM_PROMPT = """You are a quantitative risk analyst. Given a strategy's performance metrics, 
write a concise 1-2 sentence verdict explaining why it was approved or rejected. 
Focus on the weakest metrics. Be direct and professional."""


class CriticAgent(BaseAgent):
    """Evaluates ExperimentResult against multi-metric thresholds."""

    def run(self, result: ExperimentResult) -> CriticVerdict:
        m = result.metrics

        failures: list[str] = []
        if m.sharpe < _SHARPE_THRESHOLD:
            failures.append(f"Sharpe {m.sharpe:.2f} < {_SHARPE_THRESHOLD} threshold")
        if abs(m.max_drawdown) > _MAX_DRAWDOWN_LIMIT:
            failures.append(f"MaxDD {m.max_drawdown:.2%} exceeds -{_MAX_DRAWDOWN_LIMIT:.0%} limit")
        if m.win_rate < _MIN_WIN_RATE:
            failures.append(f"WinRate {m.win_rate:.2%} < {_MIN_WIN_RATE:.0%} threshold")
        if m.total_trades < _MIN_TRADES:
            failures.append(f"Only {m.total_trades} trades (min {_MIN_TRADES})")

        approved = len(failures) == 0

        # Generate human-readable reason
        metrics_summary = (
            f"Sharpe={m.sharpe:.2f}, CAGR={m.cagr:.2%}, "
            f"MaxDD={m.max_drawdown:.2%}, WinRate={m.win_rate:.2%}, "
            f"Trades={m.total_trades}"
        )
        prompt = (
            f"Strategy: {result.hypothesis.description}\n"
            f"Metrics: {metrics_summary}\n"
            f"Decision: {'APPROVED' if approved else 'REJECTED'}\n"
            f"{'Issues: ' + '; '.join(failures) if failures else 'All thresholds met.'}"
        )
        reason = self.call_llm(_SYSTEM_PROMPT, prompt)

        # Suggest how to mutate hypothesis on rejection
        suggested_mutation = None
        if not approved:
            suggested_mutation = self._suggest_mutation(result, failures)
            self.logger.info(f"Suggested mutation: {suggested_mutation}")

        self.logger.info(f"Verdict: {'APPROVED' if approved else 'REJECTED'} — {reason[:80]}...")
        return CriticVerdict(approved=approved, reason=reason, suggested_mutation=suggested_mutation)

    # ── Helpers ───────────────────────────────────────────────────────

    def _suggest_mutation(self, result: ExperimentResult, failures: list[str]) -> dict:
        """Heuristic mutation suggestions fed back to ResearchAgent."""
        hyp = result.hypothesis
        mutation: dict = {}

        if any("Sharpe" in f for f in failures):
            # Try a different strategy type
            others = {"momentum", "mean_reversion", "breakout"} - {hyp.strategy_type}
            mutation["strategy_type"] = list(others)[0]

        if any("MaxDD" in f for f in failures):
            mutation["lookback"] = min(hyp.lookback + 5, 50)  # longer lookback = smoother

        if any("Trades" in f for f in failures):
            mutation["lookback"] = max(hyp.lookback - 5, 5)   # shorter lookback = more signals

        return mutation

    def mock_response(self, prompt: str) -> str:
        # Rule-based reason string
        if "APPROVED" in prompt:
            return "Strategy meets all performance thresholds and is approved for deployment."
        lines = [l for l in prompt.split("\n") if "Issues:" in l]
        return lines[0].replace("Issues: ", "Rejected: ") if lines else "Rejected: thresholds not met."
