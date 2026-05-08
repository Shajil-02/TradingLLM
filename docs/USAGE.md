# Usage Guide

Practical workflows for using TradingLLM Agent via the Streamlit Dashboard and the REST API.

## Quick Start (5 Minutes)

### 1. Start the System

```bash
# Terminal 1 — Backend
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Dashboard
streamlit run ui/streamlit_app.py
```

### 2. Open the Dashboard

Navigate to **http://localhost:8501**. You'll see the dark-themed TradingLLM dashboard with 5 tabs in the sidebar.

### 3. Load a Portfolio

- Go to **📂 Load Portfolio**
- **Option A**: Paste a portfolio UUID and click **Load Portfolio**
- **Option B**: Upload a CSV file with your holdings and click **Upload & Load**
- **Option C**: Click **Refresh List** to browse existing portfolios, then click **Load** on any

### 4. Run Analysis

- Go to **🚀 Run Pipeline**
- Click **🧠 Run Multi-Agent Analysis**
- Wait for the spinner (3–8 seconds per holding)
- Review recommendation cards with confidence bars, entry/exit levels, and risk notes

### 5. Paper Trade

- Go to **💼 Paper Trade**
- Each recommendation shows a confirm button with quantity input
- Click **Confirm** — cash balance and holdings update instantly
- Switch to **🏠 Dashboard** to see updated portfolio (data is preserved!)

### 6. View Evaluation

- Go to **📊 Evaluation**
- Click **Refresh Evaluation**
- View Plotly charts: action distribution pie, confidence/risk bars, summary cards

---

## Dashboard Workflow (Detailed)

### 🏠 Dashboard Tab

Shows your active portfolio at a glance:

- **Metric cards**: Total Value, Cash Balance, Invested Amount, Holdings Count
- **Holdings table**: Symbol, Exchange, Quantity, Average Buy Price, Value
- **Allocation donut chart**: Visual breakdown of portfolio allocation (Plotly)
- **Portfolio metadata**: ID, Currency, Created date

> If no portfolio is loaded, you'll see a prompt to go to the Load Portfolio tab.

### 📂 Load Portfolio Tab

Two sub-tabs:

**🔑 Load by ID**
- Paste a portfolio UUID from a previous session
- Click **Load Portfolio** to fetch it from the backend
- Browse existing portfolios with **Refresh List** — each has a one-click Load button

**📤 Upload CSV**
- Fill in portfolio name, cash balance, mode, currency
- Upload a CSV file with required columns: `symbol, exchange, quantity, average_buy_price`
- Click **Upload & Load** to create and immediately activate the portfolio

### 🚀 Run Pipeline Tab

- Shows the active portfolio summary (name, holdings count, cash)
- One-click **Run Multi-Agent Analysis** button triggers the 10-node LangGraph pipeline
- Results appear as rich recommendation cards:
  - Symbol name with BUY/SELL/HOLD badge
  - Confidence percentage with colored progress bar
  - Entry range, stop loss, target metrics
  - Expandable details: reasons, risk note, RSI, trend, latency, model used

### 💼 Paper Trade Tab

- Shows pending recommendations from the latest pipeline run
- Each actionable recommendation (BUY/SELL) has:
  - Quantity input field
  - Estimated cost display
  - Insufficient cash warning (for BUY)
  - **Confirm Trade** button
- After confirmation:
  - **BUY**: Cash decreases, holding quantity increases (with weighted avg price recalculation)
  - **SELL**: Cash increases, holding quantity decreases
  - Changes persist to backend via `PUT /portfolio/{id}`
  - Page refreshes to show updated state
- Trade history table at the bottom shows all executed paper trades

### 📊 Evaluation Tab

- Click **Refresh Evaluation** to fetch system-wide analytics
- **Metric cards**: Total Runs, Recommendations, Avg Confidence, Paper Trades
- **Plotly pie chart**: BUY/SELL/HOLD distribution with counts and percentages
- **Plotly bar chart**: Average Confidence vs Risk Block Rate
- **Summary cards**: Visual breakdown with emoji indicators

---

## Session State Persistence

The dashboard uses `st.session_state` to persist all data within a session:

| State Key | What It Stores |
|-----------|---------------|
| `portfolio_id` | Active portfolio UUID |
| `portfolio_data` | Full portfolio dict (name, cash, holdings, metadata) |
| `run_data` | Latest pipeline run results (recommendations) |
| `eval_data` | Cached evaluation summary |
| `active_tab` | Current sidebar tab selection |

