from __future__ import annotations

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

from app.schemas.models import (
    AnalystOutput,
    DebateOutput,
    TraderOutput,
    RiskOutput,
)
from app.services.market_service import fetch_snapshot
from app.services.llm_router import chat_json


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


def market_node(state: GraphState) -> GraphState:
    holding = state["holding"]
    snapshot = fetch_snapshot(holding["symbol"], holding["exchange"])
    state["market"] = snapshot
    if snapshot.get("error"):
        state["error"] = snapshot["error"]
    return state


def fundamental_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    m = state["market"]
    h = state["holding"]
    system = """
You are a fundamental stock analyst.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
Analyze this holding using available market context.

Holding:
{h}

Market Snapshot:
{m}

Return JSON with:
role, summary, signal, confidence, reasons
"""
    fallback = {
        "role": "fundamental_analyst",
        "summary": "No strong fundamental edge from current market snapshot.",
        "signal": "neutral",
        "confidence": 55,
        "reasons": ["Fallback used or insufficient evidence."],
    }
    out = chat_json(system, user, AnalystOutput, fallback)
    state["fundamental"] = out.model_dump()
    return state


def technical_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    m = state["market"]
    system = """
You are a technical analyst agent.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
Analyze the technical state of this stock.

Market Snapshot:
{m}

Return JSON with:
role, summary, signal, confidence, reasons
"""
    fallback = {
        "role": "technical_analyst",
        "summary": "Neutral technical posture.",
        "signal": "neutral",
        "confidence": 55,
        "reasons": ["Fallback used or insufficient evidence."],
    }
    out = chat_json(system, user, AnalystOutput, fallback)
    state["technical"] = out.model_dump()
    return state


def news_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    m = state["market"]
    system = """
You are a news analyst for retail investing.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
There is no external news API connected in this demo version.
Use the market context and give a cautious news-risk summary.
Do not hallucinate breaking news.

Market Snapshot:
{m}

Return JSON with:
role, summary, signal, confidence, reasons
"""
    fallback = {
        "role": "news_analyst",
        "summary": "No live news feed is connected in this version.",
        "signal": "neutral",
        "confidence": 50,
        "reasons": ["No external news source attached."],
    }
    out = chat_json(system, user, AnalystOutput, fallback)
    state["news"] = out.model_dump()
    return state


def sentiment_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    m = state["market"]
    system = """
You are a sentiment analyst for retail investing.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
There is no external social sentiment feed connected in this demo version.
Infer only a cautious sentiment read from the market context.

Market Snapshot:
{m}

Return JSON with:
role, summary, signal, confidence, reasons
"""
    fallback = {
        "role": "sentiment_analyst",
        "summary": "No live sentiment feed is connected in this version.",
        "signal": "neutral",
        "confidence": 50,
        "reasons": ["No external sentiment source attached."],
    }
    out = chat_json(system, user, AnalystOutput, fallback)
    state["sentiment"] = out.model_dump()
    return state


def bull_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    system = """
You are the Bull Researcher.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
Act as the bullish researcher.

Fundamental:
{state['fundamental']}

Technical:
{state['technical']}

News:
{state['news']}

Sentiment:
{state['sentiment']}

Return JSON with:
role, stance, arguments
"""
    fallback = {
        "role": "bull_researcher",
        "stance": "BUY",
        "arguments": ["Bullish case not available; defaulting to evidence-based optimism."],
    }
    out = chat_json(system, user, DebateOutput, fallback)
    state["bull"] = out.model_dump()
    return state


def bear_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    system = """
You are the Bear Researcher.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No backticks
- No extra text
- JSON must strictly follow schema
"""
    user = f"""
Act as the bearish researcher.

Fundamental:
{state['fundamental']}

Technical:
{state['technical']}

News:
{state['news']}

Sentiment:
{state['sentiment']}

Return JSON with:
role, stance, arguments
"""
    fallback = {
        "role": "bear_researcher",
        "stance": "HOLD",
        "arguments": ["Bearish case not available; defaulting to caution."],
    }
    out = chat_json(system, user, DebateOutput, fallback)
    state["bear"] = out.model_dump()
    return state


