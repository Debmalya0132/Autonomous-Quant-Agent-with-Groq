"""
PortfolioAgent — Monitors live positions on Alpaca and manages risk/profits.
"""
from __future__ import annotations
import os
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

from agents.base_agent import BaseAgent
from utils.notifier import send_discord_message

class PortfolioAgent(BaseAgent):
    """
    Scans current portfolio positions and liquidates any that hit
    hardcoded Stop Loss or Take Profit levels.
    """

    def __init__(self) -> None:
        super().__init__()
        self.api_key = os.getenv("ALPACA_API_KEY", "")
        self.secret_key = os.getenv("ALPACA_SECRET_KEY", "")
        self.paper = os.getenv("ALPACA_PAPER", "True").lower() == "true"
        
        self.live_trading_enabled = bool(self.api_key and self.secret_key and "your_alpaca" not in self.api_key)
        
        if self.live_trading_enabled:
            self.trading_client = TradingClient(self.api_key, self.secret_key, paper=self.paper)
            self.logger.info("PortfolioAgent connected to Alpaca.")
        else:
            self.logger.warning("Alpaca keys missing. PortfolioAgent running in MOCK mode.")

        # Hardcoded risk rules
        self.take_profit_pct = 0.15   # +15%
        self.stop_loss_pct = -0.05    # -5%

    def run(self) -> dict:
        """Evaluate open positions and rebalance if necessary."""
        self.logger.info("PortfolioAgent beginning rebalance check...")
        
        if not self.live_trading_enabled:
            return {"status": "mock", "message": "No live positions to check (API keys missing)."}

        try:
            positions = self.trading_client.get_all_positions()
            if not positions:
                return {"status": "success", "message": "No open positions to manage."}

            actions_taken = []

            for position in positions:
                symbol = position.symbol
                qty = abs(float(position.qty))
                unrealized_plpc = float(position.unrealized_plpc)  # Percentage PnL
                
                action_reason = None
                
                # Check Take Profit
                if unrealized_plpc >= self.take_profit_pct:
                    action_reason = f"Take Profit triggered at +{unrealized_plpc * 100:.2f}%"
                
                # Check Stop Loss
                elif unrealized_plpc <= self.stop_loss_pct:
                    action_reason = f"Stop Loss triggered at {unrealized_plpc * 100:.2f}%"
                
                if action_reason:
                    self.logger.info(f"Liquidating {symbol} - {action_reason}")
                    
                    order_data = MarketOrderRequest(
                        symbol=symbol,
                        qty=qty,
                        side=OrderSide.SELL,
                        time_in_force=TimeInForce.DAY
                    )
                    
                    order = self.trading_client.submit_order(order_data=order_data)
                    msg = f"📉 **POSITION CLOSED**\n**Asset:** {symbol}\n**Reason:** {action_reason}"
                    send_discord_message(msg)
                    actions_taken.append({"symbol": symbol, "reason": action_reason, "order_id": str(order.id)})

            return {
                "status": "success",
                "message": f"Checked {len(positions)} positions. Liquidated {len(actions_taken)}.",
                "actions": actions_taken
            }

        except Exception as e:
            self.logger.error(f"PortfolioAgent failed: {e}")
            send_discord_message(f"❌ **PORTFOLIO AGENT ERROR**\nFailed to check positions: {e}")
            return {"status": "error", "message": str(e)}

    def mock_response(self, prompt: str) -> str:
        pass
