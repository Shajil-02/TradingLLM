# Multi-Agent Pipeline Guide

Deep dive into the LangGraph-based multi-agent orchestration system powering TradingLLM Agent.

## Pipeline Overview

The system uses **LangGraph** to orchestrate 10 specialized AI agents in a sequential pipeline. Each agent contributes a specific analysis perspective, and the final output is a risk-managed trading recommendation.

### Pipeline Flow

```
START
  │
  ▼
┌──────────────────────┐
│  1. Market Node      │  Fetches real-time data (price, MA20, RSI, volume, trend)
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  2. Fundamental      │  Analyzes company fundamentals from market context
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  3. Technical        │  Evaluates technical indicators and chart patterns
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  4. News Analyst     │  Cautious news-risk summary (no live feed in demo)
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  5. Sentiment        │  Market sentiment inference from available data
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  6. Bull Researcher  │  Presents bullish arguments from all analysis
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  7. Bear Researcher  │  Presents bearish arguments from all analysis
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  8. Trader           │  Synthesizes into BUY/SELL/HOLD with entry/exit/target
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  9. Risk Manager     │  Safety filters: RSI ≥ 72 → HOLD, confidence < 55% → HOLD
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ 10. Finalize         │  Builds final recommendation record
└──────────┬───────────┘
           ▼
          END
```

## Node Details

### 1. Market Node

**Purpose**: Fetch real-time market data via yfinance.

**Process**:
- Downloads 6-month daily history for `{SYMBOL}.NS` or `{SYMBOL}.BO`
- Requires minimum 20 data points
- Calculates: latest price, MA20, RSI (14-period), average volume (20-day), trend

**Output** (`MarketSnapshot`):
```python
{
    "symbol": "TCS", "exchange": "NSE",
    "latest": 2435.40, "ma20": 2505.72,
    "rsi": 31.86, "volume_avg": 1250000.0,
    "trend": "bearish",  # bullish if latest >= ma20
    "error": None
}
```

**Error Handling**: If insufficient data, sets `state["error"]` which causes all downstream nodes to skip LLM calls and produce a safe HOLD.

---

### 2–5. Analyst Nodes (Fundamental, Technical, News, Sentiment)

**Purpose**: Each provides a domain-specific analysis perspective.

**LLM Call Pattern** (same for all four):
1. System prompt defines the analyst role + JSON-only output rules
2. User prompt provides market snapshot + holding context
3. `chat_json()` calls Groq → Ollama → fallback
4. Result validated against `AnalystOutput` Pydantic model

**Output** (`AnalystOutput`):
```python
{
    "role": "fundamental_analyst",   # or technical_, news_, sentiment_
    "summary": "Analysis summary text",
    "signal": "bullish",             # bullish | bearish | neutral
    "confidence": 75,                # 0-100
    "reasons": ["Reason 1", "Reason 2"]
}
```

**Fallback** (if LLM fails): neutral signal, 55% confidence, "Fallback used" reason.

**Notes**:
- News and Sentiment nodes currently have no external feeds connected — they infer from market context only
- Future enhancement: connect to financial news APIs and social sentiment feeds

---

### 6–7. Debate Nodes (Bull, Bear)

**Purpose**: Generate opposing arguments to enrich the Trader's decision.

**Input**: All four analyst outputs (fundamental, technical, news, sentiment).

**Output** (`DebateOutput`):
```python
# Bull Researcher
{"role": "bull_researcher", "stance": "BUY", "arguments": ["Reason 1", "Reason 2"]}

# Bear Researcher
{"role": "bear_researcher", "stance": "HOLD", "arguments": ["Caution 1", "Caution 2"]}
```

The debate pattern ensures the Trader sees both sides before making a decision.

---

### 8. Trader Node

**Purpose**: Synthesize all inputs into a final trading decision with precise price levels.

**Input**: Market snapshot + all analyst outputs + bull/bear debate arguments.

