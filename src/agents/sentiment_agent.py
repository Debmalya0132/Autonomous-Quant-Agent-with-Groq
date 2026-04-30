"""
SentimentAgent — Assesses recent news headlines for a company.
"""
from __future__ import annotations
import yfinance as yf
from agents.base_agent import BaseAgent
from schemas import Hypothesis, SentimentReport


_SYSTEM_PROMPT = """You are an elite quantitative sentiment analyst.
You will be given the latest news headlines for a company.
Your job is to act as a pre-trade filter. If the news is overwhelmingly negative 
(e.g., lawsuits, bankruptcy, massive missed earnings), you must REJECT it. 
If the news is positive, neutral, or mixed, you must APPROVE it.

Reply strictly in the following format:
VERDICT: [APPROVED or REJECTED]
REASON: [One sentence explaining why]
"""


class SentimentAgent(BaseAgent):
    """Fetches recent news via yfinance and filters out companies with extreme negative sentiment."""

    def run(self, hypothesis: Hypothesis) -> SentimentReport:
        self.logger.info(f"Analyzing sentiment for {hypothesis.symbol}...")

        try:
            ticker = yf.Ticker(hypothesis.symbol)
            news_items = ticker.news
            
            if not news_items:
                return SentimentReport(approved=True, reason="No recent news found; auto-approved.")

            # Extract titles
            headlines = [item.get("title", "") for item in news_items[:8]]
            
            prompt = f"Evaluate {hypothesis.symbol} based on these recent headlines:\n"
            for h in headlines:
                prompt += f"- {h}\n"

            response = self.call_llm(_SYSTEM_PROMPT, prompt)

            # Parse LLM response
            approved = "APPROVED" in response.upper()
            reason = response.split("REASON:")[-1].strip() if "REASON:" in response else response

            return SentimentReport(approved=approved, reason=reason)

        except Exception as e:
            self.logger.warning(f"Sentiment fetch failed: {e}. Auto-approving.")
            return SentimentReport(approved=True, reason="Fetch failed; auto-approved.")

    def mock_response(self, prompt: str) -> str:
        return "VERDICT: APPROVED\nREASON: Mock mode assumes neutral/positive sentiment."
