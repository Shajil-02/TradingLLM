# Configuration Guide

Complete setup and configuration instructions for TradingLLM Agent.

## Prerequisites

- Python 3.10+
- pip package manager
- Internet connection (for market data and LLM API calls)
- Groq API key (free tier) or Ollama running locally

## Installation

### 1. Setup Project

```bash
cd Final
pip install -r requirements.txt
```

**Dependencies installed**:
- FastAPI + Uvicorn (web framework and server)
- Pydantic + pydantic-settings (data validation and config)
- SQLAlchemy (ORM, prepared for database migration)
- LangGraph (agent orchestration)
- LiteLLM (multi-provider LLM routing)
- Groq (primary LLM provider)
- yfinance (market data)
- Pandas (data manipulation)
- Streamlit (dashboard UI)
- Plotly (interactive visualizations)

### 2. Create `.env` File

In the project root (`Final/`), create a `.env` file:

```env
# LLM Provider Selection
PREFER_PROVIDER=groq

# Groq Configuration (Primary)
GROQ_API_KEY=gsk_your_api_key_here
GROQ_MODEL=llama-3.1-8b-instant

# Ollama Configuration (Fallback)
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434
```

## Environment Variables

| Variable | Type | Required | Default | Description |
|----------|------|:--------:|---------|-------------|
| `GROQ_API_KEY` | string | If using Groq | — | Groq API authentication key |
| `PREFER_PROVIDER` | string | — | `groq` | Primary LLM provider: `groq` or `ollama` |
| `GROQ_MODEL` | string | — | `llama-3.1-8b-instant` | Groq model identifier |
| `OLLAMA_MODEL` | string | — | `qwen2.5:7b` | Ollama model identifier |
| `OLLAMA_BASE_URL` | string | — | `http://localhost:11434` | Ollama service endpoint |
| `APP_NAME` | string | — | `TradingLLM Agent` | Application display name |

## LLM Provider Setup

### Option A: Groq (Recommended)

Fast cloud inference with free tier.

1. Sign up at [console.groq.com](https://console.groq.com)
2. Create an API key
3. Add to `.env`:
   ```env
   PREFER_PROVIDER=groq
   GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   GROQ_MODEL=llama-3.1-8b-instant
   ```

Available Groq models:
- `llama-3.1-8b-instant` — fastest, recommended
- `llama-3.1-70b-versatile` — larger, slower
- `mixtral-8x7b-32768` — multi-expert

### Option B: Ollama (Local)

Runs locally with no API keys needed.

1. Install from [ollama.ai](https://ollama.ai)
2. Start: `ollama serve`
3. Pull model: `ollama pull qwen2.5:7b`
4. Configure:
   ```env
   PREFER_PROVIDER=ollama
   OLLAMA_MODEL=qwen2.5:7b
   OLLAMA_BASE_URL=http://localhost:11434
   ```

### Fallback Behavior

The system automatically falls back if the primary provider fails:

```
Groq API → (if fails) → Ollama → (if fails) → Hardcoded safe default
```

To enable fallback, configure both providers in `.env` and set `PREFER_PROVIDER=groq`.

## Running the System

### Terminal 1: Backend API

```bash
uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

### Terminal 2: Streamlit Dashboard

```bash
streamlit run ui/streamlit_app.py
```

Expected output:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

### Verify Installation

```bash
# Check API health
curl http://localhost:8000/health
# Response: {"status":"ok"}
```

## Data Storage

### Runtime Store

All data is persisted in a single JSON file:

```
data/runtime/runtime_store.json
```

Contains:
- **Portfolios** — uploaded portfolio records with holdings
- **Runs** — pipeline execution results with recommendations
- **Paper trades** — confirmed trade records
- **Audit log** — event trail for all operations

The file is created automatically on first run. Back it up before major operations:

```bash
copy data\runtime\runtime_store.json data\runtime\runtime_store.backup.json
```

### File Structure After Setup

```
Final/
├── .env                          # ← Create this
├── requirements.txt
├── app/
│   ├── main.py
│   ├── core/config.py            # Reads from .env
│   ├── api/                      # REST endpoints
│   ├── services/                 # Business logic
│   ├── schemas/                  # Pydantic models
│   └── store/runtime_store.py    # JSON persistence
├── agents/graph.py               # LangGraph pipeline
├── ui/streamlit_app.py           # Dashboard
├── data/
│   ├── runtime/runtime_store.json   # ← Created automatically
│   ├── logs/
│   └── samples/sample_portfolio.csv
└── docs/
```

## Port Configuration

| Service | Default Port | Custom |
|---------|:------------:|--------|
| Backend API | 8000 | `uvicorn app.main:app --port 8080` |
| Streamlit UI | 8501 | `streamlit run ui/streamlit_app.py --server.port 8502` |

> **Note**: If you change the backend port, update `API_BASE` in `ui/streamlit_app.py`.

## Docker Setup (Optional)

### Dockerfile

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000 8501
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
version: '3.8'
services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - GROQ_API_KEY=${GROQ_API_KEY}
      - PREFER_PROVIDER=groq
    volumes: ["./data:/app/data"]
  ui:
    build: .
    ports: ["8501:8501"]
    command: streamlit run ui/streamlit_app.py --server.port 8501
    depends_on: [api]
```

```bash
docker-compose up
```

## Troubleshooting

### "GROQ_API_KEY not provided"

1. Check `.env` exists in `Final/` directory
2. Verify no spaces around `=`: `GROQ_API_KEY=gsk_xxxxx` ✅
3. Ensure the key starts with `gsk_`

### "Ollama connection refused"

1. Start Ollama: `ollama serve`
2. Verify: `curl http://localhost:11434/api/tags`
3. Pull model: `ollama pull qwen2.5:7b`

### "Port already in use"

```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Use different port
uvicorn app.main:app --port 8080
```

### "Import error: No module named 'groq'"

```bash
pip install -r requirements.txt
```

### "Insufficient market data"

- The stock ticker may not exist or lacks 20+ days of history
- Try established stocks: TCS, INFY, RELIANCE

## Environment Checklist

Before running, verify:

- [ ] `.env` file exists with `GROQ_API_KEY` set
- [ ] Python 3.10+ installed
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Internet connection available
- [ ] Port 8000 available for backend
- [ ] Port 8501 available for dashboard

---

**Configuration Version**: 1.1
**Last Updated**: May 2026
