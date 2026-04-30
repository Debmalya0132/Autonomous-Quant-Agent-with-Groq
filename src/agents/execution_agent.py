"""
ExecutionAgent — Connects to Alpaca to place live paper trades based on approved strategies.
"""
from __future__ import annotations
import os
import math
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

from utils.notifier import send_discord_message
from agents.base_agent import BaseAgent
from schemas import StrategyReport, ExecutionReport


class ExecutionAgent(BaseAgent):
    """Executes trades on Alpaca if signals align and risk parameters are met."""

    def __init__(self) -> None:
        super().__init__()
        self.api_key = os.getenv("ALPACA_API_KEY", "")
        self.secret_key = os.getenv("ALPACA_SECRET_KEY", "")
        self.paper = os.getenv("ALPACA_PAPER", "True").lower() == "true"
        
        self.live_trading_enabled = bool(self.api_key and self.secret_key and "your_alpaca" not in self.api_key)
        
        if self.live_trading_enabled:
            self.trading_client = TradingClient(self.api_key, self.secret_key, paper=self.paper)
            self.logger.info("Alpaca Client initialized for Paper Trading.")
        else:
            self.logger.warning("Alpaca keys missing. ExecutionAgent running in MOCK mode.")

    def run(self, report: StrategyReport) -> ExecutionReport:
        """Evaluate current market data and execute a trade if conditions are met."""
        symbol = report.hypothesis.symbol
        
        # Alpaca uses slashes for crypto (e.g. BTC/USD), while yfinance uses hyphens (BTC-USD)
        alpaca_symbol = symbol.replace("-", "/") if "-USD" in symbol else symbol
        
        self.logger.info(f"ExecutionAgent evaluating trade for {alpaca_symbol}...")

        # In a fully fleshed out system, we would query DataAgent for TODAY's live price
        # and check if it crosses the threshold (e.g. RSI < 30).
        # For this implementation, we will simulate a "BUY" signal to demonstrate the API.
        
        signal_active = True  # Simulating a live buy signal triggered today

        if not signal_active:
            return ExecutionReport(
                trade_executed=False,
                action="hold",
                quantity=0,
                message=f"No active trade signal for {symbol} today."
            )

        if not self.live_trading_enabled:
            return ExecutionReport(
                trade_executed=True,
                action="buy",
                quantity=10,
                message=f"[MOCK] Simulated buying 10 shares of {symbol} (API keys missing)."
            )

        try:
            # 1. Check Account Balance
            account = self.trading_client.get_account()
            buying_power = float(account.buying_power)
            self.logger.info(f"Alpaca Buying Power: ${buying_power:.2f}")

            # 2. Risk Management: Max 5% of buying power per trade
            max_allocation = buying_power * 0.05
            
            # Note: We need the live price to calculate exactly how many shares to buy.
            # Alpaca can also submit fractional orders using `notional` value instead of `qty`.
            # We will submit a notional market order for the max_allocation.
            
            if max_allocation < 1.0:
                return ExecutionReport(
                    trade_executed=False,
                    action="hold",
                    quantity=0,
                    message="Insufficient funds to allocate 5% to trade."
                )

            # Crypto requires GTC time in force, Equities use DAY
            tif = TimeInForce.GTC if "/" in alpaca_symbol else TimeInForce.DAY

            # 3. Place Market Order
            order_data = MarketOrderRequest(
                symbol=alpaca_symbol,
                notional=round(max_allocation, 2),
                side=OrderSide.BUY,
                time_in_force=tif
            )

            order = self.trading_client.submit_order(order_data=order_data)
            
            msg = f"Successfully submitted BUY order for ${max_allocation:.2f} of {alpaca_symbol}. Order ID: {order.id}"
            
            # Send Discord notification
            send_discord_message(f"🚨 **NEW TRADE EXECUTED**\n**Asset:** {alpaca_symbol}\n**Action:** BUY\n**Amount:** ${max_allocation:.2f}\n**Strategy:** {report.hypothesis.strategy_type.replace('_', ' ').title()}")

            return ExecutionReport(
                trade_executed=True,
                action="buy",
                quantity=float(order.qty) if order.qty else 0.0,
                message=msg
            )

        except Exception as e:
            self.logger.error(f"Trade execution failed: {str(e)}")
            send_discord_message(f"❌ **TRADE FAILED**\n**Asset:** {alpaca_symbol}\n**Error:** {str(e)}")
            return ExecutionReport(
                trade_executed=False,
                action="error",
                quantity=0,
                message=f"Alpaca API error: {str(e)}"
            )

    def mock_response(self, prompt: str) -> str:
        pass
