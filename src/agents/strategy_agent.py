"""
StrategyAgent — produces the final human-readable strategy report.
With LLM: generates a rich narrative description of the approved strategy.
Without LLM: returns a structured template-based report.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent
from schemas import ExperimentResult, CriticVerdict, StrategyReport

_SYSTEM_PROMPT = """You are a senior quantitative analyst writing a strategy report.
Given a strategy's parameters and performance metrics, write a concise 2-3 sentence 
description that explains the strategy logic, its edge, and key risk characteristics. 
Be professional and precise."""


class StrategyAgent(BaseAgent):
    """Generates a final StrategyReport from an approved ExperimentResult."""

    def run(self, result: ExperimentResult, verdict: CriticVerdict) -> StrategyReport:
        m   = result.metrics
        hyp = result.hypothesis

        user_prompt = (
            f"Strategy: {hyp.description}\n"
            f"Type: {hyp.strategy_type} | Symbol: {hyp.symbol} | Lookback: {hyp.lookback}d\n"
            f"Sharpe: {m.sharpe:.2f} | CAGR: {m.cagr:.2%} | "
            f"MaxDD: {m.max_drawdown:.2%} | WinRate: {m.win_rate:.2%} | Trades: {m.total_trades}"
        )
        description = self.call_llm(_SYSTEM_PROMPT, user_prompt)

        report = StrategyReport(
            hypothesis=hyp,
            metrics=m,
            description=description,
            equity_curve=result.equity_curve,
            status="approved",
        )
        self.logger.info(f"Strategy report generated for {hyp.symbol} ({hyp.strategy_type})")
        return report

    def mock_response(self, prompt: str) -> str:
        import re

        def _find(pattern: str) -> str:
            m = re.search(pattern, prompt)
            return m.group(1) if m else "N/A"

        strategy = _find(r"Strategy: (.+)")
        sharpe   = _find(r"Sharpe: ([\d.]+)")
        cagr     = _find(r"CAGR: ([\d.%-]+)")
        max_dd   = _find(r"MaxDD: ([-\d.%]+)")
        win_rate = _find(r"WinRate: ([\d.%]+)")
        trades   = _find(r"Trades: (\d+)")

        return (
            f"{strategy}. "
            f"Over the backtest period it achieved a Sharpe ratio of {sharpe}, "
            f"an annualised return (CAGR) of {cagr}, and a maximum drawdown of {max_dd}. "
            f"The strategy won {win_rate} of trades across {trades} total signals, "
            f"making it suitable for systematic deployment with standard risk controls."
        )
