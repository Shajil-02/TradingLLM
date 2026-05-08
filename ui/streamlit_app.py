import requests, streamlit as st, pandas as pd, plotly.graph_objects as go, json

API = "http://127.0.0.1:8000"

st.set_page_config(page_title="TradingLLM Agent", layout="wide", initial_sidebar_state="expanded")

# ── CSS Theme ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.block-container { padding-top: 1.5rem; }

.glass-card {
    background: linear-gradient(135deg, rgba(30,30,60,0.85), rgba(20,20,45,0.95));
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px; padding: 1.5rem; margin-bottom: 1rem;
    backdrop-filter: blur(12px); box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.metric-card {
    background: linear-gradient(135deg, #1a1a3e, #12122a);
    border: 1px solid rgba(99,102,241,0.25); border-radius: 14px;
    padding: 1.2rem; text-align: center;
}
.metric-val { font-size: 1.8rem; font-weight: 800; background: linear-gradient(135deg, #818cf8, #6366f1); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.metric-label { font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }
.badge { display: inline-block; padding: 4px 14px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; }
.badge-buy { background: rgba(34,197,94,0.15); color: #22c55e; border: 1px solid rgba(34,197,94,0.3); }
.badge-sell { background: rgba(239,68,68,0.15); color: #ef4444; border: 1px solid rgba(239,68,68,0.3); }
.badge-hold { background: rgba(234,179,8,0.15); color: #eab308; border: 1px solid rgba(234,179,8,0.3); }
.rec-card {
    background: linear-gradient(135deg, rgba(25,25,55,0.9), rgba(15,15,35,0.95));
    border: 1px solid rgba(99,102,241,0.15); border-radius: 14px;
    padding: 1.3rem; margin-bottom: 0.8rem;
}
.header-gradient {
    background: linear-gradient(135deg, #6366f1, #8b5cf6, #a78bfa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    font-weight: 800; font-size: 1.8rem; margin-bottom: 0.3rem;
}
.sub-text { color: #94a3b8; font-size: 0.85rem; }
div[data-testid="stSidebar"] { background: linear-gradient(180deg, #0f0f23, #1a1a3e) !important; }
div[data-testid="stSidebar"] .stRadio label { color: #e2e8f0 !important; font-weight: 500; }
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    font-weight: 600 !important; padding: 0.5rem 1.5rem !important;
    transition: all 0.3s ease !important;
}
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 20px rgba(99,102,241,0.4) !important; }
</style>
""", unsafe_allow_html=True)

# ── Session State Init ───────────────────────────────────────────────────────
for k, v in {"portfolio_id": None, "portfolio_data": None, "run_data": None, "trades": [], "eval_data": None, "active_tab": "🏠 Dashboard"}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ──────────────────────────────────────────────────────────────────
def api_get(path):
    try: r = requests.get(f"{API}{path}", timeout=120); r.raise_for_status(); return r.json()
    except Exception as e: st.error(f"API error: {e}"); return None

def api_post(path, **kw):
    try: r = requests.post(f"{API}{path}", timeout=300, **kw); r.raise_for_status(); return r.json()
    except Exception as e: st.error(f"API error: {e}"); return None

def api_put(path, payload):
    try: r = requests.put(f"{API}{path}", json=payload, timeout=60); r.raise_for_status(); return r.json()
    except Exception as e: st.error(f"API error: {e}"); return None

def metric_html(label, value, prefix="", suffix=""):
    return f'<div class="metric-card"><div class="metric-val">{prefix}{value}{suffix}</div><div class="metric-label">{label}</div></div>'

def badge(action):
    cls = {"BUY": "badge-buy", "SELL": "badge-sell"}.get(action, "badge-hold")
    return f'<span class="badge {cls}">{action}</span>'

def load_portfolio_by_id(pid):
    data = api_get(f"/portfolio/{pid}")
    if data:
        st.session_state.portfolio_id = pid
        st.session_state.portfolio_data = data
        st.session_state.run_data = None
        st.session_state.trades = []
        return True
    return False

def refresh_trades():
    data = api_get("/paper/list")
    if data:
        st.session_state.trades = [t for t in data if t.get("run_id") in [r.get("run_id","") for r in ([st.session_state.run_data] if st.session_state.run_data else [])]]

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="header-gradient">TradingLLM</div>', unsafe_allow_html=True)
    st.markdown('<p class="sub-text">Multi-Agent Trading Intelligence</p>', unsafe_allow_html=True)
    st.markdown("---")
    tab = st.radio("Navigation", ["🏠 Dashboard", "📂 Load Portfolio", "🚀 Run Pipeline", "💼 Paper Trade", "📊 Evaluation"], index=["🏠 Dashboard", "📂 Load Portfolio", "🚀 Run Pipeline", "💼 Paper Trade", "📊 Evaluation"].index(st.session_state.active_tab), label_visibility="collapsed")
    st.session_state.active_tab = tab
    st.markdown("---")
    if st.session_state.portfolio_data:
        p = st.session_state.portfolio_data
        st.markdown(f"**Active:** {p.get('portfolio_name','N/A')}")
        st.markdown(f"**Mode:** `{p.get('portfolio_mode','paper')}`")
        st.markdown(f"**Cash:** ₹{p.get('cash_balance',0):,.2f}")
        st.markdown(f"**Holdings:** {len(p.get('holdings',[]))}")
    else:
        st.caption("No portfolio loaded")

# ═══════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
if tab == "🏠 Dashboard":
    st.markdown('<div class="header-gradient">Portfolio Dashboard</div>', unsafe_allow_html=True)
    p = st.session_state.portfolio_data
    if not p:
        st.info("👈 Load a portfolio first from the **Load Portfolio** tab to see your dashboard.")
        st.stop()

    holdings = p.get("holdings", [])
    cash = p.get("cash_balance", 0)
    total_invested = sum(h["quantity"] * h["average_buy_price"] for h in holdings)
    total_value = total_invested + cash

    # Metric row
    cols = st.columns(4)
    for col, (lbl, val) in zip(cols, [("Total Value", f"₹{total_value:,.0f}"), ("Cash Balance", f"₹{cash:,.0f}"), ("Invested", f"₹{total_invested:,.0f}"), ("Holdings", str(len(holdings)))]):
        with col: st.markdown(metric_html(lbl, val), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.2, 1])

    with c1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 📋 Holdings")
        if holdings:
            df = pd.DataFrame(holdings)
            df["value"] = df["quantity"] * df["average_buy_price"]
            df.columns = [c.replace("_"," ").title() for c in df.columns]
            st.dataframe(df[["Symbol","Exchange","Quantity","Average Buy Price","Value"]], use_container_width=True, hide_index=True)
        else:
            st.caption("No holdings found.")
        st.markdown('</div>', unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🍩 Allocation")
        if holdings:
            labels = [h["symbol"] for h in holdings] + ["Cash"]
            values = [h["quantity"] * h["average_buy_price"] for h in holdings] + [cash]
            fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.55,
                marker=dict(colors=["#6366f1","#8b5cf6","#a78bfa","#c4b5fd","#22c55e","#38bdf8","#f59e0b"][:len(labels)]),
                textinfo="label+percent", textfont_size=12))
            fig.update_layout(showlegend=False, margin=dict(t=10,b=10,l=10,r=10), height=320,
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0")
            st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Portfolio info
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    ic1, ic2, ic3 = st.columns(3)
    ic1.markdown(f"**Portfolio ID**\n\n`{p.get('portfolio_id','N/A')}`")
    ic2.markdown(f"**Currency**\n\n`{p.get('base_currency','INR')}`")
    ic3.markdown(f"**Created**\n\n`{p.get('created_at','N/A')[:19]}`")
    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# LOAD PORTFOLIO
# ═══════════════════════════════════════════════════════════════════════════════
elif tab == "📂 Load Portfolio":
    st.markdown('<div class="header-gradient">Load Portfolio</div>', unsafe_allow_html=True)

    t1, t2 = st.tabs(["🔑 Load by ID", "📤 Upload CSV"])

    with t1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        pid = st.text_input("Portfolio ID", placeholder="Paste your portfolio UUID here...")
        if st.button("🔍 Load Portfolio", key="load_pid"):
            if not pid.strip():
                st.warning("Please enter a portfolio ID.")
            else:
                with st.spinner("Fetching portfolio..."):
                    if load_portfolio_by_id(pid.strip()):
                        st.success(f"✅ Portfolio **{st.session_state.portfolio_data['portfolio_name']}** loaded!")
                        st.balloons()
                    else:
                        st.error("Portfolio not found. Check the ID.")
        st.markdown('</div>', unsafe_allow_html=True)

        # Show existing portfolios
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 📚 Existing Portfolios")
        if st.button("Refresh List", key="refresh_plist"):
            st.session_state._plist = api_get("/portfolio/list")
        plist = st.session_state.get("_plist")
        if plist:
            for pp in plist:
                col_a, col_b = st.columns([3, 1])
                col_a.markdown(f"**{pp['portfolio_name']}** — `{pp['portfolio_id'][:12]}…` — ₹{pp['cash_balance']:,.0f} cash — {len(pp.get('holdings',[]))} stocks")
                if col_b.button("Load", key=f"ld_{pp['portfolio_id']}"):
                    load_portfolio_by_id(pp['portfolio_id'])
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with t2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        pname = st.text_input("Portfolio Name", "My Portfolio")
        cc1, cc2 = st.columns(2)
        cash_bal = cc1.number_input("Cash Balance (₹)", min_value=0.0, value=50000.0, step=1000.0)
        mode = cc2.selectbox("Mode", ["paper", "demo", "live"])
        currency = st.text_input("Base Currency", "INR")
        file = st.file_uploader("Upload CSV", type=["csv"])
        st.caption("Required columns: `symbol, exchange, quantity, average_buy_price`")
        if st.button("📤 Upload & Load", key="upload_csv"):
            if not file:
                st.warning("Choose a CSV file first.")
            else:
                with st.spinner("Uploading..."):
                    res = api_post("/portfolio/upload-csv", files={"file": file}, data={"portfolio_name": pname, "cash_balance": str(cash_bal), "portfolio_mode": mode, "base_currency": currency})
                    if res:
                        st.session_state.portfolio_id = res["portfolio_id"]
                        st.session_state.portfolio_data = res
                        st.session_state.run_data = None
                        st.success(f"✅ Portfolio **{pname}** created!")
                        st.balloons()
        st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# RUN PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════
elif tab == "🚀 Run Pipeline":
    st.markdown('<div class="header-gradient">Agent Pipeline</div>', unsafe_allow_html=True)
    p = st.session_state.portfolio_data
    if not p:
        st.warning("Load a portfolio first.")
        st.stop()

    st.markdown(f'<div class="glass-card"><b>Active Portfolio:</b> {p["portfolio_name"]} &nbsp;|&nbsp; <b>Holdings:</b> {len(p.get("holdings",[]))} &nbsp;|&nbsp; <b>Cash:</b> ₹{p["cash_balance"]:,.0f}</div>', unsafe_allow_html=True)

    if st.button("🧠 Run Multi-Agent Analysis", key="run_pipe", type="primary"):
        with st.spinner("Running 10-node agent pipeline... (Fundamental → Technical → News → Sentiment → Bull → Bear → Trader → Risk → Finalize)"):
            res = api_post(f"/pipeline/run/{st.session_state.portfolio_id}")
            if res:
                st.session_state.run_data = res
                st.success(f"✅ Pipeline complete — Run ID: `{res['run_id'][:12]}…`")

    run = st.session_state.run_data
    if run:
        recs = run.get("recommendations", [])
        st.markdown(f"### 📊 Recommendations ({len(recs)} stocks)")

        for rec in recs:
            action = rec.get("action", "HOLD")
            conf = rec.get("confidence", 0)
            st.markdown(f"""<div class="rec-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <div><span style="font-size:1.3rem;font-weight:700;color:#e2e8f0;">{rec.get('symbol','?')}</span>
                    <span class="sub-text" style="margin-left:8px;">{rec.get('exchange','')}</span></div>
                    {badge(action)}
                </div></div>""", unsafe_allow_html=True)

            mc = st.columns(4)
            mc[0].metric("Confidence", f"{conf:.0f}%")
            mc[1].metric("Entry", f"₹{rec.get('entry_low') or 0:,.0f} - ₹{rec.get('entry_high') or 0:,.0f}")
            mc[2].metric("Stop Loss", f"₹{rec.get('stop_loss') or 0:,.0f}")
            mc[3].metric("Target", f"₹{rec.get('target') or 0:,.0f}")

            # Confidence bar
            bar_color = "#22c55e" if conf >= 70 else "#eab308" if conf >= 50 else "#ef4444"
            st.markdown(f'<div style="background:#1e1e3e;border-radius:8px;height:8px;margin:4px 0 8px;"><div style="width:{conf}%;background:{bar_color};height:100%;border-radius:8px;"></div></div>', unsafe_allow_html=True)

            with st.expander("Details"):
                col_r, col_m = st.columns(2)
                with col_r:
                    st.markdown("**Reasons:**")
                    for r in rec.get("reason", []):
                        st.markdown(f"• {r}")
                with col_m:
                    st.markdown(f"**Risk Note:** {rec.get('risk_note','N/A')}")
                    st.markdown(f"**RSI:** {rec.get('market_rsi',0):.1f} &nbsp;|&nbsp; **Trend:** {rec.get('market_trend','N/A')}")
                    st.markdown(f"**Latency:** {rec.get('latency_ms',0):,}ms &nbsp;|&nbsp; **Model:** {rec.get('model_used','N/A')}")

# ═══════════════════════════════════════════════════════════════════════════════
# PAPER TRADE
# ═══════════════════════════════════════════════════════════════════════════════
elif tab == "💼 Paper Trade":
    st.markdown('<div class="header-gradient">Paper Trading</div>', unsafe_allow_html=True)
    p = st.session_state.portfolio_data
    run = st.session_state.run_data

    if not p:
        st.warning("Load a portfolio first.")
        st.stop()
    if not run:
        st.info("Run the pipeline first to get recommendations.")
        st.stop()

    recs = run.get("recommendations", [])
    st.markdown(f'<div class="glass-card"><b>Cash Available:</b> ₹{p["cash_balance"]:,.2f}</div>', unsafe_allow_html=True)

    for i, rec in enumerate(recs):
        action = rec.get("action", "HOLD")
        symbol = rec.get("symbol", "?")
        price = rec.get("entry_high") or rec.get("entry_low") or 0

        st.markdown(f"""<div class="rec-card"><div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:1.1rem;font-weight:700;color:#e2e8f0;">{symbol}</span>
            {badge(action)} </div>
            <div class="sub-text" style="margin-top:6px;">Price: ₹{price:,.2f} &nbsp;|&nbsp; Confidence: {rec.get('confidence',0):.0f}%</div></div>""", unsafe_allow_html=True)

        if action != "HOLD" and price > 0:
            tc1, tc2 = st.columns([1, 2])
            qty = tc1.number_input("Qty", min_value=1, value=1, key=f"qty_{i}")
            cost = price * qty
            tc2.markdown(f"<br>Estimated cost: **₹{cost:,.2f}**", unsafe_allow_html=True)

            if action == "BUY" and cost > p["cash_balance"]:
                st.warning(f"Insufficient cash. Need ₹{cost:,.2f}, have ₹{p['cash_balance']:,.2f}")
            elif st.button(f"✅ Confirm {action} {symbol}", key=f"trade_{i}"):
                with st.spinner("Executing paper trade..."):
                    res = api_post(f"/paper/confirm/{run['run_id']}/{symbol}", params={"quantity": qty})
                    if res:
                        # Update portfolio in session
                        if action == "BUY":
                            p["cash_balance"] -= cost
                            found = False
                            for h in p["holdings"]:
                                if h["symbol"] == symbol:
                                    old_val = h["quantity"] * h["average_buy_price"]
                                    h["quantity"] += qty
                                    h["average_buy_price"] = (old_val + cost) / h["quantity"]
                                    found = True
                                    break
                            if not found:
                                p["holdings"].append({"symbol": symbol, "exchange": rec.get("exchange","NSE"), "quantity": qty, "average_buy_price": price, "isin": None, "asset_class": "equity", "target_weight": None})
                        elif action == "SELL":
                            p["cash_balance"] += cost
                            for h in p["holdings"]:
                                if h["symbol"] == symbol:
                                    h["quantity"] = max(0, h["quantity"] - qty)
                                    break
                            p["holdings"] = [h for h in p["holdings"] if h["quantity"] > 0]

                        # Persist to backend
                        api_put(f"/portfolio/{st.session_state.portfolio_id}", {"cash_balance": p["cash_balance"], "holdings": p["holdings"]})
                        st.session_state.portfolio_data = p
                        st.success(f"✅ {action} {qty}x {symbol} @ ₹{price:,.2f} executed!")
                        st.rerun()
        else:
            if action == "HOLD":
                st.caption("ℹ️ HOLD recommendation — no trade action needed.")

    # Trade history
    st.markdown("---")
    st.markdown("### 📜 Trade History")
    trades = api_get("/paper/list")
    if trades:
        df = pd.DataFrame(trades)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.caption("No trades yet.")

# ═══════════════════════════════════════════════════════════════════════════════
# EVALUATION
# ═══════════════════════════════════════════════════════════════════════════════
elif tab == "📊 Evaluation":
    st.markdown('<div class="header-gradient">System Evaluation</div>', unsafe_allow_html=True)

    if st.button("🔄 Refresh Evaluation", key="refresh_eval"):
        st.session_state.eval_data = api_get("/pipeline/evaluation/summary")

    ev = st.session_state.eval_data
    if not ev:
        st.info("Click **Refresh Evaluation** to load system-wide analytics.")
        st.stop()

    # Metrics row
    cols = st.columns(4)
    for col, (lbl, val) in zip(cols, [("Total Runs", ev.get("total_runs",0)), ("Recommendations", ev.get("total_recommendations",0)), ("Avg Confidence", f"{ev.get('avg_confidence',0)}%"), ("Paper Trades", ev.get("paper_trades",0))]):
        with col: st.markdown(metric_html(lbl, val), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 📊 Action Distribution")
        labels = ["BUY", "SELL", "HOLD"]
        values = [ev.get("buy_count",0), ev.get("sell_count",0), ev.get("hold_count",0)]
        colors = ["#22c55e", "#ef4444", "#eab308"]
        fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.5, marker=dict(colors=colors), textinfo="label+value+percent", textfont_size=13))
        fig.update_layout(showlegend=False, margin=dict(t=10,b=10,l=10,r=10), height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🎯 Confidence & Risk")
        conf = ev.get("avg_confidence", 0)
        risk = ev.get("risk_block_rate", 0) * 100
        fig = go.Figure()
        fig.add_trace(go.Bar(x=["Avg Confidence"], y=[conf], marker_color="#6366f1", text=[f"{conf}%"], textposition="outside", name="Confidence"))
        fig.add_trace(go.Bar(x=["Risk Block Rate"], y=[risk], marker_color="#ef4444", text=[f"{risk:.0f}%"], textposition="outside", name="Risk Block"))
        fig.update_layout(yaxis_range=[0, 100], showlegend=False, margin=dict(t=20,b=10,l=10,r=10), height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0", yaxis=dict(gridcolor="rgba(255,255,255,0.05)"))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Summary card
    st.markdown(f"""<div class="glass-card">
        <div style="display:flex;justify-content:space-around;text-align:center;">
            <div><div style="font-size:2rem;">🟢</div><div style="font-size:1.5rem;font-weight:700;color:#22c55e;">{ev.get('buy_count',0)}</div><div class="sub-text">Buy Signals</div></div>
            <div><div style="font-size:2rem;">🔴</div><div style="font-size:1.5rem;font-weight:700;color:#ef4444;">{ev.get('sell_count',0)}</div><div class="sub-text">Sell Signals</div></div>
            <div><div style="font-size:2rem;">🟡</div><div style="font-size:1.5rem;font-weight:700;color:#eab308;">{ev.get('hold_count',0)}</div><div class="sub-text">Hold Signals</div></div>
            <div><div style="font-size:2rem;">📈</div><div style="font-size:1.5rem;font-weight:700;color:#6366f1;">{ev.get('paper_trades',0)}</div><div class="sub-text">Trades Done</div></div>
        </div></div>""", unsafe_allow_html=True)