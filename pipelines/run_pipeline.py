#!/usr/bin/env python3
"""
CLI pipeline runner — executes the full quant agent workflow without the API.
Usage:
    python pipelines/run_pipeline.py "Find a breakout strategy for NVDA"
    python pipelines/run_pipeline.py  # uses default query
"""
from __future__ import annotations
import sys
import os
import json

# Ensure src/ is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from orchestrator.workflow import QuantAgentWorkflow


def run(query: str) -> dict:
    workflow = QuantAgentWorkflow()
    return workflow.run(query)


if __name__ == "__main__":
    query  = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Find a momentum strategy"
    result = run(query)
    print(json.dumps(result, indent=2, default=str))
