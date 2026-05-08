# REST API Reference

Complete documentation of all REST endpoints for TradingLLM Agent.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently no authentication is required. For production, add JWT tokens via FastAPI middleware.

## Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

| Status Code | Meaning |
|:-----------:|---------|
| 200 | Success |
| 400 | Bad request (validation error) |
| 404 | Resource not found |
| 500 | Internal server error |

---

## Health

### `GET /health`

System health check.

**Response** (200):
```json
{ "status": "ok" }
```

---

## Portfolio

### `POST /portfolio/upload-csv`

Upload a portfolio from a CSV file. Creates a portfolio record and assigns a unique UUID.

**Form Parameters**:

| Parameter | Type | Required | Default | Description |
|-----------|------|:--------:|---------|-------------|
| `portfolio_name` | string | ✅ | — | Display name for the portfolio |
| `cash_balance` | float | — | 0 | Available cash balance |
| `portfolio_mode` | string | — | `paper` | Mode: `paper`, `demo`, or `live` |
| `base_currency` | string | — | `INR` | Currency code |
| `file` | file | ✅ | — | CSV file with holdings |

**Required CSV Columns**: `symbol`, `exchange`, `quantity`, `average_buy_price`

**Optional CSV Columns**: `isin`, `asset_class`, `target_weight`

**Example CSV**:
```csv
symbol,exchange,quantity,average_buy_price,isin
TCS,NSE,10,3800,INE467B01029
INFY,NSE,5,1500,INE009A01021
RELIANCE,NSE,3,2800,INE002A01018
```

**Response** (200):
```json
{
  "portfolio_id": "f3a8fd88-eebf-4203-83af-07b1f3cf30dd",
  "portfolio_name": "My Portfolio",
  "cash_balance": 50000.0,
  "portfolio_mode": "paper",
  "base_currency": "INR",
  "holdings": [
    {
      "symbol": "TCS",
      "exchange": "NSE",
      "quantity": 10,
      "average_buy_price": 3800.0,
      "isin": "INE467B01029",
      "asset_class": "equity",
      "target_weight": null
    }
  ],
  "created_at": "2026-05-08T10:30:45.123456+00:00"
}
```

**cURL**:
```bash
curl -X POST http://localhost:8000/portfolio/upload-csv \
  -F "portfolio_name=Trading Portfolio" \
  -F "cash_balance=100000" \
  -F "portfolio_mode=paper" \
  -F "base_currency=INR" \
  -F "file=@data/samples/sample_portfolio.csv"
```

---

### `GET /portfolio/list`

List all uploaded portfolios.

**Response** (200): Array of portfolio records.

```bash
curl http://localhost:8000/portfolio/list
```

---

### `GET /portfolio/{portfolio_id}`

Retrieve a specific portfolio by its UUID.

**Response** (200): Full portfolio record with holdings.

**Error** (404): `{"detail": "Portfolio not found"}`

```bash
curl http://localhost:8000/portfolio/f3a8fd88-eebf-4203-83af-07b1f3cf30dd
```

---

### `PUT /portfolio/{portfolio_id}`

Update a portfolio's cash balance and holdings. Used by the dashboard after paper trades to persist changes.

**Request Body** (JSON):
```json
{
  "cash_balance": 45000.0,
  "holdings": [
    {
      "symbol": "TCS",
      "exchange": "NSE",
      "quantity": 15,
      "average_buy_price": 3500.0,
      "isin": "INE467B01029",
      "asset_class": "equity",
      "target_weight": null
    }
  ]
}
```

**Response** (200): Updated portfolio record.

**Error** (400): `{"detail": "cash_balance and holdings are required"}`

**Error** (404): `{"detail": "Portfolio not found"}`

```bash
curl -X PUT http://localhost:8000/portfolio/f3a8fd88-eebf-4203-83af-07b1f3cf30dd \
  -H "Content-Type: application/json" \
  -d '{"cash_balance": 45000, "holdings": [...]}'
```

---

## Pipeline

### `POST /pipeline/run/{portfolio_id}`

Execute the full 10-node multi-agent analysis pipeline for all holdings in a portfolio.

**Time Estimate**: 3–8 seconds per holding (depends on LLM provider).

