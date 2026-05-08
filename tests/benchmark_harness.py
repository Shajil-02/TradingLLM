from __future__ import annotations

import sys
import time
import csv
import re
from pathlib import Path
from statistics import mean
from typing import Any

# ensure project root on path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.market_service import fetch_snapshot
from app.services.llm_router import chat_json
from app.services.portfolio_service import parse_portfolio_csv
from app.store.runtime_store import save_portfolio
from app.schemas.models import TraderOutput, AnalystOutput
from agents.graph import run_symbol_pipeline


SAMPLE_CSV = Path("data/samples/sample_portfolio.csv")


def rule_system_decision(snapshot: dict) -> dict:
    rsi = float(snapshot.get("rsi") or 50)
    if rsi < 30:
        action = "BUY"
    elif rsi > 70:
        action = "SELL"
    else:
        action = "HOLD"
    return {"action": action, "confidence": None, "reason": [f"RSI={rsi:.2f}"]}


def single_llm_decision(snapshot: dict) -> tuple[dict, float, bool]:
    system = "You are a trader. Return EXACT JSON matching TraderOutput: action, confidence, entry_low, entry_high, stop_loss, target, reason"
    user = f"Market snapshot: {snapshot}\nReturn JSON with action/confidence/entry_low/entry_high/stop_loss/target/reason"
    start = time.perf_counter()
    out = chat_json(system, user, TraderOutput, fallback={
        "action": "HOLD",
        "confidence": 50,
        "entry_low": None,
        "entry_high": None,
        "stop_loss": None,
        "target": None,
        "reason": ["fallback"],
    })
    latency = time.perf_counter() - start
    data = out.model_dump()
    # detect fallback by simple heuristic
    fallback_used = any("fallback" in str(x).lower() for x in data.get("reason", []))
    return data, latency, fallback_used


def multi_agent_decision(portfolio: dict, holding: dict) -> tuple[dict, float, dict]:
    start = time.perf_counter()
    result = run_symbol_pipeline(portfolio, holding)
    elapsed = time.perf_counter() - start
    final = result.get("final", {})
    # gather diagnostics
    trader = result.get("trader", {})
    risk = result.get("risk", {})
    bull = result.get("bull", {})
    bear = result.get("bear", {})
    diag = {
        "trader_action": trader.get("action") if isinstance(trader, dict) else None,
        "risk_final_action": risk.get("final_action") if isinstance(risk, dict) else None,
        "bull_args": bull.get("arguments") if isinstance(bull, dict) else [],
        "bear_args": bear.get("arguments") if isinstance(bear, dict) else [],
    }
    return final, elapsed, diag


def extract_numbers(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"[-+]?[0-9]*\.?[0-9]+", s)]


def compare_reasons_to_snapshot(reasons: list[str], snapshot: dict) -> float:
    # heuristic: check if any numeric mention matches snapshot rsi or price within 1%
    rsi = float(snapshot.get("rsi") or 0)
    price = float(snapshot.get("latest") or 0)
    matches = 0
    total = 0
    for r in reasons:
        total += 1
        nums = extract_numbers(r)
        ok = False
        for n in nums:
            if price and abs(n - price) / max(price, 1) < 0.02:
                ok = True
            if rsi and abs(n - rsi) / max(rsi, 1) < 0.05:
                ok = True
        if ok:
            matches += 1
    return (matches / total) if total else 0.0


def jaccard(a: list[str], b: list[str]) -> float:
    sa = set(k.lower() for k in a)
    sb = set(k.lower() for k in b)
    if not sa and not sb:
        return 1.0
    inter = sa & sb
    uni = sa | sb
    return len(inter) / len(uni) if uni else 0.0


def run_benchmark(iters: int = 5, out_csv: str = "bench_results.csv"):
    # parse portfolio payload
    raw = SAMPLE_CSV.read_bytes()
    payload = parse_portfolio_csv(raw, portfolio_name="bench", cash_balance=100000, portfolio_mode="paper", base_currency="INR")
    # persist portfolio so it has a portfolio_id required by run_symbol_pipeline
    portfolio_record = save_portfolio(payload)
    holdings = portfolio_record["holdings"]

    rows = []
    for it in range(iters):
        for h in holdings:
            symbol = h["symbol"]
            exchange = h["exchange"]
            snapshot = fetch_snapshot(symbol, exchange)

            # Rule
            r = rule_system_decision(snapshot)
            rows.append({"iter": it, "system": "rule", "symbol": symbol, "action": r["action"], "confidence": r["confidence"], "latency": 0.0, "fallback": False, "reason_match_score": compare_reasons_to_snapshot(r.get("reason", []), snapshot) if r.get("reason") else 0.0, "debate_jaccard": None, "risk_overrode": False})

            # Single-LLM
            single_out, lat, fb = single_llm_decision(snapshot)
            rows.append({"iter": it, "system": "single_llm", "symbol": symbol, "action": single_out.get("action"), "confidence": single_out.get("confidence"), "latency": lat, "fallback": fb, "reason_match_score": compare_reasons_to_snapshot(single_out.get("reason", []), snapshot) if single_out.get("reason") else 0.0, "debate_jaccard": None, "risk_overrode": False})

            # Multi-agent
            try:
                final, elapsed, diag = multi_agent_decision(portfolio_record, h)
            except Exception as e:
                # record failure and continue
                rows.append({"iter": it, "system": "multi_agent", "symbol": symbol, "action": None, "confidence": None, "latency": 0.0, "fallback": True, "reason_match_score": 0.0, "debate_jaccard": None, "risk_overrode": False})
                continue
            # determine risk override
            risk_overrode = diag.get("trader_action") and (diag.get("trader_action") != diag.get("risk_final_action"))
            # debate diversity (1 - jaccard) higher means more diverse
            bull_args = diag.get("bull_args") or []
            bear_args = diag.get("bear_args") or []
            j = jaccard(bull_args, bear_args)
            rows.append({"iter": it, "system": "multi_agent", "symbol": symbol, "action": final.get("action"), "confidence": final.get("confidence"), "latency": elapsed, "fallback": any("fallback" in str(x).lower() for x in final.get("reason", [])), "reason_match_score": compare_reasons_to_snapshot(final.get("reason", []), snapshot) if final.get("reason") else 0.0, "debate_jaccard": j, "risk_overrode": risk_overrode})

    # write CSV
    keys = ["iter", "system", "symbol", "action", "confidence", "latency", "fallback", "reason_match_score", "debate_jaccard", "risk_overrode"]
    with open(out_csv, "w", newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k) for k in keys})

    # print summary
    print(f"Wrote {out_csv} with {len(rows)} rows")
    # basic aggregates
    import pandas as pd

    df = pd.DataFrame(rows)
    summary = []
    for system in df["system"].unique():
        sub = df[df["system"] == system]
        summary.append({
            "system": system,
            "avg_latency_s": round(sub["latency"].mean(), 3),
            "fallback_rate": round(sub["fallback"].mean() if len(sub) else 0, 3),
            "avg_reason_match": round(sub["reason_match_score"].mean(), 3),
            "risk_override_rate": round(sub["risk_overrode"].mean() if "risk_overrode" in sub else 0, 3),
        })
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    run_benchmark(iters=5, out_csv="bench_results.csv")
