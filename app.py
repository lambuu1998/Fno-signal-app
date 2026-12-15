import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import threading
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import pytz

# ==========================================
# 1. PAGE CONFIG & ULTRA-SMOOTH THEME
# ==========================================
st.set_page_config(
    page_title="QuantPulse Pro | Live Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "quantpulse_7d_vault.json"

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #090b10;
        color: #e2e8f0;
    }
    .block-container {
        padding-top: 0.7rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 1400px !important;
    }
    header, footer, #MainMenu, [data-testid="stStatusWidget"] {
        visibility: hidden !important;
        display: none !important;
    }
    [data-testid="stAppViewBlockContainer"], .element-container, .stMarkdown {
        opacity: 1 !important;
        transition: none !important;
    }

    /* Compact Top Bar */
    .qp-bar {
        background: #111622;
        border: 1px solid #1e293b;
        border-radius: 10px;
        padding: 10px 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .qp-logo {
        font-size: 1.15rem;
        font-weight: 800;
        color: #f8fafc;
        letter-spacing: -0.3px;
    }
    .qp-live-dot {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #10b981;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 3px 10px;
        border-radius: 999px;
    }

    /* Clean Swipeable Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #0f141f;
        padding: 5px;
        border-radius: 10px;
        border: 1px solid #1e293b;
    }
    .stTabs [data-baseweb="tab"] {
        flex: 1;
        justify-content: center;
        height: 40px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 0.88rem;
        color: #94a3b8;
        background: transparent;
        border: none !important;
    }
    .stTabs [aria-selected="true"] {
        background: #2563eb !important;
        color: #ffffff !important;
    }
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* Section Header */
    .sec-hdr {
        font-size: 0.8rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        margin: 10px 0 6px 2px;
    }

    /* Slim Active Signal Strip */
    .live-strip {
        background: #101520;
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 8px 12px;
        margin-bottom: 6px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
    .strip-buy { border-left: 4px solid #10b981; }
    .strip-sell { border-left: 4px solid #ef4444; }

    .st-sym { font-weight: 800; font-size: 0.92rem; color: #f8fafc; }
    .st-tf {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        background: #1e293b;
        color: #38bdf8;
        padding: 2px 6px;
        border-radius: 4px;
        margin-left: 5px;
    }
    .st-time {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        color: #94a3b8;
        margin-left: 8px;
    }
    .badge-buy {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 800;
        color: #10b981;
        background: rgba(16, 185, 129, 0.14);
        padding: 2px 7px;
        border-radius: 4px;
        margin-left: 6px;
    }
    .badge-sell {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 800;
        color: #ef4444;
        background: rgba(239, 68, 68, 0.14);
        padding: 2px 7px;
        border-radius: 4px;
        margin-left: 6px;
    }
    .st-nums {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.8rem;
        color: #cbd5e1;
        display: flex;
        gap: 12px;
        align-items: center;
    }

    /* Ultra-Slim Completed Strip (Green = Target Hit, Red = SL Hit) */
    .hit-green {
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid rgba(16, 185, 129, 0.55);
        border-left: 5px solid #10b981;
        border-radius: 7px;
        padding: 7px 12px;
        margin-bottom: 5px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
    }
    .hit-red {
        background: rgba(239, 68, 68, 0.16);
        border: 1px solid rgba(239, 68, 68, 0.55);
        border-left: 5px solid #ef4444;
        border-radius: 7px;
        padding: 7px 12px;
        margin-bottom: 5px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
    }
    .hit-time-tag {
        font-size: 0.69rem;
        color: #94a3b8;
        display: block;
        margin-top: 2px;
    }
    .empty-msg {
        background: #0f141f;
        border: 1px dashed #263042;
        border-radius: 8px;
        padding: 14px;
        text-align: center;
        color: #64748b;
        font-size: 0.82rem;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. UNIVERSE: INDICES + NIFTY 50 STOCKS
# ==========================================
INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN"
}

NIFTY_50_STOCKS = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS",
    "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "INDUSINDBK.NS",
    "INFY.NS", "ITC.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS", "ONGC.NS",
    "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS", "SHRIRAMFIN.NS",
    "SUNPHARMA.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TCS.NS",
    "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS", "WIPRO.NS"
]

# ==========================================
# 3. PERSISTENT VAULT (KEEPS ALL EXISTING DATA)
# ==========================================
VAULT_LOCK = threading.Lock()

def get_now_ist():
    return datetime.now(IST)

def get_week_id(dt):
    monday = dt - timedelta(days=dt.weekday())
    return monday.strftime("%Y-%m-%d")

def load_vault():
    now = get_now_ist()
    curr_week = get_week_id(now)
    default_data = {
        "week_id": curr_week,
        "active_indices": {},
        "active_stocks": {},
        "history_7d": [],
        "batch_offset": 0,
        "last_scan": now.strftime("%I:%M:%S %p")
    }
    with VAULT_LOCK:
        if not os.path.exists(VAULT_FILE):
            return default_data
        try:
            with open(VAULT_FILE, "r") as f:
                data = json.load(f)
            if data.get("week_id") != curr_week:
                return default_data
            data.setdefault("active_indices", {})
            data.setdefault("active_stocks", {})
            data.setdefault("history_7d", [])
            data.setdefault("batch_offset", 0)
            return data
        except Exception:
            return default_data

def save_vault(data):
    with VAULT_LOCK:
        try:
            tmp_file = VAULT_FILE + ".tmp"
            with open(tmp_file, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_file, VAULT_FILE)
        except Exception:
            pass

# ==========================================
# 4. TECHNICAL INDICATORS & 3 STRATEGIES
# ==========================================
def compute_indicators(df):
    df = df.copy()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    vol = df["Volume"].replace(0, np.nan).fillna(1)

    df["EMA9"] = close.ewm(span=9, adjust=False).mean()
    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))

    tp = (high + low + close) / 3.0
    df["VWAP"] = (tp * vol).rolling(20, min_periods=1).sum() / vol.rolling(20, min_periods=1).sum()

    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14, adjust=False).mean()

    up_move = high - high.shift()
    down_move = low.shift() - low
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr.replace(0, np.nan)
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["ADX"] = dx.ewm(alpha=1/14, adjust=False).mean()
    df["VOL_MA20"] = vol.rolling(20, min_periods=1).mean()
    return df

def fetch_ohlcv(ticker, period, interval):
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, threads=False, timeout=4)
        if df is None or df.empty or len(df) < 30:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception:
        return None

