from __future__ import annotations

import io
import pandas as pd

from app.schemas.models import PortfolioInput, Holding


REQUIRED_COLUMNS = {"symbol", "exchange", "quantity", "average_buy_price"}


def parse_portfolio_csv(file_bytes: bytes, portfolio_name: str, cash_balance: float, portfolio_mode: str, base_currency: str) -> dict:
    df = pd.read_csv(io.BytesIO(file_bytes))
    df.columns = [c.strip().lower() for c in df.columns]

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required CSV columns: {sorted(missing)}")

    holdings = []
    for _, row in df.iterrows():
        exchange = str(row["exchange"]).upper().strip()
        if exchange not in {"NSE", "BSE"}:
            raise ValueError(f"Invalid exchange '{exchange}'. Use NSE or BSE only.")

        holdings.append(
            Holding(
                symbol=str(row["symbol"]).upper().strip(),
                exchange=exchange,
                quantity=int(row["quantity"]),
                average_buy_price=float(row["average_buy_price"]),
                isin=str(row["isin"]).strip() if "isin" in df.columns and pd.notna(row.get("isin")) else None,
                asset_class=str(row["asset_class"]).strip() if "asset_class" in df.columns and pd.notna(row.get("asset_class")) else "equity",
                target_weight=float(row["target_weight"]) if "target_weight" in df.columns and pd.notna(row.get("target_weight")) else None,
            )
        )

    payload = PortfolioInput(
        portfolio_name=portfolio_name,
        cash_balance=cash_balance,
        portfolio_mode=portfolio_mode,
        base_currency=base_currency,
        holdings=holdings,
    )
    return payload.model_dump()