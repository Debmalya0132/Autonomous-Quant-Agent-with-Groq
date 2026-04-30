# 🧠 Autonomous Quant Research Agent & Hedge Fund

An **agentic AI system** that generates, tests, refines, and **autonomously executes** quantitative trading strategies. Powered by **Groq** (Llama 3) for lightning-fast reasoning, **Alpaca** for live paper-trading execution, and **Render** for 24/7 cloud autonomy.

![Quant Architecture](assets/architecture.png)

---

## 🚀 The Ultimate Automation Upgrade

This project has evolved from a local research script into a fully autonomous, self-healing cloud hedge fund.

### ✨ Key Features
1. **End-to-End AI Reasoning**:
   * **Generates hypotheses** (Research Agent)
   * **Pre-Trade Filters** via live Financial News & Sentiment (Fundamental & Sentiment Agents)
   * **Backtests** using Vectorized engines (Experiment Agent)
   * **Evaluates & Refines** based on strict risk thresholds (Critic Agent & Orchestrator)
2. **Live Trading Execution (`ExecutionAgent`)**:
   * Automatically places fractional/notional market orders via **Alpaca API**.
   * Dynamically calculates 5% position sizing based on real-time account buying power.
   * Auto-adjusts formatting for Crypto vs. Equities (e.g., 24/7 GTC orders for Bitcoin).
3. **Automated Risk Management (`PortfolioAgent`)**:
   * Continuously monitors your entire open Alpaca portfolio.
   * Hardcoded **Take Profit (+15%)** and **Stop Loss (-5%)** rules to automatically liquidate positions and protect capital.
4. **Mobile Push Notifications**:
   * Real-time Discord/Telegram webhooks. Your phone buzzes the exact second the bot buys or sells an asset.
5. **100% Cloud Autonomous**:
   * Infrastructure-as-code (`render.yaml`) ready for 1-click deployment to Render.com.
   * Fully automated via Cron Jobs (`/deploy` at 9:00 AM, `/rebalance` at 3:45 PM).

---

## 🏗️ Agent Architecture

```text
User Query / Scheduled Cron Job
    │
    ▼
QuantAgentWorkflow (Orchestrator)
    │
    ├─► ResearchAgent   ── Llama 3 → hypothesis (symbol, strategy type, params)
    │
    ├─► DataAgent       ── yfinance → OHLCV DataFrame + 10 technical indicators
    │
    ├─► ExperimentAgent ── Vectorized Backtester → Sharpe, CAGR, MaxDD, Win Rate
    │
    ├─► CriticAgent     ── Rule-based + Llama 3 scoring → approve / reject + reason
    │
    ├─► [Refinement]    ── If rejected, mutate hypothesis and retry (up to 3 times)
    │
    └─► ExecutionAgent  ── If approved, deploy live trade to Alpaca & ping Discord
```

---

## 🛠️ Installation & Setup

### 1. Clone & Install
```bash
git clone https://github.com/yourusername/quant-agent.git
cd quant-agent
pip install -r requirements.txt
```

### 2. Environment Variables (`.env`)
Create your `.env` file from the example:
```bash
cp .env.example .env
```
Add your API keys to unlock the full potential:
```env
# === LLM Provider ===
GROQ_API_KEY=gsk_your_api_key_here

# === Critic Thresholds ===
SHARPE_THRESHOLD=0.8
MAX_DRAWDOWN_THRESHOLD=0.20
MIN_WIN_RATE=0.45

# === Execution (Alpaca) ===
ALPACA_API_KEY=your_alpaca_key_here
ALPACA_SECRET_KEY=your_alpaca_secret_here
ALPACA_PAPER=True

# === Notifications ===
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

---

## ☁️ Cloud Deployment (Render)

We have configured a `render.yaml` file so you can host this bot 24/7 for free.

1. Push this repository to your GitHub account.
2. Go to **Render.com** > **New** > **Blueprint**.
3. Connect your GitHub repository.
4. **IMPORTANT:** Go to the Render Dashboard > Environment Variables, and add your API keys there (`GROQ_API_KEY`, `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, `DISCORD_WEBHOOK_URL`). Do not commit them to GitHub!
5. **Set up Cron Jobs:**
   * Create a cron job in Render to ping `https://your-app-url.onrender.com/deploy` every morning to buy.
   * Create a cron job to ping `https://your-app-url.onrender.com/rebalance` every afternoon to manage your portfolio.

---

## 💻 Local Usage

Start the beautiful web dashboard locally:
```bash
python -m uvicorn api.app:app --reload
```
Navigate to **http://localhost:8000/** to access the UI, click a suggested strategy, and watch the AI work!
