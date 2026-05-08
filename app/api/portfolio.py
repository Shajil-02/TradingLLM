from __future__ import annotations

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Body

from app.services.portfolio_service import parse_portfolio_csv
from app.store.runtime_store import save_portfolio, get_portfolio, list_portfolios, update_portfolio

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.post("/upload-csv")
async def upload_csv(
    portfolio_name: str = Form(...),
    cash_balance: float = Form(0),
    portfolio_mode: str = Form("paper"),
    base_currency: str = Form("INR"),
    file: UploadFile = File(...),
):
    try:
        raw = await file.read()
        payload = parse_portfolio_csv(
            raw,
            portfolio_name=portfolio_name,
            cash_balance=cash_balance,
            portfolio_mode=portfolio_mode,
            base_currency=base_currency,
        )
        record = save_portfolio(payload)
        return record
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/list")
def portfolio_list():
    return list_portfolios()


@router.get("/{portfolio_id}")
def portfolio_get(portfolio_id: str):
    item = get_portfolio(portfolio_id)
    if not item:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return item


@router.put("/{portfolio_id}")
def portfolio_update(portfolio_id: str, payload: dict = Body(...)):
    cash_balance = payload.get("cash_balance")
    holdings = payload.get("holdings")
    if cash_balance is None or holdings is None:
        raise HTTPException(status_code=400, detail="cash_balance and holdings are required")
    updated = update_portfolio(portfolio_id, float(cash_balance), holdings)
    if not updated:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return updated