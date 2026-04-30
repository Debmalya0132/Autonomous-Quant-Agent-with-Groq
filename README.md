# 🧠 Autonomous Quant Research Agent

An **agentic AI system** that generates, tests, and refines quantitative trading strategies using LLM-inspired workflows, real financial data, and a modular multi-agent architecture. Powered by **Groq** (Llama 3).

---

## 🚀 Overview

This project simulates a **quant researcher workflow**. Instead of just answering questions, the system **iterates, evaluates, and improves** strategies like a real analyst.

1. **Generate hypotheses** (Research Agent)  
2. **Collect & prepare data** (Data Agent)  
3. **Run backtests** (Experiment Agent)  
4. **Evaluate performance** (Critic Agent)  
5. **Refine strategies** (Orchestrator)  
6. **Generate reports** (Strategy Agent)

---

## 🏗️ Architecture

```text
User Query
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
    ├─► [Refinement Loop] ── If rejected, mutate hypothesis and retry (up to 3 times)
    │
    └─► StrategyAgent   ── Summarize final approved strategy as narrative report
```

### Supported Strategies
*   **Momentum**: Trend following based on N-day returns.
*   **Mean Reversion**: Oversold/Overbought entries based on RSI.
*   **Breakout**: Donchian Channel ceiling breaks.

---

## 🛠️ Installation

### 1. Clone & Install
```bash
git clone https://github.com/yourusername/quant-agent.git
cd quant-agent
pip install -r requirements.txt
```

### 2. Configure LLM (Groq)
The system runs in a rule-based mock mode by default. To unlock the AI reasoning engine, get a free API key from [Groq](https://console.groq.com/).

```bash
cp .env.example .env
```
Edit `.env` and add your key:
```env
GROQ_API_KEY=gsk_your_api_key_here
```

---

## 💻 Usage

### Option 1: Command Line (CLI)
Run a single query straight from the terminal.
```bash
cd src
python main.py "Find an interesting breakout strategy for TSLA"
```

### Option 2: REST API (FastAPI)
Start the web server locally.
```bash
python -m uvicorn api.app:app --reload
```
Navigate to **http://localhost:8000/docs** to use the interactive Swagger UI.

### Option 3: Docker 🐳
Run the entire application in an isolated container.
```bash
docker compose up --build
```
*The API will be exposed at `http://localhost:8000`.*

---

## 🧪 Testing

The backtesting engine and agent logic are fully tested.
```bash
pytest tests/ -v
```

---

## 📊 Backtest Metrics Evaluated
*   **Sharpe Ratio** (Risk-adjusted return)
*   **CAGR** (Compound Annual Growth Rate)
*   **Maximum Drawdown** (Worst historical loss)
*   **Win Rate** (% of profitable trades)
*   **Total Trades** (Statistical significance)

---

## ⚙️ Configuration
You can tweak the strictness of the Critic Agent in the `.env` file:
```env
MAX_ITERATIONS=3
SHARPE_THRESHOLD=0.8
MAX_DRAWDOWN_THRESHOLD=0.20
MIN_WIN_RATE=0.45
```
