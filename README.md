# TradingLLM Agent

A sophisticated multi-agent LLM system for intelligent portfolio analysis, consensus-based trading recommendations, and paper trading — powered by LangGraph, FastAPI, and a premium Streamlit dashboard.

## 🎯 Overview

**TradingLLM Agent** orchestrates 10 specialized AI agents through a structured LangGraph pipeline to deliver explainable, risk-managed trading decisions for Indian equities (NSE/BSE).

### Key Highlights

- **Multi-Agent Pipeline** — Fundamental, Technical, News, and Sentiment analysts feed into Bull/Bear debaters, a Trader synthesizer, and a Risk gatekeeper
- **LangGraph Orchestration** — Typed state flows through 10 sequential nodes with full error propagation
- **Dynamic LLM Routing** — Groq (primary) → Ollama (fallback) → hardcoded safe defaults
- **Premium Streamlit Dashboard** — Dark glassmorphism UI with Plotly charts, session-state persistence, and one-click workflows
- **Paper Trading with Live Portfolio Updates** — Execute simulated trades that instantly update cash balance and holdings
- **Built-in Risk Management** — RSI overbought protection and confidence-threshold filters
- **Evaluation Analytics** — System-wide metrics with interactive Plotly visualizations

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Groq API key (free tier at [console.groq.com](https://console.groq.com)) or Ollama running locally
- Internet connection for market data (yfinance)

### Installation

```bash
cd Final
pip install -r requirements.txt
```

### Configure Environment

Create a `.env` file in the project root:

```env
GROQ_API_KEY=gsk_your_api_key_here
PREFER_PROVIDER=groq
GROQ_MODEL=llama-3.1-8b-instant
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434
```

### Run

```bash
# Terminal 1 — Backend API
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Streamlit Dashboard
streamlit run ui/streamlit_app.py
```

### Access

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Dashboard | http://localhost:8501 |
| Health Check | http://localhost:8000/health |
| API Docs | http://localhost:8000/docs |

## 📋 Features

| Feature | Description |
|---------|-------------|
| **Portfolio Upload** | CSV import with holdings (symbol, exchange, quantity, avg price) |
| **Portfolio Load by ID** | Paste a portfolio UUID to instantly load and analyze |
| **Multi-Agent Analysis** | 10 specialized agents analyzing fundamentals, technicals, news, sentiment |
| **Bull vs Bear Debate** | Dedicated debate nodes generate orthogonal arguments |
| **Consensus Trading** | Trader agent synthesizes all inputs into entry/exit/target/stop-loss |
| **Risk Management** | RSI ≥ 72 → force HOLD; confidence < 55% → force HOLD |
| **Paper Trading** | Confirm trades with quantity; cash and holdings update in real-time |
| **Session Persistence** | Switching dashboard tabs preserves all loaded data |
| **Plotly Visualizations** | Allocation donut, confidence gauges, action distribution pie, risk bars |
| **Evaluation Dashboard** | System-wide analytics: total runs, avg confidence, risk block rate |
| **Audit Logging** | Complete event trail in JSON store |

### Supported Markets

- **Exchanges**: NSE (National Stock Exchange), BSE (Bombay Stock Exchange)
- **Modes**: paper (simulation), demo (test), live (production-ready)
- **Currency**: Configurable (default: INR)

## 📦 Project Structure

```
Final/
├── README.md
├── requirements.txt
├── .env                          # Configuration (create this)
│
├── app/                          # FastAPI backend
│   ├── main.py                   # App initialization + CORS + router registration
│   ├── core/
│   │   └── config.py             # Pydantic settings from .env
│   ├── api/                      # REST endpoints
│   │   ├── health.py             # GET /health
│   │   ├── portfolio.py          # POST upload-csv, GET list, GET /{id}, PUT /{id}
│   │   ├── pipeline.py           # POST /run/{portfolio_id}, GET /run/{run_id}, GET /evaluation/summary
│   │   └── paper.py              # POST /confirm/{run_id}/{symbol}, GET /list
│   ├── schemas/
│   │   └── models.py             # Pydantic models (Holding, AnalystOutput, TraderOutput, etc.)
│   ├── services/
│   │   ├── market_service.py     # yfinance data + RSI + MA20 + trend
│   │   ├── portfolio_service.py  # CSV parsing and validation
│   │   ├── llm_router.py         # Groq → Ollama → fallback routing
│   │   ├── paper_service.py      # Paper trade confirmation logic
│   │   └── evaluation_service.py # System-wide analytics
│   └── store/
│       └── runtime_store.py      # Thread-safe JSON persistence + audit logging
│
├── agents/                       # LangGraph multi-agent system
│   └── graph.py                  # 10-node pipeline: Market → Analysts → Debate → Trader → Risk → Finalize
│
├── ui/                           # Streamlit frontend
│   └── streamlit_app.py          # Premium dark UI with 5 tabs and session state
│
├── data/
│   ├── runtime/
│   │   └── runtime_store.json    # Portfolios, runs, trades, audit log
│   ├── logs/
│   └── samples/
│       └── sample_portfolio.csv  # Example: TCS, INFY, RELIANCE
│
├── docs/                         # Documentation
│   ├── ARCHITECTURE.md           # System design and data flows
│   ├── API.md                    # REST API reference (all endpoints)
│   ├── AGENT_PIPELINE.md         # Multi-agent workflow deep dive
│   ├── CONFIGURATION.md          # Setup and environment guide
│   ├── USAGE.md                  # Usage examples (CLI, Python, UI)
│   ├── DEVELOPMENT.md            # Developer contribution guide
│   ├── evaluation_report.md      # Technical evaluation and benchmarks
│   └── metrics_comparison.md     # TradingLLM vs baseline comparison
│
└── tests/                        # Test suite
```

## 🖥️ Streamlit Dashboard

The dashboard provides 5 tabs with full session-state persistence:

| Tab | What It Does |
|-----|--------------|
| **🏠 Dashboard** | Portfolio overview: metric cards, holdings table, Plotly allocation donut, portfolio metadata |
| **📂 Load Portfolio** | Paste portfolio ID to load, upload CSV to create, browse existing portfolios with one-click load |
| **🚀 Run Pipeline** | One-click agent execution with spinner, rich recommendation cards with confidence bars and signal badges |
| **💼 Paper Trade** | Confirm trades with quantity input; cash balance and holdings update instantly and persist to backend |
| **📊 Evaluation** | System-wide analytics: action distribution pie chart, confidence/risk bar charts, summary cards |

### Design

- Dark glassmorphism theme with gradient cards and Inter font
- Colored BUY/SELL/HOLD badges with animated confidence progress bars
- All data cached in `st.session_state` — switching tabs never loses context

## 🤖 Multi-Agent Pipeline

```
START → Market → Fundamental → Technical → News → Sentiment → Bull → Bear → Trader → Risk → Finalize → END
```

| Agent | Role |
|-------|------|
| 🔍 **Market** | Fetches real-time data via yfinance (price, MA20, RSI, volume, trend) |
| 📊 **Fundamental** | Analyzes company fundamentals from market context |
| 📈 **Technical** | Evaluates technical indicators and trend signals |
| 📰 **News** | Cautious news-risk summary (no live feed in demo) |
| 💭 **Sentiment** | Market sentiment inference from available data |
| 🐂 **Bull** | Presents bullish arguments synthesizing all analysis |
| 🐻 **Bear** | Presents bearish arguments synthesizing all analysis |
| 💼 **Trader** | Final BUY/SELL/HOLD decision with entry/exit/target/stop-loss |
| ⚠️ **Risk** | Safety filters: RSI ≥ 72 → HOLD, confidence < 55% → HOLD |
| ✅ **Finalize** | Assembles the final recommendation record |

Detailed pipeline guide: [AGENT_PIPELINE.md](docs/AGENT_PIPELINE.md)

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | System health check |
| `/portfolio/upload-csv` | POST | Upload portfolio from CSV |
| `/portfolio/list` | GET | List all portfolios |
| `/portfolio/{id}` | GET | Get portfolio details |
| `/portfolio/{id}` | PUT | Update portfolio (cash balance + holdings) |
| `/pipeline/run/{portfolio_id}` | POST | Run multi-agent analysis pipeline |
| `/pipeline/run/{run_id}` | GET | Retrieve pipeline run results |
| `/pipeline/evaluation/summary` | GET | System-wide evaluation analytics |
| `/paper/confirm/{run_id}/{symbol}` | POST | Confirm paper trade (with quantity param) |
| `/paper/list` | GET | List all paper trades |

Complete API reference: [API.md](docs/API.md)

## 💡 Usage Example

### CSV Format

```csv
symbol,exchange,quantity,average_buy_price
TCS,NSE,10,3800
INFY,NSE,5,1500
RELIANCE,NSE,3,2800
```

### Via Dashboard (Recommended)

1. Open http://localhost:8501
2. Go to **📂 Load Portfolio** → paste a portfolio ID or upload a CSV
3. Go to **🚀 Run Pipeline** → click **Run Multi-Agent Analysis**
4. Review recommendations with confidence scores, entry/exit levels, and risk notes
5. Go to **💼 Paper Trade** → confirm trades with desired quantity
6. Go to **📊 Evaluation** → view system-wide analytics with Plotly charts

### Via cURL

```bash
# Upload portfolio
curl -X POST http://localhost:8000/portfolio/upload-csv \
  -F "portfolio_name=My Portfolio" \
  -F "cash_balance=50000" \
  -F "portfolio_mode=paper" \
  -F "base_currency=INR" \
  -F "file=@data/samples/sample_portfolio.csv"

# Run pipeline (use portfolio_id from response)
curl -X POST http://localhost:8000/pipeline/run/{portfolio_id}

# Confirm paper trade (use run_id from response)
curl -X POST "http://localhost:8000/paper/confirm/{run_id}/TCS?quantity=5"

# Get evaluation
curl http://localhost:8000/pipeline/evaluation/summary
```

## 📊 Example Recommendation Output

```json
{
  "symbol": "TCS",
  "exchange": "NSE",
  "action": "BUY",
  "confidence": 75.0,
  "entry_low": 2300.0,
  "entry_high": 2400.0,
  "stop_loss": 2250.0,
  "target": 2550.0,
  "reason": [
    "Oversold RSI (31.86%) indicating potential bounce",
    "Current price below 20-day moving average",
    "Bearish trend may present buying opportunity"
  ],
  "risk_note": "Risk checks passed.",
  "approval_status": "pending",
  "market_rsi": 31.86,
  "market_trend": "bearish",
  "latency_ms": 8565,
  "model_used": "groq->ollama fallback"
}
```

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| FastAPI | Web framework |
| Uvicorn | ASGI server |
| Pydantic | Data validation |
| SQLAlchemy | ORM (prepared for DB migration) |
| LangGraph | Agent orchestration |
| LiteLLM | Multi-provider LLM routing |
| Groq | Primary LLM provider |
| yfinance | Market data fetching |
| Pandas | Data manipulation |
| Streamlit | Dashboard UI |
| Plotly | Interactive visualizations |

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, layered architecture, data flows |
| [API.md](docs/API.md) | Complete REST API reference |
| [AGENT_PIPELINE.md](docs/AGENT_PIPELINE.md) | Multi-agent workflow deep dive |
| [CONFIGURATION.md](docs/CONFIGURATION.md) | Setup, environment variables, Docker |
| [USAGE.md](docs/USAGE.md) | Usage examples (CLI, Python, Dashboard) |
| [DEVELOPMENT.md](docs/DEVELOPMENT.md) | Developer guide, extending agents, testing |
| [evaluation_report.md](docs/evaluation_report.md) | Technical evaluation and benchmark results |
| [metrics_comparison.md](docs/metrics_comparison.md) | TradingLLM vs baseline comparison table |

---

**Version**: 1.1
**Status**: Production-Ready (Paper Trading + Analysis + Premium Dashboard)
**Last Updated**: May 2026
