from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.store.runtime_store import get_run, save_paper_trade, list_trades

router = APIRouter(prefix="/paper", tags=["paper"])


@router.post("/confirm/{run_id}/{symbol}")
def confirm_paper_trade(run_id: str, symbol: str, quantity: int = 1):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    rec = next((r for r in run["recommendations"] if r["symbol"] == symbol), None)
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    price = rec.get("entry_high") or rec.get("entry_low")
    trade = save_paper_trade(run_id, symbol, rec["action"], quantity, price)
    return trade


@router.get("/list")
def trades_list():
    return list_trades()