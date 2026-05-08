from __future__ import annotations

import time
from fastapi import APIRouter, HTTPException

from app.store.runtime_store import get_portfolio, save_run
from agents.graph import run_symbol_pipeline

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/run/{portfolio_id}")
def run_pipeline(portfolio_id: str):
    portfolio = get_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    results = []
    for holding in portfolio["holdings"]:
        start = time.perf_counter()
        graph_result = run_symbol_pipeline(portfolio, holding)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        final = graph_result["final"]
        final["latency_ms"] = elapsed_ms
        final["model_used"] = "groq->ollama fallback"
        results.append(final)

    run = save_run(portfolio_id, results)
    return run


@router.get("/run/{run_id}")
def get_run(run_id: str):
    from app.store.runtime_store import get_run as _get_run
    item = _get_run(run_id)
    if not item:
        raise HTTPException(status_code=404, detail="Run not found")
    return item


@router.get("/evaluation/summary")
def evaluation_summary():
    from app.services.evaluation_service import summarize_system
    return summarize_system()