from __future__ import annotations

from app.store.runtime_store import save_paper_trade, get_run


def approve_paper_trade(run_id: str, symbol: str, quantity: int = 1) -> dict:
    run = get_run(run_id)
    if not run:
        raise ValueError("Run not found")

    rec = next((r for r in run["recommendations"] if r["symbol"] == symbol), None)
    if not rec:
        raise ValueError("Recommendation not found for symbol")

    action = rec["action"]
    price = rec.get("entry_high") or rec.get("entry_low")
    return save_paper_trade(run_id, symbol, action, quantity, price)