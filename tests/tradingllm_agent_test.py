from __future__ import annotations

import sys
import time
import requests
from pathlib import Path

# ensure project root on sys.path so local imports and startup can find modules if needed
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


BASE = "http://localhost:8000"


def upload_portfolio(csv_path: str) -> dict:
    files = {
        "file": (Path(csv_path).name, open(csv_path, "rb"), "text/csv"),
    }
    data = {
        "portfolio_name": "sample-run",
        "cash_balance": 100000,
        "portfolio_mode": "paper",
        "base_currency": "INR",
    }
    r = requests.post(f"{BASE}/portfolio/upload-csv", data=data, files=files)
    r.raise_for_status()
    return r.json()


def run_pipeline(portfolio_id: str) -> dict:
    start = time.perf_counter()
    r = requests.post(f"{BASE}/pipeline/run/{portfolio_id}")
    elapsed = time.perf_counter() - start
    r.raise_for_status()
    payload = r.json()
    payload["elapsed_seconds"] = elapsed
    return payload


def main():
    csv = Path("data/samples/sample_portfolio.csv")
    if not csv.exists():
        print("sample CSV not found")
        return
    print("Uploading portfolio...")
    p = upload_portfolio(str(csv))
    print("Saved portfolio id:", p["portfolio_id"])
    print("Running pipeline...")
    res = run_pipeline(p["portfolio_id"])
    print("Run elapsed (s):", round(res.get("elapsed_seconds", 0), 2))
    print("Recommendations:")
    for r in res.get("recommendations", []):
        print(r)


if __name__ == "__main__":
    main()
