# Architecture & System Design

## System Overview

TradingLLM Agent is a **multi-agent system** for portfolio analysis and trading recommendations. It combines LLM intelligence with structured financial analysis workflows, a risk management layer, and a premium Streamlit dashboard with session-state persistence.

### High-Level Architecture

```
┌───────────────────────────────────────────────────────────────────┐
│                         UI Layer                                  │
│  ┌─────────────────────────┐  ┌──────────────────┐              │
│  │  Streamlit Dashboard    │  │  REST Clients    │              │
│  │  (5 tabs, session state │  │  (cURL, Python)  │              │
│  │   Plotly visualizations)│  │                  │              │
│  └───────────┬─────────────┘  └────────┬─────────┘              │
└──────────────┼─────────────────────────┼─────────────────────────┘
               └──────────┬──────────────┘
                          │
┌─────────────────────────┴──────────────────────────────────────┐
│              API Layer (FastAPI)                                │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Portfolio (CRUD+Update) │ Pipeline │ Paper │ Health      │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────┬──────────────────────────────────────┘
                          │
┌─────────────────────────┴──────────────────────────────────────┐
│              Service Layer                                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐       │
│  │  Portfolio   │ │   Market     │ │   LLM Router     │       │
│  │  Service     │ │   Service    │ │  (Groq→Ollama)   │       │
│  └──────────────┘ └──────────────┘ └──────────────────┘       │
│  ┌──────────────┐ ┌──────────────┐                             │
│  │  Evaluation  │ │    Paper     │                             │
│  │  Service     │ │    Service   │                             │
│  └──────────────┘ └──────────────┘                             │
└─────────────────────────┬──────────────────────────────────────┘
                          │
┌─────────────────────────┴──────────────────────────────────────┐
│          Agent Orchestration Layer (LangGraph)                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  10-Node Sequential Pipeline                              │ │
│  │  Market → Fundamental → Technical → News → Sentiment     │ │
│  │  → Bull → Bear → Trader → Risk → Finalize                │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────┬──────────────────────────────────────┘
                          │
        ┌─────────────────┼────────────────┐
        │                 │                │
┌───────▼────────┐ ┌──────▼──────┐ ┌───────▼──────────┐
│ Data Store     │ │ LLM Providers│ │ Market Data      │
│ • Portfolios   │ │ • Groq      │ │ • yfinance       │
│ • Runs         │ │ • Ollama    │ │ • RSI, MA20      │
│ • Trades       │ │ (via LiteLLM│ │ • Volume, Trend  │
│ • Audit Logs   │ │  fallback)  │ │                  │
└────────────────┘ └─────────────┘ └──────────────────┘
```

## Layer Details

### 1. UI Layer (`ui/`)

**`streamlit_app.py`** — Premium dark-themed dashboard with 5 tabs:

| Tab | Functionality |
|-----|---------------|
| 🏠 Dashboard | Portfolio overview, metric cards, holdings table, Plotly allocation donut |
| 📂 Load Portfolio | Paste portfolio ID to load, CSV upload, browse existing portfolios |
| 🚀 Run Pipeline | One-click agent execution, recommendation cards with confidence bars |
| 💼 Paper Trade | Confirm trades, auto-update cash/holdings in session state + backend |
| 📊 Evaluation | Plotly pie chart (actions), bar chart (confidence/risk), summary cards |

**Session State Architecture**: All data persists in `st.session_state` across tab switches:
- `portfolio_id`, `portfolio_data` — active portfolio
- `run_data` — latest pipeline results
- `trades` — confirmed trades
- `eval_data` — cached evaluation metrics

### 2. API Layer (`app/api/`)

FastAPI routers handling HTTP requests:

| File | Endpoints |
|------|-----------|
| `health.py` | `GET /health` |
| `portfolio.py` | `POST /upload-csv`, `GET /list`, `GET /{id}`, `PUT /{id}` |
| `pipeline.py` | `POST /run/{portfolio_id}`, `GET /run/{run_id}`, `GET /evaluation/summary` |
| `paper.py` | `POST /confirm/{run_id}/{symbol}`, `GET /list` |

The `PUT /portfolio/{id}` endpoint was added to support real-time portfolio updates after paper trades — the dashboard calls it to persist cash balance and holdings changes.

### 3. Service Layer (`app/services/`)

| Service | Responsibilities |
|---------|-----------------|
| `portfolio_service.py` | CSV parsing, column validation, Holding model construction |
| `market_service.py` | yfinance data fetching, RSI calculation (14-period), MA20, volume, trend |
| `llm_router.py` | Groq primary → Ollama fallback → hardcoded safe default; JSON parsing + Pydantic validation |
| `evaluation_service.py` | Aggregates runs and trades into system-wide metrics |
| `paper_service.py` | Trade confirmation logic, recommendation lookup |

