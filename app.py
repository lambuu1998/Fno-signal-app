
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
# 1. CONFIG
# =====================================================

st.set_page_config(
    page_title="QuantPulse HA | NSE Scanner",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "ha_weekly_vault.json"
TIMEFRAMES = [5, 10, 15, 20, 25, 30]
SCAN_SECONDS = 60
MIN_SAME_COLOR = 2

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
# 2. PREMIUM THEME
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
    padding:14px;
    border:1px solid #263044;
    border-radius:9px;
    margin-bottom:15px;
}
.brand-title {
    font-size:19px;
    font-weight:700;
    color:#ffffff;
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
    border-radius:8px;
    padding:12px;
    margin-bottom:9px;
}
.card-buy {
    border-left:4px solid #10b981;
}
.card-sell {
    border-left:4px solid #ef4444;
}
.card-hit-sl {
    background:#351c24;
    border-left:5px solid #ef4444;
}
.card-color-exit {
    background:#302817;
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
    font-weight:700;
    color:white;
}
.tf-pill {
    background:#263449;
    padding:3px 8px;
    border-radius:4px;
    font-size:12px;
}
.side-buy {
    color:#34d399;
    font-weight:bold;
}
.side-sell {
    color:#f87171;
    font-weight:bold;
}
.levels-row {
    display:flex;
    flex-wrap:wrap;
    gap:14px;
    border-top:1px dashed #334155;
    padding-top:9px;
    margin-top:9px;
    font-size:13px;
}
.lvl-t {
    color:#34d399;
}
.lvl-sl {
    color:#f87171;
}
.status-pill-open {
    color:#38bdf8;
    background:#172b3c;
    padding:4px 8px;
    border-radius:4px;
    font-size:12px;
}
.status-pill-loss {
    color:white;
    background:#dc2626;
    padding:4px 8px;
    border-radius:4px;
    font-size:12px;
}
.status-pill-exit {
    color:#fbbf24;
    background:#453414;
    padding:4px 8px;
    border-radius:4px;
    font-size:12px;
}
.small-meta {
    color:#94a3b8;
    font-size:11px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. WEEKLY VAULT
# =====================================================

vault_lock = threading.RLock()


def get_week_id():
    now = datetime.now(IST)
    monday = now - timedelta(days=now.weekday())
    return monday.strftime("%Y-%m-%d")


def load_vault():
    with vault_lock:
        if os.path.exists(VAULT_FILE):
            try:
                with open(VAULT_FILE, "r") as f:
                    data = json.load(f)

                if data.get("week_id") == get_week_id():
                    if not isinstance(data.get("trades"), dict):
                        data["trades"] = {}

                    return data

            except Exception:
                pass

        return {
            "week_id": get_week_id(),
            "trades": {},
            "last_scan": "Waiting for scan",
            "scan_error": ""
        }


def save_vault(data):
    with vault_lock:
        temp = VAULT_FILE + ".tmp"

        with open(temp, "w") as f:
            json.dump(data, f, indent=2)

        os.replace(temp, VAULT_FILE)


# =====================================================
# 4. HEIKIN ASHI
# =====================================================

def compute_heikin_ashi(df):

    ha = pd.DataFrame(index=df.index)

    ha["Close"] = (
        df["Open"] +
        df["High"] +
        df["Low"] +
        df["Close"]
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
            ha_open[i-1] +
            ha["Close"].iloc[i-1]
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
# 5. TIMEFRAME ENGINE
# =====================================================

def resample_to_tf(df, minutes):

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


def completed_candles(df, minutes):

    if df.empty:
        return df

    now = pd.Timestamp(datetime.now(IST))

    ends = df.index + pd.Timedelta(minutes=minutes)

    return df.loc[ends <= now].dropna(
        subset=["Open", "High", "Low", "Close"]
    )


# =====================================================
# 6. BREAKOUT STRATEGY
# =====================================================

def detect_ha_reversal_breakout(ha_df, raw_df):

    if len(ha_df) < 4:
        return None

    # Last completed candle
    confirm_idx = len(ha_df) - 1

    confirm_close = float(
        raw_df["Close"].iloc[confirm_idx]
    )

    confirm_color = ha_df["Color"].iloc[confirm_idx]

    # Find the latest colour-change candle
    trigger_idx = None

    for i in range(confirm_idx, 1, -1):

        if (
            ha_df["Color"].iloc[i]
            != ha_df["Color"].iloc[i-1]
        ):
            trigger_idx = i
            break

    if trigger_idx is None:
        return None

    # Count previous same-colour candles
    previous_color = ha_df["Color"].iloc[
        trigger_idx-1
    ]

    count = 0
    j = trigger_idx - 1

    while (
        j >= 0
        and ha_df["Color"].iloc[j] == previous_color
    ):
        count += 1
        j -= 1

    if count < MIN_SAME_COLOR:
        return None

    trigger_high = float(
        ha_df["High"].iloc[trigger_idx]
    )

    trigger_low = float(
        ha_df["Low"].iloc[trigger_idx]
    )

    # Previous breakout? Ignore late signals.
    previous_closes = raw_df["Close"].iloc[
        trigger_idx+1:confirm_idx
    ]

    if len(previous_closes):

        if (
            (previous_closes > trigger_high).any()
            or
            (previous_closes < trigger_low).any()
        ):
            return None

    candle_time = ha_df.index[
        confirm_idx
    ].strftime("%d %b %H:%M")

    # BUY breakout: actual candle close above trigger high
    if (
        confirm_close > trigger_high
        and confirm_color == "GREEN"
    ):

        entry = confirm_close
        sl = trigger_low
        risk = entry - sl

        if risk <= 0:
            return None

        return {
            "side": "BUY",
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "t1": round(entry + risk*1.5, 2),
            "t2": round(entry + risk*2.5, 2),
            "trigger_high": round(trigger_high, 2),
            "trigger_low": round(trigger_low, 2),
            "candle_time": candle_time
        }

    # SELL breakout: actual candle close below trigger low
    if (
        confirm_close < trigger_low
        and confirm_color == "RED"
    ):

        entry = confirm_close
        sl = trigger_high
        risk = sl - entry

        if risk <= 0:
            return None

        return {
            "side": "SELL",
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "t1": round(entry - risk*1.5, 2),
            "t2": round(entry - risk*2.5, 2),
            "trigger_high": round(trigger_high, 2),
            "trigger_low": round(trigger_low, 2),
            "candle_time": candle_time
        }

    return None


# =====================================================
# 7. YAHOO DATA HELPERS
# =====================================================

def get_symbol_data(data, symbol):

    try:
        if isinstance(data.columns, pd.MultiIndex):

            if symbol in data.columns.get_level_values(0):
                df = data[symbol].copy()

            elif symbol in data.columns.get_level_values(1):
                df = data.xs(
                    symbol,
                    axis=1,
                    level=1
                ).copy()

            else:
                return pd.DataFrame()

        else:
            df = data.copy()

        required = ["Open", "High", "Low", "Close"]

        if not all(c in df.columns for c in required):
            return pd.DataFrame()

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
# 8. MARKET SCANNER
# =====================================================

def run_market_scan():

    vault = load_vault()
    trades = vault["trades"]

    now_str = datetime.now(IST).strftime(
        "%d %b %I:%M:%S %p"
    )

    try:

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
            raise ValueError("Yahoo Finance returned empty data")

    except Exception as e:

        vault["last_scan"] = now_str
        vault["scan_error"] = str(e)[:250]
        save_vault(vault)
        return

    latest_prices = {}
    latest_colors = {}

    for symbol in TOP_100_NSE:

        name = symbol.replace(".NS", "")

        try:

            raw = get_symbol_data(data, symbol)

            if raw.empty:
                continue

            raw = convert_timezone(raw)

            if len(raw) < 10:
                continue

            # Latest available price
            ltp = float(raw["Close"].iloc[-1])
            latest_prices[name] = round(ltp, 2)

            for minutes in TIMEFRAMES:

                tf = f"{minutes}m"

                df = resample_to_tf(raw, minutes)
                df = completed_candles(df, minutes)

                if len(df) < 5:
                    continue

                ha = compute_heikin_ashi(df)

                latest_colors[(name, tf)] = ha["Color"].iloc[-1]

                signal = detect_ha_reversal_breakout(
                    ha,
                    df
                )

                if signal is None:
                    continue

                trade_id = (
                    f"{name}_{tf}_{signal['candle_time']}"
                )

                if trade_id not in trades:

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
                        "ltp": round(ltp, 2),
                        "entry_time": datetime.now(
                            IST
                        ).strftime("%a %I:%M %p"),
                        "candle_time": signal["candle_time"],
                        "status": "OPEN",
                        "hit_time": None,
                        "t1_hit": False,
                        "t2_hit": False
                    }

        except Exception:
            continue

    # =================================================
    # 9. UPDATE OPEN TRADES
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

            if ltp >= t1:
                trade["t1_hit"] = True

            if ltp >= t2:
                trade["t2_hit"] = True

            if ltp <= sl:
                trade["status"] = "SL HIT"

            elif current_color == "RED":
                trade["status"] = "COLOR EXIT"

        elif side == "SELL":

            if ltp <= t1:
                trade["t1_hit"] = True

            if ltp <= t2:
                trade["t2_hit"] = True

            if ltp >= sl:
                trade["status"] = "SL HIT"

            elif current_color == "GREEN":
                trade["status"] = "COLOR EXIT"

        if trade.get("status") != "OPEN":
            trade["hit_time"] = datetime.now(
                IST
            ).strftime("%a %I:%M %p")

    vault["trades"] = trades
    vault["last_scan"] = now_str
    vault["scan_error"] = ""

    save_vault(vault)


# =====================================================
# 10. BACKGROUND SCANNER
# =====================================================

@st.cache_resource
def start_background_worker():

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


start_background_worker()


# =====================================================
# 11. TRADE CARD
# =====================================================

def render_trade_card(t):

    side = t.get("side", "BUY")

    side_cls = (
        "card-buy"
        if side == "BUY"
        else "card-sell"
    )

    if t.get("status") == "SL HIT":

        side_cls += " card-hit-sl"
        status = '<span class="status-pill-loss">❌ SL HIT</span>'

    elif t.get("status") == "COLOR EXIT":

        side_cls += " card-color-exit"
        status = '<span class="status-pill-exit">↩ COLOR EXIT</span>'

    else:

        status = '<span class="status-pill-open">● MOMENTUM ACTIVE</span>'

    t1_text = (
        "✅ HIT"
        if t.get("t1_hit", False)
        else f"₹{t.get('t1', 0)}"
    )

    t2_text = (
        "✅ HIT"
        if t.get("t2_hit", False)
        else f"₹{t.get('t2', 0)}"
    )

    html = f"""
<div class="trade-card {side_cls}">
  <div class="row-main">
    <div class="sym-box">
      <span class="sym-name">{t.get('symbol', 'N/A')}</span>
      <span class="tf-pill">{t.get('tf', '')}</span>
      <span class="{'side-buy' if side == 'BUY' else 'side-sell'}">{side}</span>
      <span class="small-meta">{t.get('entry_time', '')}</span>
    </div>
    <div>{status}</div>
  </div>
  <div class="levels-row">
    <span>Entry: <b>₹{t.get('entry', 0)}</b></span>
    <span>LTP: <b>₹{t.get('ltp', 0)}</b></span>
    <span class="lvl-t">T1: <b>{t1_text}</b></span>
    <span class="lvl-t">T2: <b>{t2_text}</b></span>
    <span class="lvl-sl">SL: <b>₹{t.get('sl', 0)}</b></span>
    <span>High: <b>₹{t.get('trigger_high', 0)}</b></span>
    <span>Low: <b>₹{t.get('trigger_low', 0)}</b></span>
  </div>
</div>
"""

    st.markdown(
        textwrap.dedent(html),
        unsafe_allow_html=True
    )


# =====================================================
# 12. LIVE DASHBOARD
# =====================================================

@st.fragment(run_every=15)
def live_dashboard():

    vault = load_vault()

    trades = list(
        vault.get("trades", {}).values()
    )

    trades.reverse()

    # HEADER - FIXED HTML INDENTATION
    header = f"""
<div class="top-bar">
  <div class="brand-title">
    📊 QuantPulse HA | TOP 100 NSE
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
        st.warning(
            "Data scan issue: " + vault["scan_error"]
        )

    # CONTROLS
    c1, c2, c3 = st.columns([2, 2, 1])

    with c1:

        view = st.radio(
            "View",
            ["🔥 Live Signals", "📒 Weekly History"],
            horizontal=True,
            label_visibility="collapsed"
        )

    with c2:

        tf_filter = st.radio(
            "Timeframe",
            ["ALL", "5m", "10m", "15m", "20m", "25m", "30m"],
            horizontal=True,
            label_visibility="collapsed"
        )

    with c3:

        if st.button(
            "🔄 Scan Now",
            use_container_width=True
        ):

            run_market_scan()
            st.rerun()

    if tf_filter != "ALL":

        trades = [
            t for t in trades
            if t.get("tf") == tf_filter
        ]

    # =================================================
    # LIVE SIGNALS
    # =================================================

    if view == "🔥 Live Signals":

        active = [
            t for t in trades
            if t.get("status") == "OPEN"
        ]

        buys = [
            t for t in active
            if t.get("side") == "BUY"
        ]

        sells = [
            t for t in active
            if t.get("side") == "SELL"
        ]

        st.markdown("### 🟢 BUY Setups")

        if buys:

            for trade in buys:
                render_trade_card(trade)

        else:
            st.info("Abhi koi active BUY signal nahi hai.")

        st.markdown("### 🔴 SELL Setups")

        if sells:

            for trade in sells:
                render_trade_card(trade)

        else:
            st.info("Abhi koi active SELL signal nahi hai.")

    # =================================================
    # WEEKLY HISTORY
    # =================================================

    else:

        closed = [
            t for t in trades
            if t.get("status") in ("SL HIT", "COLOR EXIT")
        ]

        active = [
            t for t in trades
            if t.get("status") == "OPEN"
        ]

        sl_hits = sum(
            t.get("status") == "SL HIT"
            for t in closed
        )

        color_exits = sum(
            t.get("status") == "COLOR EXIT"
            for t in closed
        )

        t1_hits = sum(
            t.get("t1_hit", False)
            for t in trades
        )

        t2_hits = sum(
            t.get("t2_hit", False)
            for t in trades
        )

        m1, m2, m3, m4, m5 = st.columns(5)

        m1.metric("Week", vault.get("week_id", ""))
        m2.metric("Active", len(active))
        m3.metric("T1 Hits", t1_hits)
        m4.metric("T2 Hits", t2_hits)
        m5.metric("SL Hits", sl_hits)

        st.markdown("---")

        st.markdown(
            f"### ↩ Colour Exits: {color_exits}"
        )

        if closed:

            for trade in closed:
                render_trade_card(trade)

        else:
            st.info("Abhi koi closed trade nahi hai.")


# =====================================================
# 13. RUN
# =====================================================

live_dashboard()
