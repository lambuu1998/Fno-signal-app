Python

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import time
import threading
import textwrap
from datetime import datetime, timedelta
import pytz

# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="QuantPulse HA PRO",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
TIMEFRAMES = [5, 10, 15, 20, 25, 30]
SCAN_SECONDS = 60
MIN_SAME_COLOR = 2
VOLUME_MULTIPLIER = 1.10

TOP_100_NSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS",
    "BHARTIARTL.NS", "ICICIBANK.NS", "INFY.NS",
    "SBIN.NS", "LICI.NS", "ITC.NS",
    "HINDUNILVR.NS", "LT.NS", "BAJFINANCE.NS",
    "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "ADANIENT.NS", "KOTAKBANK.NS", "TITAN.NS",
    "ONGC.NS", "TATAMOTORS.NS", "NTPC.NS",
    "AXISBANK.NS", "ADANIPORTS.NS", "ULTRACEMCO.NS",
    "ASIANPAINT.NS", "COALINDIA.NS", "BAJAJFINSV.NS",
    "DMART.NS", "POWERGRID.NS", "NESTLEIND.NS",
    "WIPRO.NS", "M&M.NS", "HAL.NS", "BEL.NS",
    "TRENT.NS", "JSWSTEEL.NS", "TATASTEEL.NS",
    "DLF.NS", "IOC.NS", "VBL.NS", "ZOMATO.NS",
    "JIOFIN.NS", "SIEMENS.NS", "IRFC.NS",
    "GRASIM.NS", "LTIM.NS", "PIDILITIND.NS",
    "HINDZINC.NS", "TECHM.NS", "SBILIFE.NS",
    "HDFCLIFE.NS", "INDIGO.NS", "ADANIPOWER.NS",
    "BRITANNIA.NS", "GODREJCP.NS", "BAJAJ-AUTO.NS",
    "EICHERMOT.NS", "PFC.NS", "RECLTD.NS",
    "CIPLA.NS", "BANKBARODA.NS", "PNB.NS",
    "GAIL.NS", "AMBUJACEM.NS", "BPCL.NS",
    "TATAPOWER.NS", "DIVISLAB.NS", "ABB.NS",
    "HAVELLS.NS", "TVSMOTOR.NS", "CHOLAFIN.NS",
    "MANKIND.NS", "DRREDDY.NS", "APOLLOHOSP.NS",
    "CANBK.NS", "UNIONBANK.NS", "SHRIRAMFIN.NS",
    "HEROMOTOCO.NS", "VEDL.NS", "MARICO.NS",
    "DABUR.NS", "INDUSINDBK.NS", "BHEL.NS",
    "ZYDUSLIFE.NS", "ICICIPRULI.NS", "TORNTPHARM.NS",
    "NAUKRI.NS", "MAXHEALTH.NS", "POLYCAB.NS",
    "CGPOWER.NS", "ICICIGI.NS", "BOSCHLTD.NS",
    "MOTHERSON.NS", "SUZLON.NS", "IDFCFIRSTB.NS",
    "LODHA.NS", "CUMMINSIND.NS", "PERSISTENT.NS",
    "DIXON.NS", "LUPIN.NS"
]

# =====================================================
# 2. DESIGN
# =====================================================