**Output** (`TraderOutput`):
```python
{
    "action": "BUY",              # BUY | SELL | HOLD
    "confidence": 75.0,           # 0-100
    "entry_low": 2300.0,          # Entry price range low
    "entry_high": 2400.0,         # Entry price range high
    "stop_loss": 2250.0,          # Risk management level
    "target": 2550.0,             # Profit target
    "reason": ["Oversold RSI", "Price below MA20"]
}
```

**Constraints enforced by prompt**:
- `entry_low < entry_high`
- `stop_loss < entry_low`
- `target > entry_high`
- All price fields `null` for HOLD action

---

### 9. Risk Manager Node

**Purpose**: Apply deterministic safety filters before final output.

**Rules** (no LLM call — pure logic):

| Condition | Result |
|-----------|--------|
| RSI ≥ 72 | Force HOLD — "avoid chasing an extended move" |
| Confidence < 55% | Force HOLD — "stay cautious" |
| Market data error | Force HOLD — "safe fallback" |
| All checks pass | Preserve Trader's action |

**Output** (`RiskOutput`):
```python
{"allowed": True, "final_action": "BUY", "reason": "Risk checks passed."}
```

---

### 10. Finalize Node

**Purpose**: Assemble the complete recommendation record.

Combines Trader's output + Risk Manager's decision + market metadata into the final `Recommendation` dict that gets stored in the pipeline run.

---

## GraphState

```python
class GraphState(TypedDict, total=False):
    portfolio_id: str        # Portfolio UUID
    portfolio: dict          # Full portfolio object
    holding: dict            # Current holding being analyzed
    market: dict             # MarketSnapshot
    fundamental: dict        # AnalystOutput
    technical: dict          # AnalystOutput
    news: dict               # AnalystOutput
    sentiment: dict          # AnalystOutput
    bull: dict               # DebateOutput
    bear: dict               # DebateOutput
    trader: dict             # TraderOutput
    risk: dict               # RiskOutput
    final: dict              # Final Recommendation
    error: str               # Error message (if any)
```

State flows through all nodes sequentially. Each node reads upstream state and adds its output.

## LLM Integration

### `chat_json()` Function

Used by all LLM-calling nodes (fundamental through bear):

```python
chat_json(system_prompt, user_prompt, PydanticModel, fallback_dict) -> PydanticModel
```

1. Calls primary LLM (Groq)
2. If Groq fails → calls fallback LLM (Ollama)
3. If both fail → returns fallback dict as validated model
4. Parses JSON from response, validates against Pydantic model
5. Pipeline never halts on LLM failure

## Error Handling

### Graceful Degradation Principle

The pipeline never crashes. Error flow:

```
Market data fetch fails
  → state["error"] set
  → All downstream nodes check state.get("error") and skip LLM calls
  → Finalize creates HOLD recommendation with error message
  → Pipeline returns safe output
```

LLM call fails:
```
Groq fails → Try Ollama → Both fail → Use hardcoded fallback
  → Pipeline continues with reduced confidence
  → Risk node likely forces HOLD due to low confidence
```

## Performance

| Component | Typical Latency |
|-----------|:--------------:|
| Market Node (yfinance) | 500ms – 1s |
| Each LLM Node (Groq) | 800ms – 1.5s |
| Trader Node (synthesis) | 1s – 1.5s |
| Risk + Finalize | < 100ms |
| **Total per holding** | **3–8s** |

Factors: LLM provider speed, network latency, market data availability, model size.

## Extending the Pipeline

### Add a New Analysis Agent

1. Create node function in `agents/graph.py` following the pattern
2. Add output model in `app/schemas/models.py` (or reuse `AnalystOutput`)
3. Add node and edges in `build_graph()`:
   ```python
   g.add_node("new_analyst", new_analyst_node)
   g.add_edge("sentiment", "new_analyst")
   g.add_edge("new_analyst", "bull")
   ```

### Parallelize Independent Nodes (Future)

Current: sequential execution (Market → Fundamental → Technical → News → Sentiment).

Possible optimization: after Market, run Fundamental/Technical/News/Sentiment in parallel since they only depend on market data, not each other.

---

**Agent Pipeline Version**: 1.1
**Last Updated**: May 2026
