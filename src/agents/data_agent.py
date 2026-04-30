"""
DataAgent — fetches OHLCV data and engineers technical features.
"""
from __future__ import annotations
import pandas as pd
import yfinance as yf
from agents.base_agent import BaseAgent
from schemas import Hypothesis
from data.features import add_features


class DataAgent(BaseAgent):
    """Downloads price data and enriches it with technical indicators."""

    def run(self, hypothesis: Hypothesis) -> pd.DataFrame:
        self.logger.info(f"Downloading {hypothesis.symbol} (2y)")
        df = yf.download(hypothesis.symbol, period="2y", auto_adjust=True, progress=False)

        if df.empty:
            raise ValueError(f"No data returned for symbol '{hypothesis.symbol}'")

        # yfinance sometimes returns MultiIndex columns — flatten
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = add_features(df)
        self.logger.info(f"Data ready: {len(df)} rows, {df.columns.tolist()}")
        return df

    def mock_response(self, prompt: str) -> str:
        return ""
