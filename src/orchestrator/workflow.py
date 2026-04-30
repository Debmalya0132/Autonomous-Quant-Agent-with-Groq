"""
QuantAgentWorkflow — the central orchestrator.

Runs up to MAX_ITERATIONS rounds of: Research → Data → Experiment → Critic.
On rejection the CriticVerdict's suggested_mutation is fed back to the ResearchAgent.
On approval the StrategyAgent produces the final report.
"""
from __future__ import annotations
import os
import logging
from dotenv import load_dotenv

from agents.research_agent    import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.sentiment_agent   import SentimentAgent
from agents.data_agent        import DataAgent
from agents.experiment_agent  import ExperimentAgent
from agents.critic_agent      import CriticAgent
from agents.strategy_agent    import StrategyAgent

load_dotenv()
logger = logging.getLogger("Orchestrator")


class QuantAgentWorkflow:
    def __init__(self) -> None:
        self.max_iterations    = int(os.getenv("MAX_ITERATIONS", "3"))
        self.research_agent    = ResearchAgent()
        self.fundamental_agent = FundamentalAgent()
        self.sentiment_agent   = SentimentAgent()
        self.data_agent        = DataAgent()
        self.experiment_agent  = ExperimentAgent()
        self.critic_agent      = CriticAgent()
        self.strategy_agent    = StrategyAgent()

    # ── Main entry point ──────────────────────────────────────────────

    def run(self, query: str) -> dict:
        """
        Execute the full agentic loop.

        Returns
        -------
        dict with keys: status, attempts, strategy (if approved), history, reason (if rejected)
        """
        feedback: dict | None = None
        history:  list[dict]  = []

        for attempt in range(1, self.max_iterations + 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"🔄  Attempt {attempt}/{self.max_iterations}")
            logger.info(f"{'='*60}")

            # ── Step 1: Research Agent ────────────────────────────────
            hypothesis = self.research_agent.run(query, feedback=feedback)
            logger.info(f"📊  Hypothesis: {hypothesis.strategy_type} on {hypothesis.symbol} "
                        f"(lookback={hypothesis.lookback}, threshold={hypothesis.entry_threshold})")

            # ── Step 1.5: Pre-Trade Filters ───────────────────────────
            fund_report = self.fundamental_agent.run(hypothesis)
            if not fund_report.approved:
                logger.warning(f"❌  Fundamental Rejection: {fund_report.reason}")
                history.append({
                    "attempt": attempt,
                    "hypothesis": hypothesis.model_dump(),
                    "approved": False,
                    "reason": f"Fundamental Rejection: {fund_report.reason}"
                })
                feedback = {"suggested_mutation": {"symbol": "Pick a fundamentally healthier company or an index fund."}}
                continue

            sent_report = self.sentiment_agent.run(hypothesis)
            if not sent_report.approved:
                logger.warning(f"❌  Sentiment Rejection: {sent_report.reason}")
                history.append({
                    "attempt": attempt,
                    "hypothesis": hypothesis.model_dump(),
                    "approved": False,
                    "reason": f"Sentiment Rejection: {sent_report.reason}"
                })
                feedback = {"suggested_mutation": {"symbol": "Pick a company with better recent news or an index fund."}}
                continue

            # ── Step 2: Data Agent ────────────────────────────────────
            try:
                df = self.data_agent.run(hypothesis)
            except Exception as exc:
                logger.warning(f"⚠️  Data fetch failed: {exc}. Forcing SPY fallback.")
                history.append({"attempt": attempt, "error": str(exc)})
                feedback = {"suggested_mutation": {"symbol": "SPY"}}
                continue

            # ── Step 3: Experiment Agent ──────────────────────────────
            result = self.experiment_agent.run(df, hypothesis)

            # ── Step 4: Critic Agent ──────────────────────────────────
            verdict = self.critic_agent.run(result)
            icon    = "✅" if verdict.approved else "❌"
            logger.info(f"{icon}  Verdict: {verdict.reason[:100]}")

            history.append({
                "attempt":    attempt,
                "hypothesis": hypothesis.model_dump(),
                "metrics":    result.metrics.model_dump(),
                "approved":   verdict.approved,
                "reason":     verdict.reason,
            })

            # ── Step 5: Approved → StrategyAgent ─────────────────────
            if verdict.approved:
                report = self.strategy_agent.run(result, verdict)
                logger.info("🎯  Strategy approved and report generated.")
                return {
                    "status":   "approved",
                    "attempts": attempt,
                    "strategy": report.model_dump(),
                    "history":  history,
                }

            # Prepare feedback for next iteration
            feedback = verdict.model_dump()

        # ── All iterations exhausted ──────────────────────────────────
        logger.warning("⚠️  Max iterations reached without approval.")
        last_reason = history[-1]["reason"] if history else "No iterations completed"
        return {
            "status":   "rejected",
            "attempts": self.max_iterations,
            "reason":   last_reason,
            "history":  history,
        }
