from __future__ import annotations

import pandas as pd
import yfinance as yf


def _symbol_suffix(exchange: str) -> str:
    exchange = exchange.upper()
    if exchange == "NSE":
        return ".NS"
    if exchange == "BSE":
        return ".BO"
    return ""


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()

    loss_last = loss.iloc[-1]
    gain_last = gain.iloc[-1]
    if pd.isna(loss_last) or loss_last == 0:
        return 100.0

    rs = gain_last / loss_last
    return float(100 - (100 / (1 + rs)))


def fetch_snapshot(symbol: str, exchange: str) -> dict:
    ticker_symbol = f"{symbol}{_symbol_suffix(exchange)}"
    ticker = yf.Ticker(ticker_symbol)
    hist = ticker.history(period="6mo", interval="1d")

    if hist.empty or len(hist) < 20:
        return {
            "symbol": symbol,
            "exchange": exchange,
            "error": f"insufficient market data for {ticker_symbol}",
        }

    close = hist["Close"].dropna()
    volume = hist["Volume"].dropna()

    latest = float(close.iloc[-1])
    ma20 = float(close.tail(20).mean())
    rsi = compute_rsi(close.tail(30))
    volume_avg = float(volume.tail(20).mean()) if not volume.empty else None
    trend = "bullish" if latest >= ma20 else "bearish"

    return {
        "symbol": symbol,
        "exchange": exchange,
        "latest": latest,
        "ma20": ma20,
        "rsi": rsi,
        "volume_avg": volume_avg,
        "trend": trend,
        "error": None,
    }