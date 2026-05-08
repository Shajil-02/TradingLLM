# TradingLLM Agent — Technical Evaluation & Benchmark Report

Generated: May 2026

This document is a technical evaluation of the TradingLLM Agent system. It focuses on orchestration quality, structured outputs, reliability, explainability, and agentic LLM engineering.

**System Components Evaluated**:
- Agent graph: [agents/graph.py](../agents/graph.py)
- LLM router: [app/services/llm_router.py](../app/services/llm_router.py)
- Market service: [app/services/market_service.py](../app/services/market_service.py)
- Runtime store: [app/store/runtime_store.py](../app/store/runtime_store.py)
- Dashboard: [ui/streamlit_app.py](../ui/streamlit_app.py)

---

## 1. Executive Summary

The TradingLLM Agent is a well-structured multi-agent system with:

- **Modular architecture**: 10 specialized LangGraph nodes with Pydantic-validated outputs
- **Graceful degradation**: Groq → Ollama → hardcoded fallback ensures pipeline never crashes
- **Premium dashboard**: Dark-themed Streamlit UI with session-state persistence, Plotly charts, and auto-updating portfolio after paper trades
- **Paper trading with live portfolio updates**: Trades instantly modify cash balance and holdings via the `PUT /portfolio/{id}` endpoint

**Key metrics from sample runs** (3-symbol portfolio: TCS, INFY, RELIANCE):
- End-to-end pipeline: ~8–48s for 3 symbols (depends on LLM response time)
- Single-LLM baseline: ~1.05s per call average
- JSON validation: 100% success on sampled runs (Pydantic enforcement)
- Pipeline completion: 100% (no crashes observed)

---

## 2. Benchmark Results

### Rule-Based Baseline (SMA/RSI)

| Symbol | Signals | Avg Next-Day Return | Win Rate | Cumulative Return |
|--------|:-------:|:-------------------:|:--------:|:-----------------:|
| TCS | 84 | -0.114% | 46.4% | -10.06% |
| INFY | 106 | -0.170% | 48.1% | -17.37% |
| RELIANCE | 88 | 0.002% | 50.0% | -0.48% |

### Single-LLM Baseline

- Provider: Groq (`llama-3.1-8b-instant`)
- Per-call latency: 0.93–1.35s (avg 1.05s)
- JSON validity: 5/5 (100%)

### Multi-Agent Pipeline

- End-to-end (3 symbols): 44.96s
- Per-symbol latencies: TCS 8952ms, INFY 7323ms, RELIANCE 26611ms
- Recommendations: 3 produced (BUY, BUY, SELL) with confidence 70–75
- Fallbacks: Groq handled all calls successfully in test run

---

## 3. Metric Evaluation

| Metric | Rating | Notes |
|--------|:------:|-------|
| JSON Validity Rate | High | Pydantic schemas + normalization ensure structure |
| Structured Output Reliability | High | Schema enforcement with repair logic |
| Hallucination Rate | Low–Medium | Prompts include market snapshot, constraining LLM outputs |
| Explanation Quality | Medium | Multi-source `reason` lists; quality is prompt-dependent |
| Debate Diversity | Medium | Bull/bear nodes produce distinct arguments |
| Risk Intervention Rate | High | Deterministic RSI and confidence thresholds |
| Pipeline Completion Rate | High | No crashes in test runs |
| Fallback Recovery Rate | Medium | Groq → Ollama routing works; needs per-call metrics |
| Average Latency | ~15s/symbol | Multi-agent is slower by design for richer output |
| Portfolio Awareness | High | Full holding + market snapshot passed through pipeline |
| Agent Coordination | Medium–High | LangGraph provides clean sequential state flow |
| Dashboard Usability | High | Premium UI with session persistence and Plotly charts |
| Paper Trade Integration | High | Trades update portfolio in real-time (session + backend) |

---

## 4. Strengths

1. **Modular agent design** — each node is independently testable and replaceable
2. **Pydantic enforcement** — all LLM outputs validated against typed schemas
3. **Fallback routing** — Groq → Ollama → safe defaults prevents pipeline failures
4. **LangGraph clarity** — explicit state flow makes the pipeline readable and debuggable
5. **Premium dashboard** — session-state persistence, Plotly visualizations, auto-updating portfolio
6. **Risk management** — deterministic safety checks before any recommendation
7. **Audit logging** — complete event trail for all operations

## 5. Weaknesses & Areas for Improvement

1. **Latency** — sequential LLM calls create high end-to-end time; parallelization of independent nodes would help
2. **Per-call observability** — `model_used` field is static; needs per-call provider/latency logging
3. **Parsing fragility** — while improved, a schema-first approach (function-calling) would be more robust
4. **No automated hallucination checks** — LLM-claimed facts aren't verified against market snapshot
5. **Scalability** — synchronous orchestration limits multi-portfolio concurrency

## 6. Bottleneck Analysis

| Bottleneck | Impact | Mitigation |
|------------|--------|------------|
| LLM inference latency | Primary — dominates pipeline time | Parallelize independent nodes, use faster models |
| Synchronous orchestration | Sequential execution limits throughput | LangGraph supports parallel edges |
| Per-symbol heavy tail | One slow node dominates e2e time | Add per-call timeouts + retries |
| JSON store I/O | Minor — file locking for concurrency | Migrate to database for production |

## 7. Recommendations

### Short-term
- Record per-LLM-call metadata (provider, model, latency, raw output) in audit
- Replace static `model_used` with per-call aggregated provider info
- Add per-call timeouts (8–12s) with bounded retries

### Medium-term
- Parallelize independent nodes (fundamental, technical, news, sentiment)
- Add Prometheus metrics: latency histograms, success/fallback/failure counts
- Implement automated fact-checking: compare LLM outputs against market snapshot

### Long-term
- Async worker pool for pipeline execution (Celery / FastAPI background tasks)
- Schema-first generation via function-calling APIs
- Human-in-the-loop review UI for production recommendations

### Research experiments
- Ablation: single-LLM vs multi-agent vs multi-agent-without-debate
- Measure explanation quality with human raters
- Robustness testing with noisy market data inputs

---

## 8. Final Assessment

| Dimension | Rating |
|-----------|:------:|
| Research Value | High |
| Code Quality | High |
| Production Readiness | Medium |
| Dashboard UX | High |
| Extensibility | High |

The system demonstrates principled agentic design with structured outputs, resilient orchestration, and a polished user experience. Production deployment requires better telemetry, parallelization, and hardened schema enforcement.

---

**Report Version**: 1.1
**Last Updated**: May 2026