def evaluate_symbol(name, ticker, is_index=False, nifty_ret_1d=0.0):
    signals = []
    tf_configs = [
        ("1m", "1d", "Intraday Momentum"),
        ("5m", "5d", "Intraday Momentum"),
        ("15m", "5d", "Intraday Momentum"),
        ("30m", "1mo", "Time-Series Momentum"),
        ("1h", "1mo", "Time-Series Momentum"),
        ("1d", "6mo", "Stock Momentum")
    ]
    latest_ltp = None

    for tf_label, period, strat_name in tf_configs:
        df = fetch_ohlcv(ticker, period, tf_label)
        if df is None or len(df) < 35:
            continue

        df = compute_indicators(df)
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        prev2 = df.iloc[-3]

        ltp = round(float(curr["Close"]), 2)
        if latest_ltp is None:
            latest_ltp = ltp

        ema9 = float(curr["EMA9"])
        ema20 = float(curr["EMA20"])
        ema50 = float(curr["EMA50"])
        vwap = float(curr["VWAP"])
        rsi = float(curr["RSI"])
        adx = float(curr["ADX"]) if not np.isnan(curr["ADX"]) else 22.0
        vol_ok = True if is_index else (float(curr["Volume"]) >= 1.15 * float(curr["VOL_MA20"]))

        swing_low = round(float(df["Low"].iloc[-8:-1].min()), 2)
        swing_high = round(float(df["High"].iloc[-8:-1].max()), 2)

        if tf_label in ["1m", "5m", "15m"]:
            swept_low = float(df["Low"].iloc[-5:-1].min()) < float(df["Low"].iloc[-12:-5].min())
            swept_high = float(df["High"].iloc[-5:-1].max()) > float(df["High"].iloc[-12:-5].max())

            if ltp > vwap and ema9 > ema20 and 54 <= rsi <= 72 and vol_ok and (ltp > prev["High"] or swept_low):
                sl = min(swing_low, round(ltp * 0.9965, 2))
                risk = max(ltp - sl, ltp * 0.002)
                tgt = round(ltp + (risk * 2.0), 2)
                direction = "BUY CALL (CE)" if is_index else "BUY"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl))

            elif ltp < vwap and ema9 < ema20 and 28 <= rsi <= 46 and vol_ok and (ltp < prev["Low"] or swept_high):
                sl = max(swing_high, round(ltp * 1.0035, 2))
                risk = max(sl - ltp, ltp * 0.002)
                tgt = round(ltp - (risk * 2.0), 2)
                direction = "BUY PUT (PE)" if is_index else "SELL"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl))

        elif tf_label in ["30m", "1h"]:
            hh_hl = (curr["High"] > prev["High"]) and (prev["Low"] >= prev2["Low"])
            ll_lh = (curr["Low"] < prev["Low"]) and (prev["High"] <= prev2["High"])

            if ema20 > ema50 and ltp > vwap and adx >= 20 and 55 <= rsi <= 74 and hh_hl and vol_ok:
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.004)
                tgt = round(ltp + (risk * 2.5), 2)
                direction = "BUY CALL (CE)" if is_index else "BUY"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl))

            elif ema20 < ema50 and ltp < vwap and adx >= 20 and 26 <= rsi <= 45 and ll_lh and vol_ok:
                sl = max(swing_high, round(ema20, 2))
                risk = max(sl - ltp, ltp * 0.004)
                tgt = round(ltp - (risk * 2.5), 2)
                direction = "BUY PUT (PE)" if is_index else "SELL"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl))

        elif tf_label == "1d":
            stock_ret_1d = ((ltp - float(prev["Close"])) / float(prev["Close"])) * 100.0
            rel_strength = round(stock_ret_1d - nifty_ret_1d, 2)
            breakout_20d = ltp >= float(df["High"].iloc[-20:-1].max()) * 0.995

            if ema20 > ema50 and 56 <= rsi <= 75 and rel_strength > 0.35 and (breakout_20d or vol_ok):
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.012)
                tgt = round(ltp + (risk * 2.5), 2)
                direction = "BUY CALL (CE)" if is_index else "BUY"
                signals.append(("1D", strat_name, direction, ltp, tgt, sl))

    return latest_ltp, signals