### 4. Schema Layer (`app/schemas/`)

**`models.py`** — Pydantic models for data validation:

```python
# Input
PortfolioInput, Holding

# Analysis outputs
AnalystOutput       # role, summary, signal (bullish/bearish/neutral), confidence, reasons
DebateOutput        # role, stance (BUY/SELL/HOLD), arguments
TraderOutput        # action, confidence, entry_low/high, stop_loss, target, reason
RiskOutput          # allowed, final_action, reason

# Records
Recommendation      # Final output per symbol with all metadata
PipelineRun         # run_id + portfolio_id + recommendations[]
MarketSnapshot      # symbol, latest, ma20, rsi, volume_avg, trend
```

### 5. Agent Layer (`agents/`)

**`graph.py`** — LangGraph multi-agent orchestration:

```python
GraphState(TypedDict):
    portfolio_id, portfolio, holding,
    market, fundamental, technical, news, sentiment,
    bull, bear, trader, risk, final, error
```

10 node functions connected via `StateGraph` with sequential edges. Each node:
1. Checks for upstream errors (`state.get("error")`)
2. Prepares system/user prompts
3. Calls `chat_json()` with a Pydantic model + fallback
4. Stores result in state and returns

### 6. Store Layer (`app/store/`)

**`runtime_store.py`** — Thread-safe JSON persistence:

```json
{
  "portfolios": { "uuid": { ... } },
  "runs":       { "uuid": { ... } },
  "paper_trades": { "uuid": { ... } },
  "audit": [ { "time", "event_type", "data" } ]
}
```

Key functions: `save_portfolio`, `get_portfolio`, `update_portfolio`, `list_portfolios`, `save_run`, `get_run`, `save_paper_trade`, `list_trades`, `add_audit`.

The `update_portfolio()` function was added to support the paper trade flow — when a trade is confirmed, the dashboard updates cash balance and holdings both in session state and in the persisted store.

### 7. Configuration (`app/core/`)

**`config.py`** — Pydantic `BaseSettings` reading from `.env`:

| Setting | Default | Description |
|---------|---------|-------------|
| `prefer_provider` | `groq` | Primary LLM provider |
| `groq_api_key` | — | Groq API authentication |
| `groq_model` | `llama-3.1-8b-instant` | Groq model |
| `ollama_model` | `qwen2.5:7b` | Ollama fallback model |
| `ollama_base_url` | `http://localhost:11434` | Ollama endpoint |

## Data Flows

### Portfolio Upload → Dashboard

```
CSV File → POST /portfolio/upload-csv → portfolio_service.parse_portfolio_csv()
  → runtime_store.save_portfolio() → UUID assigned → Response
  → Dashboard loads via GET /portfolio/{id} → session_state.portfolio_data
```

### Analysis Pipeline

```
POST /pipeline/run/{portfolio_id}
  → get_portfolio() → For each holding:
      → run_symbol_pipeline(portfolio, holding)
          → LangGraph: Market → Fundamental → Technical → News
            → Sentiment → Bull → Bear → Trader → Risk → Finalize
      → Collect final recommendation
  → save_run() → Response with all recommendations
  → Dashboard stores in session_state.run_data
```

### Paper Trade with Portfolio Update

```
User clicks "Confirm Trade" in Dashboard
  → POST /paper/confirm/{run_id}/{symbol}?quantity=N
  → Dashboard updates session_state:
      BUY: cash -= price×qty, holding qty increases
      SELL: cash += price×qty, holding qty decreases
  → PUT /portfolio/{id} with updated cash + holdings
  → session_state.portfolio_data refreshed
```

## Error Handling

### Graceful Degradation

```
Groq API fails → Ollama fallback → Both fail → Hardcoded safe default
  → Pipeline continues with reduced confidence (55%)
  → Risk node forces HOLD for low confidence
```

### Safety Mechanisms

1. **RSI Overbought**: RSI ≥ 72 → force HOLD
2. **Confidence Threshold**: confidence < 55% → force HOLD
3. **Data Validation**: Pydantic validates all LLM outputs
4. **Error Propagation**: Market data errors stop analysis with safe HOLD
5. **Thread Safety**: File locking for concurrent store access

## Extensibility

### Adding New Agent Nodes

1. Create node function in `agents/graph.py`
2. Define output schema in `app/schemas/models.py`
3. Add node and edges in `build_graph()`

### Adding New API Endpoints

1. Create router in `app/api/new_feature.py`
2. Import and include in `app/main.py`

### Adding New Services

1. Create service in `app/services/`
2. Import into relevant API routes

---

**Architecture Version**: 1.1
**Last Updated**: May 2026
