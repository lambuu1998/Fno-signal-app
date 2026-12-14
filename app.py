# QuantPulse Pro — Upstox Edition
# Educational scanner only. No order placement / auto-trading.
# Run: pip install -r requirements.txt && streamlit run app.py

import os, json, time, gzip, io
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import pandas as pd
import streamlit as st

IST = timezone(timedelta(hours=5, minutes=30))
BASE = "https://api.upstox.com"
MASTER_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.csv.gz"
DATA_DIR = Path(".qp_vault")
DATA_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="QuantPulse Pro — Upstox Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
.stApp {background:radial-gradient(circle at 15% 10%,#0f172a 0%,#050811 65%,#02040a 100%);color:#f8fafc}
.block-container {padding:.7rem 1rem 2rem;max-width:1540px}
header[data-testid="stHeader"],footer,#MainMenu {visibility:hidden}
.qp-top {background:linear-gradient(90deg,#0f172a,#1e293b);border:1px solid #38bdf855;border-radius:14px;padding:14px 18px;margin-bottom:12px}
.qp-card {background:#0d152a;border:1px solid #334155;border-radius:12px;padding:14px;margin:8px 0}
.qp-buy {border-left:6px solid #34d399}
.qp-sell {border-left:6px solid #f87171}
.qp-wait {border-left:6px solid #fbbf24}
.small {color:#94a3b8;font-size:12px}
</style>
""", unsafe_allow_html=True)

NIFTY_50 = [
"RELIANCE","HDFCBANK","BHARTIARTL","TCS","ICICIBANK","SBIN","INFY",
"BAJFINANCE","HINDUNILVR","ITC","LT","HCLTECH","SUNPHARMA","M&M",
"MARUTI","KOTAKBANK","AXISBANK","ULTRACEMCO","NTPC","TITAN",
"BAJAJFINSV","ONGC","ADANIPORTS","BEL","ADANIENT","POWERGRID",
"TATAMOTORS","COALINDIA","WIPRO","JSWSTEEL","NESTLEIND","BAJAJ-AUTO",
"ASIANPAINT","TATASTEEL","TRENT","GRASIM","JIOFIN","TECHM","SBILIFE",
"HDFCLIFE","EICHERMOT","HINDALCO","DIVISLAB","BPCL","BRITANNIA","CIPLA",
"SHRIRAMFIN","APOLLOHOSP","DRREDDY","HEROMOTOCO"
]

TF_CONFIG = {
    "1m": ("minutes", "1", "Scalp — use only for execution"),
    "5m": ("minutes", "5", "Intraday"),
    "15m": ("minutes", "15", "Intraday"),
    "30m": ("minutes", "30", "Intraday"),
    "1H": ("hours", "1", "Short swing"),
    "4H": ("hours", "4", "Swing"),
    "1D": ("days", "1", "Positional"),
}

def now_ist():
    return datetime.now(IST)

def market_state():
    n = now_ist()
    if n.weekday() > 4:
        return "MARKET CLOSED — WEEKEND"
    m = n.hour * 60 + n.minute
    return "MARKET OPEN" if 555 <= m < 930 else "MARKET CLOSED"

def api_get(path, token, params=None):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    r = requests.get(BASE + path, headers=headers, params=params, timeout=20)
    if r.status_code == 401:
        raise RuntimeError("Upstox access token invalid/expired. Generate a fresh token.")
    r.raise_for_status()
    payload = r.json()
    if payload.get("status") not in (None, "success"):
        raise RuntimeError(str(payload))
    return payload

@st.cache_data(ttl=86400, show_spinner=False)
def load_nse_master():
    r = requests.get(MASTER_URL, timeout=30)
    r.raise_for_status()
    raw = gzip.decompress(r.content)
    return pd.read_csv(io.BytesIO(raw), low_memory=False)

def build_stock_keys(master):
    # Instrument master field names may evolve; fail visibly rather than guess keys.
    cols = {c.lower(): c for c in master.columns}
    key_col = cols.get("instrument_key")
    symbol_col = cols.get("trading_symbol") or cols.get("tradingsymbol")
    segment_col = cols.get("segment")
    if not key_col or not symbol_col:
        raise RuntimeError("Upstox instrument master format changed; cannot safely map NSE symbols.")
    df = master.copy()
    if segment_col:
        df = df[df[segment_col].astype(str).str.contains("NSE_EQ", case=False, na=False)]
    return {
        str(row[symbol_col]).upper(): str(row[key_col])
        for _, row in df.iterrows()
        if pd.notna(row.get(symbol_col)) and pd.notna(row.get(key_col))
    }

def fetch_candles(token, instrument_key, tf):
    unit, interval, _ = TF_CONFIG[tf]
    today = now_ist().date()
    if tf in ("1m","5m","15m","30m"):
        # Intraday endpoint returns current trading-day candles.
        path = f"/v3/historical-candle/intraday/{requests.utils.quote(instrument_key, safe='')}/{unit}/{interval}"
    elif tf in ("1H", "4H"):
        # Historical hourly candles: Upstox V3 permits a quarter per request.
        to_date = today.isoformat()
        from_date = (today - timedelta(days=90)).isoformat()
        path = f"/v3/historical-candle/{requests.utils.quote(instrument_key, safe='')}/{unit}/{interval}/{to_date}/{from_date}"
    else:
        # Daily history: fetch enough bars for momentum and volume baselines.
        to_date = today.isoformat()
        from_date = (today - timedelta(days=420)).isoformat()
        path = f"/v3/historical-candle/{requests.utils.quote(instrument_key, safe='')}/{unit}/{interval}/{to_date}/{from_date}"
    data = api_get(path, token)
    candles = data.get("data", {}).get("candles", [])
    if not candles:
        return pd.DataFrame()
    df = pd.DataFrame(candles, columns=["timestamp","Open","High","Low","Close","Volume","OI"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    for c in ["Open","High","Low","Close","Volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["timestamp","Open","High","Low","Close"]).sort_values("timestamp")
    # Avoid acting on a still-forming candle. For intraday, ignore the newest bar.
    if tf in ("1m", "5m", "15m", "30m", "1H", "4H") and len(df) > 1:
        df = df.iloc[:-1].copy()
    # During market hours, do not use today's unfinished daily candle.
    if tf == "1D" and market_state() == "MARKET OPEN" and len(df) > 1:
        if df.iloc[-1]["timestamp"].date() == today:
            df = df.iloc[:-1].copy()
    return df.reset_index(drop=True)

def atr(df, n=14):
    prev = df["Close"].shift(1)
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev).abs(),
        (df["Low"] - prev).abs()
    ], axis=1).max(axis=1)
    return float(tr.rolling(n).mean().iloc[-1]) if len(df) >= n else float(tr.mean())

def make_trade(symbol, name, strategy, tf, side, df, reason, risk_unit=None):
    # Prices always come from actual OHLC, not synthetic Heikin-Ashi candles.
    last = df.iloc[-1]
    entry = float(last["Close"])
    a = max(atr(df), entry * 0.002)
    recent = df.tail(8)
    if side == "BUY":
        sl = min(float(recent["Low"].min()), entry - 1.1*a)
        risk = max(entry-sl, 0.5*a)
        t1, t2 = entry + 1.5*risk, entry + 2.0*risk
    else:
        sl = max(float(recent["High"].max()), entry + 1.1*a)
        risk = max(sl-entry, 0.5*a)
        t1, t2 = entry - 1.5*risk, entry - 2.0*risk
    stamp = now_ist()
    return {
        "uid": f"{symbol}_{strategy}_{tf}_{side}_{stamp.strftime('%Y%m%d%H%M')}",
        "symbol": symbol, "name": name, "strategy": strategy, "tf": tf,
        "side": side, "reason": reason, "entry": round(entry,2),
        "ltp": round(entry,2), "sl": round(sl,2), "t1": round(t1,2),
        "t2": round(t2,2), "status": "PAPER — OPEN",
        "time_str": stamp.strftime("%d-%b-%Y %H:%M:%S IST"),
        "sort_ts": stamp.timestamp(), "horizon": TF_CONFIG[tf][2],
        "volume": int(last.get("Volume",0) or 0)
    }

def strategy_timeseries(symbol, name, tf, df):
    # Price-only multi-bar direction + range breakout; no indicator dependency.
    if len(df) < 30: return None
    last = df.iloc[-1]
    prior = df.iloc[-21:-1]
    hi, lo = float(prior["High"].max()), float(prior["Low"].min())
    if float(last["Close"]) > hi and float(last["Close"]) > float(df["Close"].iloc[-6]):
        return make_trade(symbol,name,"1. Time-Series Momentum",tf,"BUY",df,
                          "Close above prior 20-bar high; 5-bar momentum positive")
    if float(last["Close"]) < lo and float(last["Close"]) < float(df["Close"].iloc[-6]):
        return make_trade(symbol,name,"1. Time-Series Momentum",tf,"SELL",df,
                          "Close below prior 20-bar low; 5-bar momentum negative")
    return None

def strategy_stock_momentum(symbol, name, df):
    # Daily relative momentum + volume expansion.
    if len(df) < 25: return None
    last = df.iloc[-1]
    avg_vol = float(df["Volume"].iloc[-21:-1].mean())
    avg_vol = max(avg_vol, 1)
    hi = float(df["High"].iloc[-21:-1].max())
    lo = float(df["Low"].iloc[-21:-1].min())
    vol_ok = float(last["Volume"]) >= 1.3 * avg_vol
    if float(last["Close"]) > hi and vol_ok:
        return make_trade(symbol,name,"2. Stock Momentum","1D","BUY",df,
                          f"20-day high breakout + volume {float(last['Volume'])/avg_vol:.1f}x average")
    if float(last["Close"]) < lo and vol_ok:
        return make_trade(symbol,name,"2. Stock Momentum","1D","SELL",df,
                          f"20-day low breakdown + volume {float(last['Volume'])/avg_vol:.1f}x average")
    return None

def strategy_intraday(symbol, name, tf, df):
    # Opening range breakout; first 15 minutes define the range.
    if tf not in ("1m", "5m", "15m") or len(df) < 8: return None
    d = df.copy()
    d["day"] = d["timestamp"].dt.date
    today = d[d["day"] == now_ist().date()]
    if len(today) < 5: return None
    # Define the first 15 minutes consistently on each chart.
    opening_n = 15 if tf == "1m" else (3 if tf == "5m" else 1)
    opening = today.head(opening_n)
    if len(opening) < opening_n: return None
    or_high, or_low = float(opening["High"].max()), float(opening["Low"].min())
    last = today.iloc[-1]
    baseline = today["Volume"].iloc[-21:-1].mean() if len(today) > 5 else today["Volume"].iloc[:-1].mean()
    baseline = max(float(baseline or 0), 1)
    vol_ok = float(last["Volume"]) >= 1.25 * baseline
    if float(last["Close"]) > or_high and vol_ok:
        return make_trade(symbol,name,"3. Intraday Momentum",tf,"BUY",today,
                          f"15m opening-range breakout + relative volume {float(last['Volume'])/baseline:.1f}x")
    if float(last["Close"]) < or_low and vol_ok:
        return make_trade(symbol,name,"3. Intraday Momentum",tf,"SELL",today,
                          f"15m opening-range breakdown + relative volume {float(last['Volume'])/baseline:.1f}x")
    return None

def read_log():
    iso_year, iso_week, _ = now_ist().isocalendar()
    path = DATA_DIR / f"signals_{iso_year}_W{iso_week:02d}.json"
    if path.exists():
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return []
    return []

def save_log(rows):
    iso_year, iso_week, _ = now_ist().isocalendar()
    path = DATA_DIR / f"signals_{iso_year}_W{iso_week:02d}.json"
    path.write_text(json.dumps(rows[:500], indent=2), encoding="utf-8")

def render_signal(s):
    cls = "qp-buy" if s["side"] == "BUY" else "qp-sell"
    st.markdown(f"""
    <div class="qp-card {cls}">
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">
        <div><b style="font-size:18px">{s['name']}</b> &nbsp; <b>{s['side']}</b>
        <span class="small"> | {s['strategy']} | {s['tf']}</span></div>
        <b>{s['status']}</b>
      </div>
      <div class="small">{s['reason']} • {s['time_str']} • {s['horizon']}</div>
      <div style="display:flex;gap:22px;flex-wrap:wrap;margin-top:10px">
        <span>ENTRY <b>₹{s['entry']}</b></span>
        <span>STOP <b style="color:#f87171">₹{s['sl']}</b></span>
        <span>TARGET 1 <b style="color:#34d399">₹{s['t1']}</b></span>
        <span>TARGET 2 <b style="color:#34d399">₹{s['t2']}</b></span>
      </div>
    </div>""", unsafe_allow_html=True)

st.markdown('<div class="qp-top"><h2 style="margin:0;color:#38bdf8">⚡ QUANTPULSE PRO</h2><span class="small">UPSTOX DATA • THREE-STRATEGY SCANNER • PAPER SIGNALS ONLY</span></div>', unsafe_allow_html=True)

with st.sidebar:
    st.subheader("Upstox connection")
    try:
        saved_token = st.secrets["UPSTOX_ACCESS_TOKEN"]
    except Exception:
        saved_token = ""
    token = st.text_input("Upstox Access Token", type="password", value=saved_token)
    st.caption("Token ko GitHub code mein kabhi paste mat karna. Access token expire ho sakta hai.")
    st.divider()
    st.subheader("Index instrument keys")
    nifty_key = st.text_input("NIFTY 50 key", "NSE_INDEX|Nifty 50")
    bank_key = st.text_input("BANK NIFTY key", "NSE_INDEX|Nifty Bank")
    sensex_key = st.text_input("SENSEX key", "BSE_INDEX|SENSEX")
    st.divider()
    st.subheader("Scanner controls")
    scan_stocks = st.checkbox("Scan Top 50 NSE stocks", True)
    scan_indices = st.checkbox("Scan NIFTY / BANK NIFTY / SENSEX", True)
    include_intraday = st.checkbox("Intraday strategy (1m / 5m / 15m)", True)
    include_hourly = st.checkbox("Time-series strategy (1H / 4H)", True)
    include_daily = st.checkbox("Daily momentum strategy (1D)", True)
    st.caption("No auto-orders. All signals are for manual review / paper trading.")

col1,col2,col3 = st.columns(3)
col1.metric("Market status", market_state())
col2.metric("Scanner", "Upstox API" if token else "Token required")
col3.metric("Strategies", "3 active")

st.warning("Safety: This app generates research signals only. It does not place orders. Targets are ATR-based scenarios, not guaranteed prices. Verify liquidity, spread, charges and the live quote before any trade.")

if "qp_signals" not in st.session_state:
    st.session_state.qp_signals = read_log()
if "qp_last_scan" not in st.session_state:
    st.session_state.qp_last_scan = "Not scanned yet"

scan_col, refresh_col = st.columns([1,3])
with scan_col:
    run_scan = st.button("🔍 RUN SCAN NOW", type="primary", use_container_width=True)
with refresh_col:
    st.caption(f"Last scan: {st.session_state.qp_last_scan} • Refresh manually to control API usage.")

if run_scan:
    if not token:
        st.error("Sidebar mein Upstox Access Token enter karo.")
    else:
        try:
            with st.spinner("Upstox candles fetch aur strategies evaluate ho rahi hain..."):
                master = load_nse_master()
                stock_keys = build_stock_keys(master)
                universe = []
                if scan_indices:
                    universe += [
                        ("NIFTY 50", nifty_key, True),
                        ("BANK NIFTY", bank_key, True),
                        ("SENSEX", sensex_key, True),
                    ]
                if scan_stocks:
                    for sym in NIFTY_50:
                        key = stock_keys.get(sym)
                        if key: universe.append((sym,key,False))
                found, errors, high_low = [], [], []
                for name,key,is_index in universe:
                    # Three distinct strategy families, each on its intended timeframe.
                    requests_to_make = []
                    if include_intraday:
                        requests_to_make += [(tf,"intraday") for tf in ("1m","5m","15m")]
                    if include_hourly:
                        requests_to_make += [(tf,"trend") for tf in ("1H","4H")]
                    if include_daily:
                        requests_to_make += [("1D","daily")]
                    for tf,kind in requests_to_make:
                        try:
                            df = fetch_candles(token,key,tf)
                            if df.empty: continue
                            if tf == "1D" and len(df) >= 30:
                                last_px = float(df["Close"].iloc[-1])
                                hi_52 = float(df["High"].tail(252).max())
                                lo_52 = float(df["Low"].tail(252).min())
                                if last_px >= hi_52 * 0.995:
                                    high_low.append({"name": name, "price": round(last_px,2), "tag": "Near 52W HIGH"})
                                elif last_px <= lo_52 * 1.005:
                                    high_low.append({"name": name, "price": round(last_px,2), "tag": "Near 52W LOW"})
                            sig = None
                            if kind == "intraday":
                                sig = strategy_intraday(name,name,tf,df)
                            elif kind == "trend":
                                sig = strategy_timeseries(name,name,tf,df)
                            elif kind == "daily" and not is_index:
                                sig = strategy_stock_momentum(name,name,df)
                            if sig: 
                                sig["instrument_key"] = key
                                found.append(sig)
                        except Exception as e:
                            errors.append(f"{name} {tf}: {e}")
                # De-duplicate same symbol/strategy/timeframe/direction; append to daily journal.
                old = st.session_state.qp_signals
                seen = {x.get("uid") for x in old}
                fresh = [x for x in found if x["uid"] not in seen]
                st.session_state.qp_signals = (fresh + old)[:500]
                save_log(st.session_state.qp_signals)
                st.session_state.qp_last_scan = now_ist().strftime("%d-%b %H:%M:%S IST")
                st.session_state.qp_high_low = high_low
                if fresh:
                    st.toast(f"{len(fresh)} new QuantPulse signal(s) found", icon="🔔")
                st.success(f"Scan complete: {len(found)} signals found; {len(fresh)} new signals.")
                if errors:
                    with st.expander(f"Data/API warnings ({len(errors)})"):
                        st.write("\n".join(errors[:40]))
        except Exception as e:
            st.error(f"Scan failed: {e}")

if "qp_high_low" not in st.session_state:
    st.session_state.qp_high_low = []

tab1,tab2,tab3,tab4,tab5,tab6 = st.tabs([
    "📊 INDICES / ALL SIGNALS","📈 TOP 50 STOCKS","🌙 BTST / DAILY","🚀 52W HIGH-LOW","🗂️ 7-DAY LOG","ℹ️ STRATEGY RULES"
])
signals = st.session_state.qp_signals
with tab1:
    rows = [s for s in signals if s["name"] in ("NIFTY 50", "BANK NIFTY", "SENSEX")]
    if not rows: st.info("No index signal. Run scan; NO TRADE is a valid result.")
    for s in rows[:100]: render_signal(s)
with tab2:
    rows = [s for s in signals if s["name"] not in ("NIFTY 50", "BANK NIFTY", "SENSEX")]
    if not rows: st.info("No Top 50 stock signal yet.")
    for s in rows[:100]: render_signal(s)
with tab3:
    rows = [s for s in signals if s["tf"] == "1D"]
    if not rows: st.info("No daily / BTST setup.")
    for s in rows[:100]: render_signal(s)
with tab4:
    if st.session_state.qp_high_low:
        st.dataframe(pd.DataFrame(st.session_state.qp_high_low), use_container_width=True, hide_index=True)
    else:
        st.info("52-week high/low list will populate after a scan with daily data.")
with tab5:
    if signals:
        df_log = pd.DataFrame(signals)
        cols = [c for c in ["time_str","name","strategy","tf","side","entry","sl","t1","t2","status","reason"] if c in df_log]
        st.dataframe(df_log[cols], use_container_width=True, hide_index=True)
        st.download_button("Download today's signal log (CSV)", df_log[cols].to_csv(index=False), "quantpulse_signals.csv", "text/csv")
    else:
        st.info("Today's signal history will appear here.")

with tab6:
    st.markdown("""
    **1. Time-Series Momentum (1H / 4H)**  
    BUY/SELL only when price closes beyond the previous 20-bar high/low and 5-bar direction agrees. Historical intraday candle availability is limited by Upstox API.

    **2. Stock Momentum (1D)**  
    Daily close breaks the previous 20-day high/low and current volume is at least 1.3× the prior 20-day average.

    **3. Intraday Momentum (5m / 15m)**  
    First 15 minutes define the opening range. A later completed candle closes outside that range with relative volume confirmation.

    **Risk model**  
    Stop and targets are ATR / recent-swing estimates using actual OHLC prices. They do not guarantee execution or profit. For cash equity, short signals are intraday-only; do not carry short positions overnight.

    **Data limits**  
    Upstox V3 intraday candles are for the current trading day. Historical minute/hour candles have API lookback limits; daily candles have longer history. Missing or stale data must be treated as NO TRADE.
    """)

st.caption("QuantPulse Pro • Upstox API • Manual scan • Paper signals only • Never treat a signal as an instruction to trade blindly.")
