"""
FastAPI application — REST interface for the Quant Agent.
Run with: uvicorn app:app --reload (from the api/ directory)
        or: uvicorn api.app:app --reload (from the project root)
"""
from __future__ import annotations
import sys
import os

# Make sure src/ is importable regardless of where uvicorn is launched from
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from orchestrator.workflow import QuantAgentWorkflow
from agents.execution_agent import ExecutionAgent
from agents.portfolio_agent import PortfolioAgent
from schemas import StrategyReport

# ── App Setup ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Autonomous Quant Research Agent",
    description=(
        "An agentic AI system that generates, tests, and refines trading strategies "
        "using a multi-agent architecture with iterative refinement."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

workflow = QuantAgentWorkflow()


# ── Request / Response Models ─────────────────────────────────────────────────

class RunRequest(BaseModel):
    query: str = "Find a momentum strategy for SPY"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/info", tags=["Meta"])
def api_info():
    return {
        "message": "Autonomous Quant Research Agent API",
        "version": "1.0.0",
        "docs":    "/docs",
    }


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "healthy"}


@app.post("/run", tags=["Agent"])
def run_agent(request: RunRequest):
    """
    Run the full agentic pipeline for a given natural-language query.

    The system will:
    1. Generate a hypothesis (ResearchAgent)
    2. Fetch and engineer data (DataAgent)
    3. Run a backtest (ExperimentAgent)
    4. Evaluate results (CriticAgent)
    5. Refine and retry if rejected (up to MAX_ITERATIONS times)
    6. Return the final strategy report (StrategyAgent)
    """
    try:
        result = workflow.run(request.query)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/deploy", tags=["Execution"])
def deploy_agent(request: RunRequest):
    """
    Run the full pipeline and if approved, execute a paper trade via Alpaca.
    """
    try:
        result = workflow.run(request.query)
        
        if result.get("status") == "approved":
            strategy_data = result.get("strategy")
            report = StrategyReport(**strategy_data)
            
            exec_agent = ExecutionAgent()
            exec_result = exec_agent.run(report)
            
            result["execution"] = exec_result.model_dump()
            
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@app.post("/rebalance", tags=["Portfolio"])
def rebalance_portfolio():
    """
    Trigger the Portfolio Agent to check all open Alpaca positions
    and automatically sell any that hit the profit/loss thresholds.
    """
    try:
        agent = PortfolioAgent()
        return agent.run()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

# ── Static Frontend ───────────────────────────────────────────────────────────

frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
