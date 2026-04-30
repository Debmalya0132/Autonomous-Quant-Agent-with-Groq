"""
FundamentalAgent — Assesses a company's financial health.
"""
from __future__ import annotations
import yfinance as yf
from agents.base_agent import BaseAgent
from schemas import Hypothesis, FundamentalReport


_SYSTEM_PROMPT = """You are an elite quantitative fundamental analyst.
You will be given a company's financial metrics (P/E, debt, margins).
Your job is to act as a pre-trade filter. If the company's financials look disastrous 
(e.g., insane debt, massive negative margins), you must REJECT it. 
If they look reasonable or good, you must APPROVE it.

Reply strictly in the following format:
VERDICT: [APPROVED or REJECTED]
REASON: [One sentence explaining why]
"""


class FundamentalAgent(BaseAgent):
    """Fetches SEC/financial data via yfinance and filters out bankrupt/risky companies."""

    def run(self, hypothesis: Hypothesis) -> FundamentalReport:
        self.logger.info(f"Analyzing fundamentals for {hypothesis.symbol}...")

        try:
            ticker = yf.Ticker(hypothesis.symbol)
            info = ticker.info
            
            # Extract key metrics
            metrics = {
                "Trailing P/E": info.get("trailingPE", "N/A"),
                "Forward P/E": info.get("forwardPE", "N/A"),
                "Debt to Equity": info.get("debtToEquity", "N/A"),
                "Profit Margins": info.get("profitMargins", "N/A"),
                "Return on Equity": info.get("returnOnEquity", "N/A")
            }
            
            # If yfinance failed to get info (e.g., crypto or bad ticker), auto-approve
            if metrics["Trailing P/E"] == "N/A" and metrics["Profit Margins"] == "N/A":
                return FundamentalReport(approved=True, reason="Insufficient fundamental data; auto-approved.")

            prompt = f"Evaluate {hypothesis.symbol} based on these metrics: {metrics}"
            response = self.call_llm(_SYSTEM_PROMPT, prompt)

            # Parse LLM response
            approved = "APPROVED" in response.upper()
            reason = response.split("REASON:")[-1].strip() if "REASON:" in response else response

            return FundamentalReport(approved=approved, reason=reason)

        except Exception as e:
            self.logger.warning(f"Fundamental fetch failed: {e}. Auto-approving.")
            return FundamentalReport(approved=True, reason="Fetch failed; auto-approved.")

    def mock_response(self, prompt: str) -> str:
        return "VERDICT: APPROVED\nREASON: Mock mode assumes healthy fundamentals."
