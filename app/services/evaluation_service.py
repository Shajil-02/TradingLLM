from __future__ import annotations

from app.store.runtime_store import load_state


def summarize_system() -> dict:
    state = load_state()
    runs = list(state["runs"].values())
    trades = list(state["paper_trades"].values())

    recommendations = [r for run in runs for r in run.get("recommendations", [])]
    if not recommendations:
        return {
            "total_runs": len(runs),
            "total_recommendations": 0,
            "buy_count": 0,
            "sell_count": 0,
            "hold_count": 0,
            "avg_confidence": 0,
            "risk_block_rate": 0,
            "paper_trades": len(trades),
        }

    buy_count = sum(1 for r in recommendations if r["action"] == "BUY")
    sell_count = sum(1 for r in recommendations if r["action"] == "SELL")
    hold_count = sum(1 for r in recommendations if r["action"] == "HOLD")
    avg_conf = sum(r["confidence"] for r in recommendations) / len(recommendations)
    risk_block_rate = sum(1 for r in recommendations if "risk" in r.get("risk_note", "").lower() or r["action"] == "HOLD") / len(recommendations)

    return {
        "total_runs": len(runs),
        "total_recommendations": len(recommendations),
        "buy_count": buy_count,
        "sell_count": sell_count,
        "hold_count": hold_count,
        "avg_confidence": round(avg_conf, 2),
        "risk_block_rate": round(risk_block_rate, 2),
        "paper_trades": len(trades),
    }