import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import time
import threading
from datetime import datetime, timedelta
import pytz

# ==========================================
# PAGE CONFIG & PREMIUM COMPACT THEME
# ==========================================
st.set_page_config(
    page_title="QuantPulse HA • Top 100 NSE",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "ha_weekly_vault.json"
TIMEFRAMES = ["10m", "15m", "30m"]

# Top 100 NSE Liquid Stocks
TOP_100_NSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "BHARTIARTL.NS", "ICICIBANK.NS",
    "INFY.NS", "SBIN.NS", "LICI.NS", "ITC.NS", "HINDUNILVR.NS",
    "LT.NS", "BAJFINANCE.NS", "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "ADANIENT.NS", "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "TATAMOTORS.NS",
    "NTPC.NS", "AXISBANK.NS", "ADANIPORTS.NS", "ULTRACEMCO.NS", "ASIANPAINT.NS",
    "COALINDIA.NS", "BAJAJFINSV.NS", "DMART.NS", "POWERGRID.NS", "NESTLEIND.NS",
    "WIPRO.NS", "M&M.NS", "HAL.NS", "BEL.NS", "TRENT.NS",
    "JSWSTEEL.NS", "TATASTEEL.NS", "DLF.NS", "IOC.NS", "VBL.NS",
    "ZOMATO.NS", "JIOFIN.NS", "SIEMENS.NS", "IRFC.NS", "GRASIM.NS",
    "LTIM.NS", "PIDILITIND.NS", "HINDZINC.NS", "TECHM.NS", "SBILIFE.NS",
    "HDFCLIFE.NS", "INDIGO.NS", "ADANIPOWER.NS", "BRITANNIA.NS", "GODREJCP.NS",
    "BAJAJ-AUTO.NS", "EICHERMOT.NS", "PFC.NS", "RECLTD.NS", "CIPLA.NS",
    "BANKBARODA.NS", "PNB.NS", "GAIL.NS", "AMBUJACEM.NS", "BPCL.NS",
    "TATAPOWER.NS", "DIVISLAB.NS", "ABB.NS", "HAVELLS.NS", "TVSMOTOR.NS",
    "CHOLAFIN.NS", "MANKIND.NS", "DRREDDY.NS", "APOLLOHOSP.NS", "CANBK.NS",
    "UNIONBANK.NS", "SHRIRAMFIN.NS", "HEROMOTOCO.NS", "VEDL.NS", "MARICO.NS",
    "DABUR.NS", "INDUSINDBK.NS", "BHEL.NS", "ZYDUSLIFE.NS", "ICICIPRULI.NS",
    "TORNTPHARM.NS", "NAUKRI.NS", "MAXHEALTH.NS", "POLYCAB.NS", "CGPOWER.NS",
    "ICICIGI.NS", "BOSCHLTD.NS", "MOTHERSON.NS", "SUZLON.NS", "IDFCFIRSTB.NS",
    "LODHA.NS", "CUMMINSIND.NS", "PERSISTENT.NS", "DIXON.NS", "LUPIN.NS"
]

