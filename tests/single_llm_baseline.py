from __future__ import annotations

import time
from typing import Any

import sys
from pathlib import Path

# ensure project root is on sys.path for local imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.llm_router import chat_json
from app.schemas.models import AnalystOutput


def single_llm_test(iterations: int = 5):
    latencies = []
    successes = 0
    for i in range(iterations):
        system = "You are a succinct analyst. Return JSON with role,summary,signal,confidence,reasons"
        user = "Provide a neutral analysis of a generic stock given this small context: {'latest': 100, 'ma20': 98, 'rsi': 45}"
        start = time.perf_counter()
        out = chat_json(system, user, AnalystOutput, fallback={
            "role": "analyst",
            "summary": "fallback",
            "signal": "neutral",
            "confidence": 50,
            "reasons": ["fallback"],
        })
        elapsed = time.perf_counter() - start
        latencies.append(elapsed)
        data = out.model_dump()
        ok = data.get("summary") != "fallback"
        successes += 1 if ok else 0
        print(f"Iter {i+1}: {elapsed:.2f}s, summary_len={len(str(data.get('summary', '')))}")

    print(f"Avg latency: {sum(latencies)/len(latencies):.2f}s, success_rate: {successes}/{iterations}")


if __name__ == "__main__":
    single_llm_test(5)
