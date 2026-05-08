from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf
from typing import Dict


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def rule_signals(df: pd.DataFrame) -> pd.Series:
    # signal: 1 -> long, 0 -> no position
    df = df.copy()
    df["ma20"] = df["Close"].rolling(20).mean()
    df["rsi"] = compute_rsi(df["Close"], 14)
    df = df.dropna()
    signal = ((df["Close"] >= df["ma20"]) & (df["rsi"] < 70)).astype(int)
    return signal, df


def evaluate_symbol(symbol: str, exchange_suffix: str = ".NS") -> Dict:
    ticker = yf.Ticker(symbol + exchange_suffix)
    hist = ticker.history(period="1y", interval="1d")
    if hist.empty or len(hist) < 60:
        return {"symbol": symbol, "error": "insufficient data"}

    signal, df = rule_signals(hist)
    # compute next-day returns
    df["next_ret"] = df["Close"].pct_change().shift(-1)
    trades = df[signal == 1]
    avg_ret = float(trades["next_ret"].mean() or 0) * 100
    win_rate = float((trades["next_ret"] > 0).mean() or 0) * 100
    cum_ret = (1 + (trades["next_ret"].fillna(0))).prod() - 1

    return {
        "symbol": symbol,
        "signals": int(signal.sum()),
        "avg_next_day_return_pct": round(avg_ret, 3),
        "win_rate_pct": round(win_rate, 1),
        "cumulative_return_pct": round(float(cum_ret * 100), 2),
    }


def main():
    portfolio = ["TCS", "INFY", "RELIANCE"]
    results = []
    for s in portfolio:
        try:
            res = evaluate_symbol(s)
        except Exception as e:
            res = {"symbol": s, "error": str(e)}
        results.append(res)

    df = pd.DataFrame(results)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