# ==========================================
# 5. SILENT BACKGROUND WORKER (NO UI LAG)
# ==========================================
def fetch_fast_ltp(ticker):
    try:
        tk = yf.Ticker(ticker)
        px = tk.fast_info.get("last_price")
        if px and not np.isnan(px):
            return round(float(px), 2)
    except Exception:
        pass
    df = fetch_ohlcv(ticker, "1d", "1m")
    if df is not None and not df.empty:
        return round(float(df["Close"].iloc[-1]), 2)
    return None

def background_engine_loop():
    cycle = 0
    while True:
        try:
            vault = load_vault()
            now_ist = get_now_ist()
            now_str = now_ist.strftime("%a %I:%M %p")

            # 1. Every 1 second: update live prices & check Target / SL hits
            symbols_to_check = set()
            for sig in vault["active_indices"].values():
                symbols_to_check.add(sig["ticker"])
            for sig in vault["active_stocks"].values():
                symbols_to_check.add(sig["ticker"])

            if symbols_to_check:
                live_prices = {}
                with ThreadPoolExecutor(max_workers=12) as ex:
                    fut_map = {ex.submit(fetch_fast_ltp, tkr): tkr for tkr in symbols_to_check}
                    for fut in as_completed(fut_map):
                        tkr = fut_map[fut]
                        px = fut.result()
                        if px is not None:
                            live_prices[tkr] = px

                for bucket_name in ["active_indices", "active_stocks"]:
                    completed_keys = []
                    for sig_id, sig in vault[bucket_name].items():
                        curr_px = live_prices.get(sig["ticker"], sig["ltp"])
                        sig["ltp"] = curr_px
                        is_buy = "BUY" in sig["direction"]

                        hit_status = None
                        if is_buy:
                            if curr_px >= sig["target"]:
                                hit_status = "TARGET"
                            elif curr_px <= sig["sl"]:
                                hit_status = "SL"
                        else:
                            if curr_px <= sig["target"]:
                                hit_status = "TARGET"
                            elif curr_px >= sig["sl"]:
                                hit_status = "SL"

                        if hit_status:
                            sig["status"] = hit_status
                            sig["hit_price"] = curr_px
                            sig["hit_time"] = now_str
                            vault["history_7d"].insert(0, sig)
                            completed_keys.append(sig_id)

                    for k in completed_keys:
                        del vault[bucket_name][k]

            # 2. Every 12 seconds: scan Indices + next batch of Nifty 50 stocks in background
            if cycle % 12 == 0:
                nifty_1d = fetch_ohlcv("^NSEI", "5d", "1d")
                nifty_ret = 0.0
                if nifty_1d is not None and len(nifty_1d) >= 2:
                    nifty_ret = ((float(nifty_1d["Close"].iloc[-1]) - float(nifty_1d["Close"].iloc[-2])) / float(nifty_1d["Close"].iloc[-2])) * 100.0

                offset = vault.get("batch_offset", 0)
                batch_stocks = NIFTY_50_STOCKS[offset:offset + 10]
                vault["batch_offset"] = 0 if (offset + 10) >= len(NIFTY_50_STOCKS) else (offset + 10)

                tasks = [(name, tkr, True) for name, tkr in INDICES.items()]
                tasks += [(s.replace(".NS", ""), s, False) for s in batch_stocks]

                with ThreadPoolExecutor(max_workers=8) as ex:
                    futs = {
                        ex.submit(evaluate_symbol, name, tkr, is_idx, nifty_ret): (name, tkr, is_idx)
                        for name, tkr, is_idx in tasks
                    }
                    for fut in as_completed(futs):
                        name, tkr, is_idx = futs[fut]
                        try:
                            ltp, sigs = fut.result()
                            bucket = "active_indices" if is_idx else "active_stocks"
                            for tf, strat, direction, entry, tgt, sl in sigs:
                                sig_id = f"{name}_{tf}_{direction}"
                                if sig_id not in vault[bucket]:
                                    vault[bucket][sig_id] = {
                                        "id": sig_id,
                                        "symbol": name,
                                        "ticker": tkr,
                                        "type": "INDEX" if is_idx else "STOCK",
                                        "tf": tf,
                                        "strategy": strat,
                                        "direction": direction,
                                        "entry": entry,
                                        "ltp": ltp or entry,
                                        "target": tgt,
                                        "sl": sl,
                                        "time": now_str
                                    }
                        except Exception:
                            pass

            vault["last_scan"] = now_ist.strftime("%I:%M:%S %p")
            save_vault(vault)
        except Exception:
            pass

        cycle += 1
        time.sleep(1)

