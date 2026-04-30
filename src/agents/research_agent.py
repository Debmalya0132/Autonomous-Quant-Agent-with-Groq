"""
ResearchAgent — generates trading hypotheses.
With LLM: asks GPT to produce a structured JSON hypothesis from a natural-language query.
Without LLM: applies keyword matching and random parameter selection.
"""
from __future__ import annotations
import json
import random
from typing import Optional
from agents.base_agent import BaseAgent
from schemas import Hypothesis

_SYSTEM_PROMPT = """You are a quantitative researcher. Given a trading query, generate a JSON hypothesis with EXACTLY these keys:
{
  "symbol": "<ticker, e.g. AAPL>",
  "strategy_type": "<one of: momentum | mean_reversion | breakout>",
  "lookback": <integer 5-50>,
  "entry_threshold": <float>,
  "description": "<one sentence>"
}
Rules:
- momentum entry_threshold: small positive float like 0.005
- mean_reversion entry_threshold: RSI level (20-35)
- breakout entry_threshold: 0.0 (unused; lookback controls Donchian window)
Respond with ONLY valid JSON. No markdown, no extra text."""

_STRATEGY_DEFAULTS = {
    "momentum":       {"entry_threshold": 0.005, "lookbacks": [10, 14, 20]},
    "mean_reversion": {"entry_threshold": 30.0,  "lookbacks": [14, 21]},
    "breakout":       {"entry_threshold": 0.0,   "lookbacks": [20, 30]},
}


class ResearchAgent(BaseAgent):
    """Generates a Hypothesis from a natural-language query."""

    def run(self, query: str, feedback: Optional[dict] = None) -> Hypothesis:
        user_prompt = f"Query: {query}"
        if feedback:
            user_prompt += (
                f"\n\nPrevious attempt was REJECTED. Feedback:\n{json.dumps(feedback, indent=2)}"
                "\n\nAdjust the hypothesis to address the feedback."
            )

        raw = self.call_llm(_SYSTEM_PROMPT, user_prompt)
        try:
            data = json.loads(raw)
            return Hypothesis(**data)
        except Exception:
            self.logger.warning("LLM JSON parse failed — using mock hypothesis")
            return self._mock_hypothesis(query, feedback)

    # ── Fallback ──────────────────────────────────────────────────────

    def mock_response(self, prompt: str) -> str:
        return "{}"

    def _mock_hypothesis(self, query: str, feedback: Optional[dict] = None) -> Hypothesis:
        q = query.lower()

        # Strategy selection
        strategy_type = "momentum"
        if "mean reversion" in q or "rsi" in q or "oversold" in q:
            strategy_type = "mean_reversion"
        elif "breakout" in q or "donchian" in q or "channel" in q:
            strategy_type = "breakout"

        # If critic suggested a mutation, honour it
        if feedback and isinstance(feedback.get("suggested_mutation"), dict):
            mutation = feedback["suggested_mutation"]
            strategy_type = mutation.get("strategy_type", strategy_type)

        # Symbol selection
        symbol = "SPY"
        for ticker in ["AAPL", "TSLA", "NVDA", "MSFT", "QQQ", "BTC"]:
            if ticker.lower() in q:
                symbol = ticker
                break

        cfg     = _STRATEGY_DEFAULTS[strategy_type]
        lookback = random.choice(cfg["lookbacks"]) if feedback else cfg["lookbacks"][0]

        return Hypothesis(
            symbol=symbol,
            strategy_type=strategy_type,
            lookback=lookback,
            entry_threshold=cfg["entry_threshold"],
            description=(
                f"{strategy_type.replace('_', ' ').title()} strategy on {symbol} "
                f"with {lookback}-day lookback"
            ),
        )