def trader_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    system = """
You are a professional quantitative trader agent.

CRITICAL RULES:
- Return ONLY valid JSON
- No markdown
- No explanations
- No comments
- No extra text
- Output must be parsable using json.loads()

You MUST ALWAYS provide:
- entry_low
- entry_high
- stop_loss
- target

NEVER return null for those fields unless action is HOLD.

Numerical values must be realistic market prices.
"""
    user = f"""
Analyze this stock and produce a final trading decision.

Market Snapshot:
{state['market']}

Fundamental Analysis:
{state['fundamental']}

Technical Analysis:
{state['technical']}

Bull Research:
{state['bull']}

Bear Research:
{state['bear']}

Return EXACTLY this JSON format:

{{
  "action": "BUY",
  "confidence": 75,
  "entry_low": 3700,
  "entry_high": 3750,
  "stop_loss": 3650,
  "target": 3920,
  "reason": [
    "reason1",
    "reason2"
  ]
}}

Rules:
- confidence must be between 0 and 100
- entry_low < entry_high
- stop_loss < entry_low
- target > entry_high
- if action is HOLD then set all price fields to null
"""
    fallback = {
        "action": "HOLD",
        "confidence": 50,
        "entry_low": None,
        "entry_high": None,
        "stop_loss": None,
        "target": None,
        "reason": ["Fallback used or insufficient evidence."],
    }
    out = chat_json(system, user, TraderOutput, fallback)
    state["trader"] = out.model_dump()
    return state


def risk_node(state: GraphState) -> GraphState:
    if state.get("error"):
        state["risk"] = {
            "allowed": False,
            "final_action": "HOLD",
            "reason": f"safe fallback: {state['error']}",
        }
        return state

    m = state["market"]
    t = state["trader"]

    rsi = float(m.get("rsi") or 50)
    action = t["action"]
    confidence = float(t["confidence"])

    if rsi >= 72:
        state["risk"] = {
            "allowed": True,
            "final_action": "HOLD",
            "reason": f"RSI is high ({rsi:.2f}); avoid chasing an extended move.",
        }
    elif confidence < 55:
        state["risk"] = {
            "allowed": True,
            "final_action": "HOLD",
            "reason": f"Confidence too low ({confidence:.1f}); stay cautious.",
        }
    else:
        state["risk"] = {
            "allowed": True,
            "final_action": action,
            "reason": "Risk checks passed.",
        }
    return state


def finalize_node(state: GraphState) -> GraphState:
    if state.get("error"):
        state["final"] = {
            "action": "HOLD",
            "confidence": 0,
            "entry_low": None,
            "entry_high": None,
            "stop_loss": None,
            "target": None,
            "reason": [state["error"]],
            "risk_note": "safe fallback",
            "approval_status": "pending",
        }
        return state

    t = state["trader"]
    r = state["risk"]
    m = state["market"]

    state["final"] = {
        "symbol": state["holding"]["symbol"],
        "exchange": state["holding"]["exchange"],
        "action": r["final_action"],
        "confidence": t["confidence"],
        "entry_low": t["entry_low"],
        "entry_high": t["entry_high"],
        "stop_loss": t["stop_loss"],
        "target": t["target"],
        "reason": t["reason"],
        "risk_note": r["reason"],
        "approval_status": "pending",
        "market_rsi": m.get("rsi"),
        "market_trend": m.get("trend"),
    }
    return state


def build_graph():
    g = StateGraph(GraphState)
    g.add_node("market", market_node)
    g.add_node("fundamental", fundamental_node)
    g.add_node("technical", technical_node)
    g.add_node("news", news_node)
    g.add_node("sentiment", sentiment_node)
    g.add_node("bull", bull_node)
    g.add_node("bear", bear_node)
    g.add_node("trader", trader_node)
    g.add_node("risk", risk_node)
    g.add_node("finalize", finalize_node)

    g.add_edge(START, "market")
    g.add_edge("market", "fundamental")
    g.add_edge("fundamental", "technical")
    g.add_edge("technical", "news")
    g.add_edge("news", "sentiment")
    g.add_edge("sentiment", "bull")
    g.add_edge("bull", "bear")
    g.add_edge("bear", "trader")
    g.add_edge("trader", "risk")
    g.add_edge("risk", "finalize")
    g.add_edge("finalize", END)
    return g.compile()


GRAPH = build_graph()


def run_symbol_pipeline(portfolio: dict, holding: dict) -> dict:
    state = {
        "portfolio_id": portfolio["portfolio_id"],
        "portfolio": portfolio,
        "holding": holding,
    }
    result = GRAPH.invoke(state)
    return result