**Key behavior**: Switching between tabs never loses data. Your portfolio, recommendations, and trades stay loaded until you close the browser tab or load a different portfolio.

---

## CSV Format

### Minimal

```csv
symbol,exchange,quantity,average_buy_price
TCS,NSE,10,3800
INFY,NSE,5,1500
```

### With Optional Fields

```csv
symbol,exchange,quantity,average_buy_price,isin,asset_class,target_weight
TCS,NSE,10,3800,INE467B01029,equity,0.25
INFY,NSE,5,1500,INE009A01021,equity,0.20
RELIANCE,NSE,3,2800,INE002A01018,equity,0.15
```

### Supported Exchanges

- `NSE` — National Stock Exchange of India
- `BSE` — Bombay Stock Exchange

---

## API Usage (Python)

### Upload and Analyze

```python
import requests

API = "http://localhost:8000"

# Upload portfolio
res = requests.post(f"{API}/portfolio/upload-csv",
    files={"file": open("portfolio.csv", "rb")},
    data={"portfolio_name": "My Portfolio", "cash_balance": "100000",
          "portfolio_mode": "paper", "base_currency": "INR"})
portfolio_id = res.json()["portfolio_id"]

# Run pipeline
run = requests.post(f"{API}/pipeline/run/{portfolio_id}", timeout=300).json()
run_id = run["run_id"]

# Review recommendations
for rec in run["recommendations"]:
    print(f"{rec['symbol']}: {rec['action']} ({rec['confidence']:.0f}%)")
    if rec["action"] != "HOLD":
        print(f"  Entry: {rec['entry_low']}-{rec['entry_high']}")
        print(f"  Target: {rec['target']} | Stop: {rec['stop_loss']}")

# Confirm paper trade
trade = requests.post(f"{API}/paper/confirm/{run_id}/TCS",
    params={"quantity": 5}).json()
print(f"Trade: {trade['action']} {trade['quantity']}x {trade['symbol']} @ {trade['price']}")

# Update portfolio after trade
portfolio = requests.get(f"{API}/portfolio/{portfolio_id}").json()
portfolio["cash_balance"] -= trade["price"] * trade["quantity"]
requests.put(f"{API}/portfolio/{portfolio_id}",
    json={"cash_balance": portfolio["cash_balance"],
          "holdings": portfolio["holdings"]})

# Get evaluation
summary = requests.get(f"{API}/pipeline/evaluation/summary").json()
print(f"BUY: {summary['buy_count']} | SELL: {summary['sell_count']} | HOLD: {summary['hold_count']}")
```

### Daily Review Script

```python
import requests

API = "http://localhost:8000"
PORTFOLIO_ID = "your-portfolio-id"

# Run analysis
run = requests.post(f"{API}/pipeline/run/{PORTFOLIO_ID}", timeout=300).json()

# Filter strong signals
strong = [r for r in run["recommendations"] if r["confidence"] > 70 and r["action"] == "BUY"]

print(f"Strong BUY signals: {len(strong)}")
for rec in strong:
    print(f"  {rec['symbol']}: {rec['confidence']:.0f}% confidence")
    print(f"    Entry: {rec['entry_low']:.0f}-{rec['entry_high']:.0f}")
    print(f"    Target: {rec['target']:.0f} | Stop: {rec['stop_loss']:.0f}")
```

---

## Troubleshooting

### Empty or HOLD-only Recommendations

All recommendations are HOLD with 50% confidence — this means the LLM fell back to defaults.

**Check**:
1. Is `GROQ_API_KEY` set correctly in `.env`?
2. Is Ollama running? (`ollama serve`)
3. Check backend console for LLM error messages

### Pipeline Slow (>30s)

**Causes**: LLM provider latency, network issues, large portfolio

**Solutions**:
- Use `llama-3.1-8b-instant` (fastest Groq model)
- Reduce portfolio to fewer holdings
- Check internet connectivity

### Dashboard Data Lost

If data disappears, you likely refreshed the browser (which resets `st.session_state`). Simply re-paste the portfolio ID in the Load Portfolio tab. Switching sidebar tabs within the same session preserves all data.

---

**Usage Guide Version**: 1.1
**Last Updated**: May 2026