st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #e2e8f0; }
    .block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 1400px; }
    
    /* Header & Tabs */
    .top-bar {
        display: flex; justify-content: space-between; align-items: center;
        background: #131722; padding: 10px 16px; border-radius: 8px;
        border: 1px solid #1e2536; margin-bottom: 12px;
    }
    .brand-title { font-size: 1.15rem; font-weight: 700; color: #f8fafc; letter-spacing: 0.3px; }
    .live-badge {
        background: rgba(16, 185, 129, 0.15); color: #10b981;
        padding: 3px 10px; border-radius: 12px; font-size: 0.78rem; font-weight: 600;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }

    /* Compact Horizontal Trade Card */
    .trade-card {
        background: #131722; border: 1px solid #22293a; border-radius: 6px;
        padding: 8px 12px; margin-bottom: 7px; font-family: 'Inter', sans-serif;
        transition: all 0.2s ease;
    }
    .card-buy { border-left: 4px solid #10b981; }
    .card-sell { border-left: 4px solid #ef4444; }
    .card-hit-target {
        background: rgba(16, 185, 129, 0.14) !important;
        border: 1px solid #10b981 !important;
        border-left: 5px solid #10b981 !important;
    }
    .card-hit-sl {
        background: rgba(239, 68, 68, 0.14) !important;
        border: 1px solid #ef4444 !important;
        border-left: 5px solid #ef4444 !important;
    }

    .row-main {
        display: flex; justify-content: space-between; align-items: center;
        flex-wrap: wrap; gap: 6px;
    }
    .sym-box { display: flex; align-items: center; gap: 8px; }
    .sym-name { font-weight: 700; font-size: 0.95rem; color: #ffffff; }
    .tf-pill {
        background: #1e293b; color: #94a3b8; font-size: 0.72rem;
        padding: 2px 6px; border-radius: 4px; font-weight: 600;
    }
    .side-buy {
        background: rgba(16, 185, 129, 0.2); color: #34d399;
        font-size: 0.72rem; font-weight: 700; padding: 2px 7px; border-radius: 4px;
    }
    .side-sell {
        background: rgba(239, 68, 68, 0.2); color: #f87171;
        font-size: 0.72rem; font-weight: 700; padding: 2px 7px; border-radius: 4px;
    }
    .levels-row {
        display: flex; gap: 14px; font-size: 0.82rem; color: #cbd5e1;
        margin-top: 5px; padding-top: 5px; border-top: 1px dashed #22293a;
        flex-wrap: wrap;
    }
    .lvl-item b { color: #f8fafc; }
    .lvl-t1 b { color: #34d399; }
    .lvl-sl b { color: #f87171; }
    .time-meta { font-size: 0.72rem; color: #64748b; }
    .status-pill-win {
        background: #10b981; color: #052e16; font-weight: 700;
        font-size: 0.72rem; padding: 2px 8px; border-radius: 4px;
    }
    .status-pill-loss {
        background: #ef4444; color: #ffffff; font-weight: 700;
        font-size: 0.72rem; padding: 2px 8px; border-radius: 4px;
    }
    .status-pill-open {
        background: #1e293b; color: #38bdf8; font-weight: 600;
        font-size: 0.72rem; padding: 2px 8px; border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# WEEKLY PERSISTENCE VAULT (MON - SUN)
# ==========================================
vault_lock = threading.Lock()

def get_week_id():
    now = datetime.now(IST)
    monday = now - timedelta(days=now.weekday())
    return monday.strftime("%Y-%m-%d")

def load_vault():
    with vault_lock:
        current_week = get_week_id()
        if os.path.exists(VAULT_FILE):
            try:
                with open(VAULT_FILE, "r") as f:
                    data = json.load(f)
                if data.get("week_id") == current_week:
                    return data
            except Exception:
                pass
        fresh = {"week_id": current_week, "trades": {}, "last_scan": "Starting..."}
        with open(VAULT_FILE, "w") as f:
            json.dump(fresh, f, indent=2)
        return fresh

def save_vault(data):
    with vault_lock:
        with open(VAULT_FILE, "w") as f:
            json.dump(data, f, indent=2)

# ==========================================
# HEIKIN-ASHI & STRATEGY ENGINE
# ==========================================
def compute_heikin_ashi(df):
    ha = pd.DataFrame(index=df.index)
    ha["Close"] = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4.0
    
    ha_open = np.zeros(len(df))
    ha_open[0] = (df["Open"].iloc[0] + df["Close"].iloc[0]) / 2.0
    for i in range(1, len(df)):
        ha_open[i] = (ha_open[i - 1] + ha["Close"].iloc[i - 1]) / 2.0
    ha["Open"] = ha_open
    
    ha["High"] = pd.concat([df["High"], ha["Open"], ha["Close"]], axis=1).max(axis=1)
    ha["Low"] = pd.concat([df["Low"], ha["Open"], ha["Close"]], axis=1).min(axis=1)
    ha["Color"] = np.where(ha["Close"] >= ha["Open"], "GREEN", "RED")
    return ha

def resample_to_10m(df_5m):
    ohlc_dict = {
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum"
    }
    return df_5m.resample("10min", origin="start_day", offset="15min").agg(ohlc_dict).dropna()

def detect_ha_reversal_breakout(ha_df, raw_df):
    """
    Strategy:
    1. 2 or more consecutive same-color HA candles (e.g., RED, RED).
    2. Followed by an opposite-color HA candle (Trigger Candle, e.g., GREEN).
       Mark Trigger Candle High & Low.
    3. Subsequent candle closes above Trigger High (BUY) or below Trigger Low (SELL).
    """
    if len(ha_df) < 5:
        return None

    # Use completed candles (exclude currently forming last candle at index -1)
    # Index -2 is the latest closed confirmation candle
    confirm_idx = len(ha_df) - 2
    confirm_close = float(raw_df["Close"].iloc[confirm_idx])
    confirm_ha_close = float(ha_df["Close"].iloc[confirm_idx])
    confirm_time = ha_df.index[confirm_idx]

    # Look back up to 3 candles prior to confirm_idx for the colour-change candle
    for trig_idx in range(confirm_idx - 1, max(1, confirm_idx - 4), -1):
        trig_color = ha_df["Color"].iloc[trig_idx]
        prev1_color = ha_df["Color"].iloc[trig_idx - 1]
        prev2_color = ha_df["Color"].iloc[trig_idx - 2]

        # Must be colour change after 2+ consecutive same-colour candles
        if trig_color != prev1_color and prev1_color == prev2_color:
            trig_high = float(ha_df["High"].iloc[trig_idx])
            trig_low = float(ha_df["Low"].iloc[trig_idx])
            candle_range = max(trig_high - trig_low, confirm_close * 0.0025)

            # Bullish Reversal Breakout: 2+ RED -> GREEN trigger -> Close above Trigger High
            if prev1_color == "RED" and trig_color == "GREEN":
                if confirm_close > trig_high or confirm_ha_close > trig_high:
                    # Ensure prior candle hadn't already broken out
                    if trig_idx + 1 < confirm_idx:
                        if float(raw_df["Close"].iloc[trig_idx + 1]) > trig_high:
                            return None
                    entry = round(confirm_close, 2)
                    sl = round(trig_low, 2)
                    risk = max(entry - sl, entry * 0.003)
                    t1 = round(entry + (risk * 1.5), 2)
                    t2 = round(entry + (risk * 2.5), 2)
                    return {
                        "side": "BUY",
                        "entry": entry,
                        "sl": sl,
                        "t1": t1,
                        "t2": t2,
                        "trigger_high": round(trig_high, 2),
                        "trigger_low": round(trig_low, 2),
                        "candle_time": confirm_time.strftime("%d %b %H:%M")
                    }

            # Bearish Reversal Breakout: 2+ GREEN -> RED trigger -> Close below Trigger Low
            if prev1_color == "GREEN" and trig_color == "RED":
                if confirm_close < trig_low or confirm_ha_close < trig_low:
                    if trig_idx + 1 < confirm_idx:
                        if float(raw_df["Close"].iloc[trig_idx + 1]) < trig_low:
                            return None
                    entry = round(confirm_close, 2)
                    sl = round(trig_high, 2)
                    risk = max(sl - entry, entry * 0.003)
                    t1 = round(entry - (risk * 1.5), 2)
                    t2 = round(entry - (risk * 2.5), 2)
                    return {
                        "side": "SELL",
                        "entry": entry,
                        "sl": sl,
                        "t1": t1,
                        "t2": t2,
                        "trigger_high": round(trig_high, 2),
                        "trigger_low": round(trig_low, 2),
                        "candle_time": confirm_time.strftime("%d %b %H:%M")
                    }
            break
    return None

# ==========================================
# BACKGROUND SCANNER WORKER
# ==========================================
def run_market_scan():
    vault = load_vault()
    trades = vault["trades"]
    now_str = datetime.now(IST).strftime("%d %b %I:%M:%S %p")

    try:
        # Batch download 5m and 15m data for Top 100 NSE stocks
        df_5m_all = yf.download(
            TOP_100_NSE, period="5d", interval="5m",
            group_by="ticker", progress=False, threads=True
        )
        df_15m_all = yf.download(
            TOP_100_NSE, period="5d", interval="15m",
            group_by="ticker", progress=False, threads=True
        )
    except Exception:
        return

    latest_prices = {}

    for sym in TOP_100_NSE:
        clean_name = sym.replace(".NS", "")
        try:
            raw_5m = df_5m_all[sym].dropna()
            raw_15m = df_15m_all[sym].dropna()
            if raw_5m.empty or raw_15m.empty:
                continue

            if raw_5m.index.tz is None:
                raw_5m.index = raw_5m.index.tz_localize("UTC").tz_convert(IST)
            else:
                raw_5m.index = raw_5m.index.tz_convert(IST)

            if raw_15m.index.tz is None:
                raw_15m.index = raw_15m.index.tz_localize("UTC").tz_convert(IST)
            else:
                raw_15m.index = raw_15m.index.tz_convert(IST)

            ltp = float(raw_5m["Close"].iloc[-1])
            latest_prices[clean_name] = ltp

            # Build 10m, 15m, 30m datasets
            tf_data = {
                "10m": resample_to_10m(raw_5m),
                "15m": raw_15m,
                "30m": raw_15m.resample("30min", origin="start_day", offset="15min").agg({
                    "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
                }).dropna()
            }

            for tf, df_tf in tf_data.items():
                if len(df_tf) < 6:
                    continue
                ha_df = compute_heikin_ashi(df_tf)
                sig = detect_ha_reversal_breakout(ha_df, df_tf)
                if sig:
                    trade_id = f"{clean_name}_{tf}_{sig['candle_time']}"
                    if trade_id not in trades:
                        trades[trade_id] = {
                            "id": trade_id,
                            "symbol": clean_name,
                            "tf": tf,
                            "side": sig["side"],
                            "entry": sig["entry"],
                            "t1": sig["t1"],
                            "t2": sig["t2"],
                            "sl": sig["sl"],
                            "ltp": round(ltp, 2),
                            "entry_time": datetime.now(IST).strftime("%a %I:%M %p"),
                            "candle_time": sig["candle_time"],
                            "status": "OPEN",
                            "hit_time": None
                        }
        except Exception:
            continue

    # Update LTP and check Target / SL hits for all OPEN trades
    for tid, t in trades.items():
        sym = t["symbol"]
        if sym in latest_prices:
            curr = round(latest_prices[sym], 2)
            t["ltp"] = curr
            if t["status"] == "OPEN":
                if t["side"] == "BUY":
                    if curr >= t["t1"]:
                        t["status"] = "TARGET HIT"
                        t["hit_time"] = datetime.now(IST).strftime("%a %I:%M %p")
                    elif curr <= t["sl"]:
                        t["status"] = "SL HIT"
                        t["hit_time"] = datetime.now(IST).strftime("%a %I:%M %p")
                elif t["side"] == "SELL":
                    if curr <= t["t1"]:
                        t["status"] = "TARGET HIT"
                        t["hit_time"] = datetime.now(IST).strftime("%a %I:%M %p")
                    elif curr >= t["sl"]:
                        t["status"] = "SL HIT"
                        t["hit_time"] = datetime.now(IST).strftime("%a %I:%M %p")

    vault["trades"] = trades
    vault["last_scan"] = now_str
    save_vault(vault)

def start_background_worker():
    if "worker_started" not in st.session_state:
        st.session_state["worker_started"] = True
        def loop():
            while True:
                run_market_scan()
                time.sleep(20)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

start_background_worker()

# ==========================================
# UI RENDERING HELPERS
# ==========================================
def render_trade_card(t):
    side_cls = "card-buy" if t["side"] == "BUY" else "card-sell"
    side_badge = "side-buy" if t["side"] == "BUY" else "side-sell"
    
    if t["status"] == "TARGET HIT":
        side_cls += " card-hit-target"
        status_html = f'<span class="status-pill-win">✅ TARGET HIT ({t["hit_time"]})</span>'
    elif t["status"] == "SL HIT":
        side_cls += " card-hit-sl"
        status_html = f'<span class="status-pill-loss">❌ SL HIT ({t["hit_time"]})</span>'
    else:
        status_html = '<span class="status-pill-open">● ACTIVE</span>'

    html = f"""
    <div class="trade-card {side_cls}">
        <div class="row-main">
            <div class="sym-box">
                <span class="sym-name">{t['symbol']}</span>
                <span class="tf-pill">{t['tf']}</span>
                <span class="{side_badge}">{t['side']}</span>
                <span class="time-meta">Signal: {t['entry_time']} (Candle: {t['candle_time']})</span>
            </div>
            <div>{status_html}</div>
        </div>
        <div class="levels-row">
            <span class="lvl-item">Entry: <b>₹{t['entry']}</b></span>
            <span class="lvl-item">LTP: <b>₹{t['ltp']}</b></span>
            <span class="lvl-item lvl-t1">T1: <b>₹{t['t1']}</b></span>
            <span class="lvl-item lvl-t1">T2: <b>₹{t['t2']}</b></span>
            <span class="lvl-item lvl-sl">SL: <b>₹{t['sl']}</b></span>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

# ==========================================
# LIVE FRAGMENT (15s SMOOTH REFRESH)
# ==========================================
@st.fragment(run_every=15)
def live_dashboard():
    vault = load_vault()
    trades_list = list(vault.get("trades", {}).values())
    trades_list.reverse()  # Latest first

    # Header Bar
    st.markdown(f"""
    <div class="top-bar">
        <div class="brand-title">📊 QuantPulse HA • Top 100 NSE (10m / 15m / 30m)</div>
        <div class="live-badge">● LIVE • Updated: {vault.get('last_scan', 'Scanning...')}</div>
    </div>
    """, unsafe_allow_html=True)

    # Top Navigation Controls
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        view_mode = st.radio(
            "View",
            ["🔥 Live Signals", "✅ Target & SL Log (Mon–Sun)"],
            horizontal=True,
            label_visibility="collapsed"
        )
    with col2:
        tf_filter = st.radio(
            "Timeframe",
            ["ALL", "10m", "15m", "30m"],
            horizontal=True,
            label_visibility="collapsed"
        )
    with col3:
        if st.button("🔄 Scan Now", use_container_width=True):
            run_market_scan()
            st.rerun()

    # Filter by timeframe
    if tf_filter != "ALL":
        trades_list = [t for t in trades_list if t["tf"] == tf_filter]

    if view_mode == "🔥 Live Signals":
        open_trades = [t for t in trades_list if t["status"] == "OPEN"]
        buy_trades = [t for t in open_trades if t["side"] == "BUY"]
        sell_trades = [t for t in open_trades if t["side"] == "SELL"]

        if not open_trades:
            st.info("Abhi 10m / 15m / 30m mein koi naya Heikin-Ashi colour-change breakout close nahi mila hai. Background scanner har 20s mein Top 100 stocks check kar raha hai.")
        else:
            if buy_trades:
                st.markdown(f"#### 🟢 BUY Setups ({len(buy_trades)})")
                for t in buy_trades:
                    render_trade_card(t)
            if sell_trades:
                st.markdown(f"#### 🔴 SELL Setups ({len(sell_trades)})")
                for t in sell_trades:
                    render_trade_card(t)

    else:
        closed_trades = [t for t in trades_list if t["status"] in ("TARGET HIT", "SL HIT")]
        wins = len([t for t in closed_trades if t["status"] == "TARGET HIT"])
        losses = len([t for t in closed_trades if t["status"] == "SL HIT"])
        total = wins + losses
        acc = round((wins / total) * 100, 1) if total > 0 else 0.0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Week (Mon–Sun)", vault.get("week_id", ""))
        m2.metric("Target Hits", f"{wins} ✅")
        m3.metric("SL Hits", f"{losses} ❌")
        m4.metric("Accuracy", f"{acc}%")

        st.markdown("---")
        if not closed_trades:
            st.info("Is hafte (Monday se Sunday) abhi tak koi Target ya SL hit record nahi hua hai.")
        else:
            for t in closed_trades:
                render_trade_card(t)

live_dashboard()