@st.cache_resource
def start_background_worker():
    t = threading.Thread(target=background_engine_loop, daemon=True)
    t.start()
    return True

start_background_worker()

# ==========================================
# 6. SILENT 1-SECOND LIVE UI FRAGMENT
# ==========================================
def render_live_strip(sig):
    is_buy = "BUY" in sig["direction"]
    cls = "strip-buy" if is_buy else "strip-sell"
    bdg = "badge-buy" if is_buy else "badge-sell"
    sig_time = sig.get("time", "")
    time_html = f'<span class="st-time">🕒 {sig_time}</span>' if sig_time else ""
    st.markdown(f"""
    <div class="live-strip {cls}">
        <div>
            <span class="st-sym">{sig['symbol']}</span>
            <span class="st-tf">{sig['tf']}</span>
            <span class="{bdg}">{sig['direction']}</span>
            {time_html}
        </div>
        <div class="st-nums">
            <span>LTP: <b style="color:#f8fafc;">₹{sig['ltp']}</b></span>
            <span>ENT: ₹{sig['entry']}</span>
            <span style="color:#10b981;">TGT: <b>₹{sig['target']}</b></span>
            <span style="color:#ef4444;">SL: <b>₹{sig['sl']}</b></span>
        </div>
    </div>
    """, unsafe_allow_html=True)