**Response** (200):
```json
{
  "run_id": "7720cf16-8dc8-4e2f-beb9-8ad47816df09",
  "portfolio_id": "e15e3630-1deb-407c-880f-260755fb4ed7",
  "recommendations": [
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
        "Oversold RSI indicating potential bounce",
        "Price below 20-day moving average"
      ],
      "risk_note": "Risk checks passed.",
      "approval_status": "pending",
      "market_rsi": 31.86,
      "market_trend": "bearish",
      "latency_ms": 8565,
      "model_used": "groq->ollama fallback"
    }
  ],
  "created_at": "2026-05-07T20:37:10.021551+00:00"
}
```

**Error** (404): `{"detail": "Portfolio not found"}`

```bash
curl -X POST http://localhost:8000/pipeline/run/e15e3630-1deb-407c-880f-260755fb4ed7
```

---

### `GET /pipeline/run/{run_id}`

Retrieve results from a previously executed pipeline run.

**Response** (200): Same format as POST response above.

**Error** (404): `{"detail": "Run not found"}`

---

### `GET /pipeline/evaluation/summary`

System-wide analytics across all pipeline runs and paper trades.

**Response** (200):
```json
{
  "total_runs": 9,
  "total_recommendations": 27,
  "buy_count": 12,
  "sell_count": 1,
  "hold_count": 14,
  "avg_confidence": 62.41,
  "risk_block_rate": 0.56,
  "paper_trades": 3
}
```

| Field | Description |
|-------|-------------|
| `total_runs` | Number of completed pipeline executions |
| `total_recommendations` | Total recommendations across all runs |
| `buy_count` / `sell_count` / `hold_count` | Action distribution |
| `avg_confidence` | Average confidence score (0–100) |
| `risk_block_rate` | Fraction of recommendations blocked or downgraded by risk checks |
| `paper_trades` | Number of confirmed paper trades |

---

## Paper Trading

### `POST /paper/confirm/{run_id}/{symbol}`

Confirm and execute a paper trade for a recommended symbol.

**Query Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `quantity` | int | 1 | Number of shares to trade |

**Response** (200):
```json
{
  "trade_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "run_id": "7720cf16-8dc8-4e2f-beb9-8ad47816df09",
  "symbol": "TCS",
  "action": "BUY",
  "quantity": 5,
  "price": 2400.0,
  "status": "executed",
  "created_at": "2026-05-08T10:36:10.123456+00:00"
}
```

**Error** (404): `{"detail": "Run not found"}` or `{"detail": "Recommendation not found"}`

```bash
curl -X POST "http://localhost:8000/paper/confirm/7720cf16-.../TCS?quantity=5"
```

---

### `GET /paper/list`

List all executed paper trades.

**Response** (200): Array of trade records.

```bash
curl http://localhost:8000/paper/list
```

---

## Complete Workflow (cURL)

```bash
# 1. Upload portfolio
PORTFOLIO_ID=$(curl -s -X POST http://localhost:8000/portfolio/upload-csv \
  -F "portfolio_name=Analysis Portfolio" \
  -F "cash_balance=100000" \
  -F "portfolio_mode=paper" \
  -F "file=@data/samples/sample_portfolio.csv" | python -c "import sys,json;print(json.load(sys.stdin)['portfolio_id'])")

echo "Portfolio: $PORTFOLIO_ID"

# 2. Run pipeline
RUN_ID=$(curl -s -X POST http://localhost:8000/pipeline/run/$PORTFOLIO_ID | python -c "import sys,json;print(json.load(sys.stdin)['run_id'])")

echo "Run: $RUN_ID"

# 3. Confirm paper trade
curl -s -X POST "http://localhost:8000/paper/confirm/$RUN_ID/TCS?quantity=5"

# 4. Update portfolio after trade
curl -s -X PUT http://localhost:8000/portfolio/$PORTFOLIO_ID \
  -H "Content-Type: application/json" \
  -d '{"cash_balance": 88000, "holdings": [...]}'

# 5. Get evaluation
curl -s http://localhost:8000/pipeline/evaluation/summary
```

---

## Data Models

### Holding
```
symbol: string, exchange: "NSE"|"BSE", quantity: int (>0),
average_buy_price: float (>0), isin: string|null,
asset_class: string (default "equity"), target_weight: float|null
```

### Recommendation
```
symbol, exchange, action: "BUY"|"SELL"|"HOLD", confidence: 0-100,
entry_low, entry_high, stop_loss, target: float|null,
reason: string[], risk_note: string,
approval_status: "pending"|"approved"|"rejected",
market_rsi: float, market_trend: string, latency_ms: int
```

---

**API Version**: 1.1
**Last Updated**: May 2026
