from __future__ import annotations

import json
import uuid
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone

STORE_PATH = Path("data/runtime/runtime_store.json")
LOCK = Lock()


def _default_state() -> dict:
    return {
        "portfolios": {},
        "runs": {},
        "paper_trades": {},
        "audit": [],
    }


def _ensure_store() -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        with STORE_PATH.open("w", encoding="utf-8") as f:
            json.dump(_default_state(), f, indent=2)


def load_state() -> dict:
    _ensure_store()
    with LOCK:
        with STORE_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)


def save_state(state: dict) -> None:
    _ensure_store()
    with LOCK:
        with STORE_PATH.open("w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)


def new_id() -> str:
    return str(uuid.uuid4())


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def add_audit(event_type: str, data: dict) -> None:
    state = load_state()
    state["audit"].append(
        {"time": now_iso(), "event_type": event_type, "data": data}
    )
    save_state(state)


def save_portfolio(payload: dict) -> dict:
    state = load_state()
    portfolio_id = new_id()
    record = {
        **payload,
        "portfolio_id": portfolio_id,
        "created_at": now_iso(),
    }
    state["portfolios"][portfolio_id] = record
    save_state(state)
    add_audit("portfolio_saved", {"portfolio_id": portfolio_id})
    return record


def get_portfolio(portfolio_id: str) -> dict | None:
    state = load_state()
    return state["portfolios"].get(portfolio_id)


def list_portfolios() -> list[dict]:
    state = load_state()
    return list(state["portfolios"].values())


def update_portfolio(portfolio_id: str, cash_balance: float, holdings: list[dict]) -> dict | None:
    state = load_state()
    portfolio = state["portfolios"].get(portfolio_id)
    if not portfolio:
        return None
    portfolio["cash_balance"] = cash_balance
    portfolio["holdings"] = holdings
    save_state(state)
    add_audit("portfolio_updated", {"portfolio_id": portfolio_id})
    return portfolio


def save_run(portfolio_id: str, recommendations: list[dict]) -> dict:
    state = load_state()
    run_id = new_id()
    record = {
        "run_id": run_id,
        "portfolio_id": portfolio_id,
        "recommendations": recommendations,
        "created_at": now_iso(),
    }
    state["runs"][run_id] = record
    save_state(state)
    add_audit("pipeline_run_saved", {"run_id": run_id, "portfolio_id": portfolio_id})
    return record


def get_run(run_id: str) -> dict | None:
    state = load_state()
    return state["runs"].get(run_id)


def save_paper_trade(run_id: str, symbol: str, action: str, quantity: int, price: float | None) -> dict:
    state = load_state()
    trade_id = new_id()
    trade = {
        "trade_id": trade_id,
        "run_id": run_id,
        "symbol": symbol,
        "action": action,
        "quantity": quantity,
        "price": price,
        "status": "executed",
        "created_at": now_iso(),
    }
    state["paper_trades"][trade_id] = trade
    save_state(state)
    add_audit("paper_trade_saved", trade)
    return trade


def list_trades() -> list[dict]:
    state = load_state()
    return list(state["paper_trades"].values())