st.markdown("""
<style>
.stApp {
    background:#0b0e14;
    color:#e2e8f0;
}
.block-container {
    padding-top:1rem;
    padding-bottom:2rem;
    max-width:1400px;
}
.top-bar {
    display:flex;
    justify-content:space-between;
    align-items:center;
    flex-wrap:wrap;
    gap:10px;
    background:#131722;
    padding:15px;
    border:1px solid #263044;
    border-radius:10px;
    margin-bottom:15px;
}
.brand-title {
    font-size:20px;
    font-weight:800;
    color:white;
}
.live-badge {
    color:#34d399;
    background:#123329;
    padding:6px 10px;
    border-radius:20px;
    font-size:12px;
}
.trade-card {
    background:#131722;
    border:1px solid #263044;
    border-radius:9px;
    padding:13px;
    margin-bottom:10px;
}
.card-buy {
    border-left:5px solid #10b981;
}
.card-sell {
    border-left:5px solid #ef4444;
}
.card-target {
    background:#103426;
    border:1px solid #10b981;
    border-left:5px solid #10b981;
}
.card-sl {
    background:#381d25;
    border:1px solid #ef4444;
    border-left:5px solid #ef4444;
}
.card-exit {
    background:#342a17;
    border-left:5px solid #f59e0b;
}
.row-main {
    display:flex;
    justify-content:space-between;
    align-items:center;
    flex-wrap:wrap;
    gap:8px;
}
.sym-box {
    display:flex;
    align-items:center;
    flex-wrap:wrap;
    gap:9px;
}
.sym-name {
    font-weight:800;
    color:white;
    font-size:16px;
}
.tf-pill {
    background:#263449;
    padding:4px 8px;
    border-radius:5px;
    font-size:12px;
}
.side-buy {
    color:#34d399;
    font-weight:800;
}
.side-sell {
    color:#f87171;
    font-weight:800;
}
.levels-row {
    display:flex;
    flex-wrap:wrap;
    gap:14px;
    border-top:1px dashed #334155;
    padding-top:10px;
    margin-top:10px;
    font-size:13px;
}
.lvl-t {
    color:#34d399;
}
.lvl-sl {
    color:#f87171;
}
.status-target {
    background:#10b981;
    color:#052e16;
    padding:5px 9px;
    border-radius:5px;
    font-weight:800;
    font-size:12px;
}
.status-sl {
    background:#ef4444;
    color:white;
    padding:5px 9px;
    border-radius:5px;
    font-weight:800;
    font-size:12px;
}
.status-open {
    background:#17364b;
    color:#38bdf8;
    padding:5px 9px;
    border-radius:5px;
    font-weight:700;
    font-size:12px;
}
.status-exit {
    background:#453414;
    color:#fbbf24;
    padding:5px 9px;
    border-radius:5px;
    font-weight:700;
    font-size:12px;
}
.small-meta {
    color:#94a3b8;
    font-size:11px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. WEEKLY PERMANENT STORAGE
# =====================================================

def get_week_id():
    now = datetime.now(IST)
    monday = now - timedelta(days=now.weekday())
    return monday.strftime("%Y-%m-%d")


def get_vault_file():
    return f"ha_weekly_vault_{get_week_id()}.json"


vault_lock = threading.RLock()
scan_lock = threading.Lock()


def load_vault():

    with vault_lock:

        path = get_vault_file()

        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    data = json.load(f)

                if data.get("week_id") == get_week_id():

                    if not isinstance(data.get("trades"), dict):
                        data["trades"] = {}

                    return data

            except Exception:
                pass

        # One-time migration from earlier version
        old_path = "ha_weekly_vault.json"

        if os.path.exists(old_path):
            try:
                with open(old_path, "r") as f:
                    old = json.load(f)

                if old.get("week_id") == get_week_id():
                    fresh = {
                        "week_id": get_week_id(),
                        "trades": old.get("trades", {}),
                        "last_scan": old.get("last_scan", "Migrated"),
                        "scan_error": ""
                    }

                    save_vault(fresh)
                    return fresh

            except Exception:
                pass

        fresh = {
            "week_id": get_week_id(),
            "trades": {},
            "last_scan": "Waiting for scan",
            "scan_error": ""
        }

        save_vault(fresh)
        return fresh


def save_vault(data):

    with vault_lock:

        path = get_vault_file()
        temp = path + ".tmp"

        with open(temp, "w") as f:
            json.dump(data, f, indent=2)

        os.replace(temp, path)


# =====================================================
# 4. HEIKIN ASHI
# =====================================================

def compute_heikin_ashi(df):

    ha = pd.DataFrame(index=df.index)

    ha["Close"] = (
        df["Open"] + df["High"] +
        df["Low"] + df["Close"]
    ) / 4

    ha_open = np.zeros(len(df))

    if len(df) == 0:
        return ha

    ha_open[0] = (
        float(df["Open"].iloc[0]) +
        float(df["Close"].iloc[0])
    ) / 2

    for i in range(1, len(df)):
        ha_open[i] = (
            ha_open[i-1] + ha["Close"].iloc[i-1]
        ) / 2

    ha["Open"] = ha_open

    ha["High"] = pd.concat(
        [df["High"], ha["Open"], ha["Close"]],
        axis=1
    ).max(axis=1)

    ha["Low"] = pd.concat(
        [df["Low"], ha["Open"], ha["Close"]],
        axis=1
    ).min(axis=1)

    ha["Color"] = np.where(
        ha["Close"] >= ha["Open"],
        "GREEN",
        "RED"
    )

    return ha


# =====================================================
# 5. TIMEFRAME
# =====================================================

def resample_tf(df, minutes):

    if minutes == 5:
        return df.copy()

    return df.resample(
        f"{minutes}min",
        origin="start_day",
        offset="9h15min",
        label="left",
        closed="left"
    ).agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum"
    }).dropna()


def get_completed_candles(df, minutes):

    if df.empty:
        return df

    now = pd.Timestamp(datetime.now(IST))

    end_times = df.index + pd.Timedelta(minutes=minutes)

    return df.loc[end_times <= now].dropna(
        subset=["Open", "High", "Low", "Close"]
    )


# =====================================================
# 6. MOMENTUM FILTER
# =====================================================

def momentum_filter(df, direction, index):

    if index < 50:
        return False

    close = df["Close"].astype(float)

    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    current = float(close.iloc[index])

    volume = df["Volume"].fillna(0).astype(float)

    avg_volume = volume.iloc[
        max(0, index-20):index
    ].mean()

    current_volume = float(volume.iloc[index])

    volume_ok = (
        avg_volume <= 0
        or current_volume >= avg_volume * VOLUME_MULTIPLIER
    )

    if direction == "BUY":

        trend_ok = (
            current > ema20.iloc[index]
            and ema20.iloc[index] > ema50.iloc[index]
        )

    else:

        trend_ok = (
            current < ema20.iloc[index]
            and ema20.iloc[index] < ema50.iloc[index]
        )

    return bool(trend_ok and volume_ok)


# =====================================================
# 7. BREAKOUT DETECTION
# =====================================================

def detect_signal(ha, df):

    if len(ha) < 55:
        return None

    last = len(ha) - 1

    # Latest colour-change candle
    trigger_idx = None

    for i in range(last, 1, -1):

        if ha["Color"].iloc[i] != ha["Color"].iloc[i-1]:
            trigger_idx = i
            break

    if trigger_idx is None:
        return None

    previous_color = ha["Color"].iloc[trigger_idx-1]

    # At least two consecutive candles before reversal
    count = 0
    j = trigger_idx - 1

    while (
        j >= 0
        and ha["Color"].iloc[j] == previous_color
    ):
        count += 1
        j -= 1

    if count < MIN_SAME_COLOR:
        return None

    trigger_high = float(ha["High"].iloc[trigger_idx])
    trigger_low = float(ha["Low"].iloc[trigger_idx])

    breakout = None

    # Find first candle closing outside trigger range
    for i in range(trigger_idx + 1, last + 1):

        close = float(df["Close"].iloc[i])
        color = ha["Color"].iloc[i]

        if close > trigger_high and color == "GREEN":
            breakout = ("BUY", i)
            break

        if close < trigger_low and color == "RED":
            breakout = ("SELL", i)
            break

    if breakout is None:
        return None

    side, breakout_idx = breakout

    # Only produce a signal on the actual breakout candle
    if breakout_idx != last:
        return None

    # Trend and volume confirmation
    if not momentum_filter(df, side, breakout_idx):
        return None

    entry = float(df["Close"].iloc[last])

    if side == "BUY":
        sl = trigger_low
        risk = entry - sl
        t1 = entry + risk * 1.5
        t2 = entry + risk * 2.5

    else:
        sl = trigger_high
        risk = sl - entry
        t1 = entry - risk * 1.5
        t2 = entry - risk * 2.5

    if risk <= 0 or risk / entry > 0.025:
        return None

    return {
        "side": side,
        "entry": round(entry, 2),
        "sl": round(sl, 2),
        "t1": round(t1, 2),
        "t2": round(t2, 2),
        "trigger_high": round(trigger_high, 2),
        "trigger_low": round(trigger_low, 2),
        "trigger_time": ha.index[trigger_idx].strftime("%d %b %H:%M"),
        "candle_time": ha.index[last].strftime("%d %b %H:%M")
    }


# =====================================================
# 8. DATA HELPERS
# =====================================================

def get_symbol_data(data, symbol):

    try:

        if isinstance(data.columns, pd.MultiIndex):

            if symbol in data.columns.get_level_values(0):
                df = data[symbol].copy()

            elif symbol in data.columns.get_level_values(1):
                df = data.xs(
                    symbol, axis=1, level=1
                ).copy()

            else:
                return pd.DataFrame()

        else:
            df = data.copy()

        required = ["Open", "High", "Low", "Close"]

        if not all(x in df.columns for x in required):
            return pd.DataFrame()

        if "Volume" not in df.columns:
            df["Volume"] = 0

        return df.dropna(subset=required)

    except Exception:
        return pd.DataFrame()


def convert_timezone(df):

    if df.empty:
        return df

    if df.index.tz is None:
        df.index = df.index.tz_localize(IST)
    else:
        df.index = df.index.tz_convert(IST)

    return df.sort_index()


# =====================================================
# 9. MARKET SCANNER
# =====================================================

def run_market_scan():

    if not scan_lock.acquire(blocking=False):
        return

    try:

        vault = load_vault()
        trades = vault["trades"]

        now_str = datetime.now(IST).strftime(
            "%d %b %Y %I:%M:%S %p"
        )

        data = yf.download(
            TOP_100_NSE,
            period="5d",
            interval="5m",
            group_by="ticker",
            progress=False,
            threads=True,
            auto_adjust=False,
            timeout=35
        )

        if data is None or data.empty:
            raise ValueError("No market data received")

        latest_prices = {}
        latest_colors = {}

        for symbol in TOP_100_NSE:

            name = symbol.replace(".NS", "")

            try:

                raw = get_symbol_data(data, symbol)

                if raw.empty:
                    continue

                raw = convert_timezone(raw)

                if len(raw) < 55:
                    continue

                ltp = float(raw["Close"].iloc[-1])
                latest_prices[name] = round(ltp, 2)

                for minutes in TIMEFRAMES:

                    tf = f"{minutes}m"

                    df = resample_tf(raw, minutes)

                    df = get_completed_candles(df, minutes)

                    if len(df) < 55:
                        continue

                    ha = compute_heikin_ashi(df)

                    latest_colors[(name, tf)] = ha["Color"].iloc[-1]

                    signal = detect_signal(ha, df)

                    if signal is None:
                        continue

                    trade_id = (
                        f"{name}_{tf}_{signal['trigger_time']}"
                    )

                    if trade_id in trades:
                        continue

                    trades[trade_id] = {
                        "id": trade_id,
                        "symbol": name,
                        "tf": tf,
                        "side": signal["side"],
                        "entry": signal["entry"],
                        "sl": signal["sl"],
                        "t1": signal["t1"],
                        "t2": signal["t2"],
                        "trigger_high": signal["trigger_high"],
                        "trigger_low": signal["trigger_low"],
                        "trigger_time": signal["trigger_time"],
                        "candle_time": signal["candle_time"],
                        "ltp": round(ltp, 2),
                        "entry_time": datetime.now(
                            IST
                        ).strftime("%d %b %I:%M:%S %p"),
                        "status": "OPEN",
                        "t1_hit": False,
                        "t2_hit": False,
                        "hit_time": None
                    }

            except Exception:
                continue

        # =================================================
        # UPDATE OPEN TRADES
        # =================================================

        for trade in trades.values():

            name = trade.get("symbol")
            tf = trade.get("tf")

            if name not in latest_prices:
                continue

            ltp = latest_prices[name]
            trade["ltp"] = ltp

            if trade.get("status") != "OPEN":
                continue

            side = trade.get("side")
            sl = float(trade.get("sl", 0))
            t1 = float(trade.get("t1", 0))
            t2 = float(trade.get("t2", 0))

            current_color = latest_colors.get((name, tf))

            if side == "BUY":

                if ltp <= sl:

                    trade["status"] = "SL HIT"

                elif ltp >= t1:

                    trade["status"] = "TARGET HIT"
                    trade["t1_hit"] = True

                elif ltp >= t2:

                    trade["t2_hit"] = True

                elif current_color == "RED":

                    trade["status"] = "COLOR EXIT"

            elif side == "SELL":

                if ltp >= sl:

                    trade["status"] = "SL HIT"

                elif ltp <= t1:

                    trade["status"] = "TARGET HIT"
                    trade["t1_hit"] = True

                elif ltp <= t2:

                    trade["t2_hit"] = True

                elif current_color == "GREEN":

                    trade["status"] = "COLOR EXIT"

            if trade.get("status") != "OPEN":

                trade["hit_time"] = datetime.now(
                    IST
                ).strftime("%d %b %I:%M:%S %p")

        vault["trades"] = trades
        vault["last_scan"] = now_str
        vault["scan_error"] = ""

        save_vault(vault)

    except Exception as e:

        vault = load_vault()
        vault["last_scan"] = datetime.now(
            IST
        ).strftime("%d %b %I:%M:%S %p")

        vault["scan_error"] = str(e)[:300]
        save_vault(vault)

    finally:
        scan_lock.release()


# =====================================================
# 10. BACKGROUND WORKER
# =====================================================

@st.cache_resource
def start_worker():

    def worker():

        while True:

            try:
                run_market_scan()
            except Exception:
                pass

            time.sleep(SCAN_SECONDS)

    thread = threading.Thread(
        target=worker,
        daemon=True
    )

    thread.start()

    return True


start_worker()


# =====================================================
# 11. TRADE CARD
# =====================================================

def render_trade_card(t):

    status = t.get("status", "OPEN")

    if status == "TARGET HIT":

        card_cls = "card-target"
        badge = '<span class="status-target">✅ TARGET HIT</span>'

    elif status == "SL HIT":

        card_cls = "card-sl"
        badge = '<span class="status-sl">❌ SL HIT</span>'

    elif status == "COLOR EXIT":

        card_cls = "card-exit"
        badge = '<span class="status-exit">↩ COLOR EXIT</span>'

    else:

        card_cls = (
            "card-buy" if t.get("side") == "BUY"
            else "card-sell"
        )

        badge = '<span class="status-open">● ACTIVE</span>'

    side = t.get("side", "BUY")

    side_class = (
        "side-buy" if side == "BUY"
        else "side-sell"
    )

    html = f"""
<div class="trade-card {card_cls}">
  <div class="row-main">
    <div class="sym-box">
      <span class="sym-name">{t.get('symbol', 'N/A')}</span>
      <span class="tf-pill">{t.get('tf', '')}</span>
      <span class="{side_class}">{side}</span>
    </div>
    <div>{badge}</div>
  </div>
  <div class="levels-row">
    <span>Entry: <b>₹{t.get('entry', 0)}</b></span>
    <span>LTP: <b>₹{t.get('ltp', 0)}</b></span>
    <span class="lvl-t">T1: <b>₹{t.get('t1', 0)}</b></span>
    <span class="lvl-t">T2: <b>₹{t.get('t2', 0)}</b></span>
    <span class="lvl-sl">SL: <b>₹{t.get('sl', 0)}</b></span>
    <span>Trigger H: <b>₹{t.get('trigger_high', 0)}</b></span>
    <span>Trigger L: <b>₹{t.get('trigger_low', 0)}</b></span>
  </div>
  <div class="levels-row">
    <span>Entry Time: <b>{t.get('entry_time', '-')}</b></span>
    <span>Trigger: <b>{t.get('trigger_time', '-')}</b></span>
    <span>Breakout: <b>{t.get('candle_time', '-')}</b></span>
    <span>Result Time: <b>{t.get('hit_time') or 'Pending'}</b></span>
  </div>
</div>
"""

    st.markdown(
        textwrap.dedent(html),
        unsafe_allow_html=True
    )


# =====================================================
# 12. DASHBOARD
# =====================================================

@st.fragment(run_every=15)
def dashboard():

    vault = load_vault()
    trades = list(vault.get("trades", {}).values())

    trades.sort(
        key=lambda x: x.get("entry_time", ""),
        reverse=True
    )

    header = f"""
<div class="top-bar">
  <div class="brand-title">
    📊 QuantPulse HA PRO | TOP 100 NSE
  </div>
  <div class="live-badge">
    ● SCANNER | {vault.get('last_scan', 'Waiting')}
  </div>
</div>
"""

    st.markdown(
        textwrap.dedent(header),
        unsafe_allow_html=True
    )

    if vault.get("scan_error"):
        st.warning("Data issue: " + vault["scan_error"])

    # SUMMARY
    active = [t for t in trades if t.get("status") == "OPEN"]
    targets = [t for t in trades if t.get("status") == "TARGET HIT"]
    losses = [t for t in trades if t.get("status") == "SL HIT"]
    exits = [t for t in trades if t.get("status") == "COLOR EXIT"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Active", len(active))
    c2.metric("Target Hit", len(targets))
    c3.metric("SL Hit", len(losses))
    c4.metric("Colour Exit", len(exits))

    st.caption(
        f"Weekly record: {vault['week_id']} | "
        f"Stocks: {len(TOP_100_NSE)} | "
        f"Timeframes: 5m–30m"
    )

    # CONTROLS
    view = st.radio(
        "Dashboard",
        ["🔥 LIVE SIGNALS", "📒 WEEKLY HISTORY"],
        horizontal=True,
        key="view_mode"
    )

    timeframe = st.selectbox(
        "Timeframe Filter",
        ["ALL", "5m", "10m", "15m", "20m", "25m", "30m"]
    )

    if st.button("🔄 SCAN NOW", use_container_width=True):

        run_market_scan()
        st.rerun()

    if timeframe != "ALL":

        trades = [
            t for t in trades
            if t.get("tf") == timeframe
        ]

    # =================================================
    # LIVE SIGNALS - SEPARATE BUY AND SELL
    # =================================================

    if view == "🔥 LIVE SIGNALS":

        buys = [
            t for t in trades
            if t.get("side") == "BUY"
            and t.get("status") == "OPEN"
        ]

        sells = [
            t for t in trades
            if t.get("side") == "SELL"
            and t.get("status") == "OPEN"
        ]

        buy_tab, sell_tab = st.tabs([
            f"🟢 BUY ({len(buys)})",
            f"🔴 SELL ({len(sells)})"
        ])

        with buy_tab:

            if buys:

                for t in buys:
                    render_trade_card(t)

            else:
                st.info("No active BUY momentum signal.")

        with sell_tab:

            if sells:

                for t in sells:
                    render_trade_card(t)

            else:
                st.info("No active SELL momentum signal.")

    # =================================================
    # WEEKLY HISTORY
    # =================================================

    else:

        buy_history = [
            t for t in trades
            if t.get("side") == "BUY"
            and t.get("status") != "OPEN"
        ]

        sell_history = [
            t for t in trades
            if t.get("side") == "SELL"
            and t.get("status") != "OPEN"
        ]

        buy_tab, sell_tab = st.tabs([
            f"🟢 BUY HISTORY ({len(buy_history)})",
            f"🔴 SELL HISTORY ({len(sell_history)})"
        ])

        with buy_tab:

            if buy_history:

                for t in buy_history:
                    render_trade_card(t)

            else:
                st.info("No completed BUY trades this week.")

        with sell_tab:

            if sell_history:

                for t in sell_history:
                    render_trade_card(t)

            else:
                st.info("No completed SELL trades this week.")

        st.markdown("---")

        st.markdown("### WEEKLY PERFORMANCE")

        wins = len(targets)
        total = wins + len(losses)

        accuracy = (
            round(wins / total * 100, 1)
            if total else 0
        )

        a, b, c = st.columns(3)

        a.metric("Total T1 Wins", wins)
        b.metric("Total SL", len(losses))
        c.metric("Win Rate", f"{accuracy}%")


# =====================================================
# 13. START APP
# =====================================================

dashboard()
