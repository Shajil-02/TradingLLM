from typing import TypedDict, Literal
from pydantic import BaseModel, Field


class Holding(BaseModel):
    symbol: str
    exchange: Literal["NSE", "BSE"]
    quantity: int = Field(gt=0)
    average_buy_price: float = Field(gt=0)
    isin: str | None = None
    asset_class: str = "equity"
    target_weight: float | None = None


class PortfolioInput(BaseModel):
    portfolio_name: str
    cash_balance: float = Field(ge=0)
    portfolio_mode: Literal["paper", "demo", "live"] = "paper"
    base_currency: str = "INR"
    holdings: list[Holding]


class PortfolioRecord(PortfolioInput):
    portfolio_id: str
    created_at: str


class MarketSnapshot(BaseModel):
    symbol: str
    exchange: str
    latest: float | None = None
    ma20: float | None = None
    rsi: float | None = None
    volume_avg: float | None = None
    trend: str | None = None
    error: str | None = None


class AnalystOutput(BaseModel):
    role: str
    summary: str
    signal: Literal["bullish", "bearish", "neutral"]
    confidence: float = Field(ge=0, le=100)
    reasons: list[str]


class DebateOutput(BaseModel):
    role: str
    stance: Literal["BUY", "SELL", "HOLD"]
    arguments: list[str]


class TraderOutput(BaseModel):
    action: Literal["BUY", "SELL", "HOLD"]
    confidence: float = Field(ge=0, le=100)
    entry_low: float | None = None
    entry_high: float | None = None
    stop_loss: float | None = None
    target: float | None = None
    reason: list[str]


class RiskOutput(BaseModel):
    allowed: bool
    final_action: Literal["BUY", "SELL", "HOLD"]
    reason: str


class Recommendation(BaseModel):
    portfolio_id: str
    symbol: str
    exchange: str
    action: Literal["BUY", "SELL", "HOLD"]
    confidence: float
    entry_low: float | None = None
    entry_high: float | None = None
    stop_loss: float | None = None
    target: float | None = None
    reason: list[str]
    risk_note: str
    approval_status: Literal["pending", "approved", "rejected"] = "pending"
    model_used: str | None = None
    latency_ms: int | None = None


class PipelineRun(BaseModel):
    run_id: str
    portfolio_id: str
    recommendations: list[Recommendation]
    created_at: str


class GraphState(TypedDict, total=False):
    portfolio_id: str
    portfolio: dict
    holding: dict
    market: dict
    fundamental: dict
    technical: dict
    news: dict
    sentiment: dict
    bull: dict
    bear: dict
    trader: dict
    risk: dict
    final: dict
    error: str