"""
Entry point for running the quant agent pipeline from the command line.
Run from the project root: python src/main.py "Find a mean reversion strategy for AAPL"
"""
import sys
from orchestrator.workflow import QuantAgentWorkflow


def main() -> None:
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Find a simple momentum strategy for SPY"
    print(f"\n🤖  Quant Research Agent")
    print(f"📝  Query: {query}\n")

    workflow = QuantAgentWorkflow()
    result   = workflow.run(query)

    print(f"\n{'='*60}")
    print(f"📋  RESULT: {result['status'].upper()} (after {result['attempts']} attempt(s))")
    print(f"{'='*60}")

    if result["status"] == "approved":
        s = result["strategy"]
        h = s["hypothesis"]
        m = s["metrics"]
        print(f"\n  Strategy : {h['strategy_type']} on {h['symbol']}")
        print(f"  Lookback : {h['lookback']} days")
        print(f"  Sharpe   : {m['sharpe']:.3f}")
        print(f"  CAGR     : {m['cagr']:.2%}")
        print(f"  Max DD   : {m['max_drawdown']:.2%}")
        print(f"  Win Rate : {m['win_rate']:.2%}")
        print(f"  Trades   : {m['total_trades']}")
        print(f"\n  📖  {s['description']}")
    else:
        print(f"\n  ❌  {result.get('reason', 'Strategy rejected — thresholds not met.')}")
        print(f"\n  History:")
        for h in result.get("history", []):
            if "metrics" in h:
                m = h["metrics"]
                print(f"    Attempt {h['attempt']}: {h['hypothesis']['strategy_type']} on "
                      f"{h['hypothesis']['symbol']} — Sharpe={m['sharpe']:.2f}")


if __name__ == "__main__":
    main()