@st.fragment(run_every=1)
def live_dashboard_fragment():
    vault = load_vault()
    active_idx = list(vault["active_indices"].values())
    active_stk = list(vault["active_stocks"].values())
    history_7d = vault["history_7d"]

    tgt_hits = [x for x in history_7d if x.get("status") == "TARGET"]
    sl_hits = [x for x in history_7d if x.get("status") == "SL"]

    # Top Compact Header
    st.markdown(f"""
    <div class="qp-bar">
        <div class="qp-logo">⚡ QuantPulse Pro</div>
        <div class="qp-live-dot">● LIVE 1s | {vault.get('last_scan', '')} IST</div>
    </div>
    """, unsafe_allow_html=True)

    # 2 Clean Swipe / Tap Views
    tab_live, tab_hits = st.tabs([
        f"📊 LIVE SIGNALS ({len(active_idx) + len(active_stk)})",
        f"🏆 TARGET HIT ({len(tgt_hits)}) | SL ({len(sl_hits)})"
    ])

    # LEFT VIEW: Active / Pending Targets
    with tab_live:
        st.markdown('<div class="sec-hdr">📌 INDICES (NIFTY 50 • BANK NIFTY • SENSEX)</div>', unsafe_allow_html=True)
        if active_idx:
            for s in active_idx:
                render_live_strip(s)
        else:
            st.markdown('<div class="empty-msg">Scanning Indices in background...</div>', unsafe_allow_html=True)

        st.markdown('<div class="sec-hdr">📈 NIFTY 50 STOCKS (ACTIVE TRADES)</div>', unsafe_allow_html=True)
        if active_stk:
            for s in active_stk:
                render_live_strip(s)
        else:
            st.markdown('<div class="empty-msg">Scanning Nifty 50 Stocks in background...</div>', unsafe_allow_html=True)

    # RIGHT VIEW: Target Hit (Green) & SL Hit (Red) with Entry + Hit Timestamps
    with tab_hits:
        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown(f'<div class="sec-hdr" style="color:#10b981;">✅ TARGET HIT ({len(tgt_hits)})</div>', unsafe_allow_html=True)
            if tgt_hits:
                for item in tgt_hits:
                    in_t = item.get("time", "-")
                    out_t = item.get("hit_time", "-")
                    st.markdown(f"""
                    <div class="hit-green">
                        <div>
                            <b style="color:#f8fafc;">{item['symbol']}</b>
                            <span class="st-tf">{item['tf']}</span>
                            <span class="hit-time-tag">🕒 In: {in_t} → Hit: {out_t}</span>
                        </div>
                        <div style="color:#10b981; text-align:right;">
                            ENT: ₹{item['entry']}<br>
                            <b>TGT: ₹{item.get('hit_price', item['target'])}</b>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-msg">Abhi tak koi Target hit nahi hua</div>', unsafe_allow_html=True)

        with col_right:
            st.markdown(f'<div class="sec-hdr" style="color:#ef4444;">❌ STOP LOSS HIT ({len(sl_hits)})</div>', unsafe_allow_html=True)
            if sl_hits:
                for item in sl_hits:
                    in_t = item.get("time", "-")
                    out_t = item.get("hit_time", "-")
                    st.markdown(f"""
                    <div class="hit-red">
                        <div>
                            <b style="color:#f8fafc;">{item['symbol']}</b>
                            <span class="st-tf">{item['tf']}</span>
                            <span class="hit-time-tag">🕒 In: {in_t} → Hit: {out_t}</span>
                        </div>
                        <div style="color:#ef4444; text-align:right;">
                            ENT: ₹{item['entry']}<br>
                            <b>SL: ₹{item.get('hit_price', item['sl'])}</b>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-msg">Abhi tak koi SL hit nahi hua</div>', unsafe_allow_html=True)

live_dashboard_fragment()
