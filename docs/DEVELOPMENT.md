# Development Guide

Instructions for developers contributing to or extending TradingLLM Agent.

## Development Setup

### Prerequisites

- Python 3.10+
- Git
- Groq API key or local Ollama
- VS Code or similar IDE

### Initial Setup

```bash
cd Final

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install dev tools
pip install pytest pytest-cov black flake8 mypy

# Create .env
copy .env.example .env   # or create manually
```

### Project Structure

```
Final/
├── app/
│   ├── main.py                   # FastAPI init + CORS + router registration
│   ├── core/
│   │   └── config.py             # Pydantic settings (reads .env)
│   ├── api/
│   │   ├── health.py             # GET /health
│   │   ├── portfolio.py          # CRUD + PUT update (upload-csv, list, get, update)
│   │   ├── pipeline.py           # POST run, GET run, GET evaluation/summary
│   │   └── paper.py              # POST confirm, GET list
│   ├── schemas/
│   │   └── models.py             # Pydantic: Holding, AnalystOutput, TraderOutput, etc.
│   ├── services/
│   │   ├── market_service.py     # yfinance + RSI + MA20 + trend
│   │   ├── portfolio_service.py  # CSV parsing + validation
│   │   ├── llm_router.py         # Groq → Ollama → fallback routing
│   │   ├── paper_service.py      # Trade confirmation logic
│   │   └── evaluation_service.py # System-wide analytics
│   └── store/
│       └── runtime_store.py      # JSON persistence (save/get/update/list + audit)
│
├── agents/
│   └── graph.py                  # 10-node LangGraph pipeline
│
├── ui/
│   └── streamlit_app.py          # Premium Streamlit dashboard (5 tabs, session state)
│
├── tests/
├── data/
│   ├── runtime/runtime_store.json
│   ├── logs/
│   └── samples/sample_portfolio.csv
│
├── docs/                         # 8 documentation files
├── requirements.txt
└── README.md
```

## Running in Development

### Terminal 1 — Backend (auto-reload)

```bash
uvicorn app.main:app --reload --port 8000
```

### Terminal 2 — Dashboard

```bash
streamlit run ui/streamlit_app.py
```

### Terminal 3 — Testing

```bash
pytest
black .
flake8 .
```

## Architecture Patterns

### Adding a New API Endpoint

1. **Create router** in `app/api/new_feature.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/feature", tags=["feature"])

@router.get("/data")
def get_data():
    return {"data": "value"}
```

2. **Register** in `app/main.py`:

```python
from app.api.new_feature import router as feature_router
app.include_router(feature_router)
```

3. **Add models** in `app/schemas/models.py` if needed.

### Adding a New Service

1. Create `app/services/new_service.py` with business logic
2. Import into relevant API routes
3. Follow the pattern: functions that take inputs, call store/external APIs, return dicts

### Adding a New Agent Node

1. **Define node function** in `agents/graph.py`:

```python
def new_analyst_node(state: GraphState) -> GraphState:
    if state.get("error"):
        return state

    system = """You are a specialist analyst.

    CRITICAL RULES:
    - Return ONLY valid JSON
    - No markdown, no backticks
    """

    user = f"""Analyze: {state['market']}
    Return JSON with: role, summary, signal, confidence, reasons
    """

    fallback = {
        "role": "new_analyst",
        "summary": "Fallback.",
        "signal": "neutral",
        "confidence": 55,
        "reasons": ["Fallback used."]
    }

    out = chat_json(system, user, AnalystOutput, fallback)
    state["new_analysis"] = out.model_dump()
    return state
```

2. **Add to graph** in `build_graph()`:

```python
g.add_node("new_analyst", new_analyst_node)
g.add_edge("sentiment", "new_analyst")
g.add_edge("new_analyst", "bull")
```

3. **Add state field** to `GraphState`:

```python
class GraphState(TypedDict, total=False):
    # ... existing fields ...
    new_analysis: dict
```

### Adding Store Functions

Follow the pattern in `runtime_store.py`:

```python
def new_function(param: str) -> dict | None:
    state = load_state()
    # ... modify state ...
    save_state(state)
    add_audit("event_type", {"param": param})
    return result
```

Key conventions:
- Always use `load_state()` / `save_state()` for thread safety
- Always call `add_audit()` for traceability
- Return `None` for not-found cases

### Modifying the Dashboard

The dashboard (`ui/streamlit_app.py`) uses `st.session_state` for all persistent data. Key patterns:

```python
# Initialize state (runs once per session)
if "key" not in st.session_state:
    st.session_state.key = default_value

# Store data after API call
st.session_state.portfolio_data = api_response

# Read across tabs (survives tab switches)
p = st.session_state.portfolio_data

# Force UI refresh after state change
st.rerun()
```

## Testing

### Unit Tests

```python
# tests/test_services.py
from app.services.market_service import fetch_snapshot

def test_fetch_snapshot():
    result = fetch_snapshot("TCS", "NSE")
    assert result["symbol"] == "TCS"
    assert "latest" in result
    assert "rsi" in result
```

### API Tests

```python
# tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_portfolio_upload():
    csv = "symbol,exchange,quantity,average_buy_price\nTCS,NSE,10,3800"
    response = client.post("/portfolio/upload-csv",
        files={"file": ("p.csv", csv)},
        data={"portfolio_name": "Test", "cash_balance": "50000", "portfolio_mode": "paper"})
    assert response.status_code == 200
    assert "portfolio_id" in response.json()

def test_portfolio_update():
    # First create a portfolio, then update it
    # ...
    response = client.put(f"/portfolio/{pid}",
        json={"cash_balance": 40000, "holdings": [...]})
    assert response.status_code == 200
```

### Agent Tests

```python
# tests/test_agents.py
from agents.graph import run_symbol_pipeline

def test_pipeline():
    portfolio = {"portfolio_id": "test", "holdings": []}
    holding = {"symbol": "TCS", "exchange": "NSE", "quantity": 10, "average_buy_price": 3800}

    result = run_symbol_pipeline(portfolio, holding)
    assert "final" in result
    assert result["final"]["action"] in ["BUY", "SELL", "HOLD"]
```

### Running Tests

```bash
pytest                              # All tests
pytest --cov=app --cov=agents       # With coverage
pytest tests/test_api.py -v         # Specific file, verbose
```

## Code Quality

```bash
black .                # Format code
flake8 .               # Lint
mypy .                 # Type check
```

## Debugging

### Add Logging

```python
import logging
logger = logging.getLogger(__name__)

logger.info(f"Processing portfolio: {portfolio_id}")
logger.error(f"LLM call failed: {error}")
```

### VS Code Launch Config

`.vscode/launch.json`:
```json
{
  "version": "0.2.0",
  "configurations": [{
    "name": "FastAPI",
    "type": "python",
    "request": "launch",
    "module": "uvicorn",
    "args": ["app.main:app", "--reload"],
    "cwd": "${workspaceFolder}"
  }]
}
```

## Deployment

### Production

```bash
pip install gunicorn
gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --port 8000
```

### Docker

```bash
docker build -t tradinglm:latest .
docker run -p 8000:8000 -e GROQ_API_KEY=gsk_xxxxx tradinglm:latest
```

## Resources

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Pydantic Docs](https://pydantic.dev/)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)
- [Streamlit Docs](https://docs.streamlit.io/)
- [Plotly Docs](https://plotly.com/python/)

---

**Development Guide Version**: 1.1
**Last Updated**: May 2026
