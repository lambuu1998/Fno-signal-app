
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
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="QuantPulse HA • Top 100 NSE",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "ha_weekly_vault.json"
TIMEFRAMES = [5, 10, 15, 20, 25, 30]
MIN_SAME_COLOR = 2
SCAN_SECONDS = 60

TOP_100_NSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "BHARTIARTL.NS",
    "ICICIBANK.NS", "INFY.NS", "SBIN.NS", "LICI.NS",
    "ITC.NS", "HINDUNILVR.NS", "LT.NS", "BAJFINANCE.NS",
    "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS", "ADANIENT.NS",
    "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "TATAMOTORS.NS",
    "NTPC.NS", "AXISBANK.NS", "ADANIPORTS.NS", "ULTRACEMCO.NS",
    "ASIANPAINT.NS", "COALINDIA.NS", "BAJAJFINSV.NS", "DMART.NS",
    "POWERGRID.NS", "NESTLEIND.NS", "WIPRO.NS", "M&M.NS",
    "HAL.NS", "BEL.NS", "TRENT.NS", "JSWSTEEL.NS",
    "TATASTEEL.NS", "DLF.NS", "IOC.NS", "VBL.NS",
    "ZOMATO.NS", "JIOFIN.NS", "SIEMENS.NS", "IRFC.NS",
    "GRASIM.NS", "LTIM.NS", "PIDILITIND.NS", "HINDZINC.NS",
    "TECHM.NS", "SBILIFE.NS", "HDFCLIFE.NS", "INDIGO.NS",
    "ADANIPOWER.NS", "BRITANNIA.NS", "GODREJCP.NS",
    "BAJAJ-AUTO.NS", "EICHERMOT.NS", "PFC.NS", "RECLTD.NS",
    "CIPLA.NS", "BANKBARODA.NS", "PNB.NS", "GAIL.NS",
    "AMBUJACEM.NS", "BPCL.NS", "TATAPOWER.NS", "DIVISLAB.NS",
    "ABB.NS", "HAVELLS.NS", "TVSMOTOR.NS", "CHOLAFIN.NS",
    "MANKIND.NS", "DRREDDY.NS", "APOLLOHOSP.NS", "CANBK.NS",
    "UNIONBANK.NS", "SHRIRAMFIN.NS", "HEROMOTOCO.NS",
    "VEDL.NS", "MARICO.NS", "DABUR.NS", "INDUSINDBK.NS",
    "BHEL.NS", "ZYDUSLIFE.NS", "ICICIPRULI.NS",
    "TORNTPHARM.NS", "NAUKRI.NS", "MAXHEALTH.NS",
    "POLYCAB.NS", "CGPOWER.NS", "ICICIGI.NS",
    "BOSCHLTD.NS", "MOTHERSON.NS", "SUZLON.NS",
    "IDFCFIRSTB.NS", "LODHA.NS", "CUMMINSIND.NS",
    "PERSISTENT.NS", "DIXON.NS", "LUPIN.NS"
]

# ==========================================
# PREMIUM DARK THEME
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #0b0e14;
    color: #e2e8f0;
}
.block-container {
    padding-top: 1rem;
    max-width: 1400px;
}
.top-bar {
    display:flex;
    justify-content:space-between;
    align-items:center;
    background:#131722;
    padding:12px 16px;
    border-radius:8px;
    border:1px solid #263044;
    margin-bottom:14px;
    flex-wrap:wrap;
    gap:8px;
}
.brand-title {
    font-size:1.15rem;
    font-weight:700;
    color:#ffffff;
}
.live-badge {
    background:rgba(16,185,129,.15);
    color:#10b981;
    padding:4px 10px;
    border-radius:12px;
    font-size:.75rem;
}
.trade-card {
    background:#131722;
    border:1px solid #22293a;
    border-radius:7px;
    padding:10px 12px;
    margin-bottom:8px;
}
.card-buy {
    border-left:4px solid #10b981;
}
.card-sell {
    border-left:4px solid #ef4444;
}
.card-hit-sl {
    background:rgba(239,68,68,.12);
    border-left:5px solid #ef4444;
}
.card-color-exit {
    background:rgba(245,158,11,.10);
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
    gap:8px;
}
.sym-name {
    font-weight:700;
    color:white;
    font-size:.95rem;
}
.tf-pill {
    background:#1e293b;
    color:#94a3b8;
    padding:3px 7px;
    border-radius:4px;
    font-size:.72rem;
}
.side-buy {
    color:#34d399;
    font-weight:700;
}
.side-sell {
    color:#f87171;
    font-weight:700;
}
.levels-row {
    display:flex;
    gap:15px;
    flex-wrap:wrap;
    border-top:1px dashed #293244;
    padding-top:8px;
    margin-top:8px;
    font-size:.82rem;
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
    font-size:.72rem;
}
.status-pill-loss {
    color:white;
    background:#dc2626;
    padding:4px 8px;
    border-radius:4px;
    font-size:.72rem;
}
.status-pill-exit {
    color:#fbbf24;
    background:#453414;
    padding:4px 8px;
    border-radius:4px;
    font-size:.72rem;
}
.small-meta {
    color:#64748b;
    font-size:.72rem;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# WEEKLY VAULT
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
                    data.setdefault("trades", {})
                    return data
            except Exception:
                pass

        fresh = {
            "week_id": current_week,
            "trades": {},
            "last_scan": "Starting..."
        }

        with open(VAULT_FILE, "w") as f:
            json.dump(fresh, f, indent=2)

        return fresh


def save_vault(data):
    with vault_lock:
        temp_file = VAULT_FILE + ".tmp"

        with open(temp_file, "w") as f:
            json.dump(data, f, indent=2)

        os.replace(temp_file, VAULT_FILE)


# ==========================================
# HEIKIN ASHI ENGINE
# ==========================================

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
            ha_open[i - 1] +
            ha["Close"].iloc[i - 1]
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


# ==========================================
# TIMEFRAME RESAMPLING
# ==========================================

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


def get_completed_candles(df, minutes):

    if df.empty:
        return df

    now = pd.Timestamp(datetime.now(IST))

    # Yahoo candle timestamps represent candle start.
    candle_end = df.index + pd.Timedelta(minutes=minutes)

    completed = df.loc[candle_end <= now]

    return completed.dropna(
        subset=["Open", "High", "Low", "Close"]
    )


# ==========================================
# CORE STRATEGY
# ==========================================

def detect_ha_reversal_breakout(ha_df, raw_df):

    """
    RULES:

    1. Minimum 2 consecutive same-colour HA candles.
    2. Opposite-colour candle becomes trigger candle.
    3. Save trigger High and Low.
    4. Wait for any subsequent candle to CLOSE beyond either level.
    5. BUY = close above trigger high + GREEN HA candle.
    6. SELL = close below trigger low + RED HA candle.
    7. No wick-only breakout.
    """

    if len(ha_df) < MIN_SAME_COLOR + 2:
        return None

    confirm_idx = len(ha_df) - 1

    confirm_close = float(
        raw_df["Close"].iloc[confirm_idx]
    )

    confirm_color = ha_df["Color"].iloc[confirm_idx]

    # Find most recent valid colour-change candle.
    trigger_idx = None

    for i in range(confirm_idx - 1, 1, -1):

        trigger_color = ha_df["Color"].iloc[i]
        previous_color = ha_df["Color"].iloc[i - 1]

        if trigger_color == previous_color:
            continue

        # Count same-colour candles before trigger.
        count = 0
        j = i - 1

        while (
            j >= 0 and
            ha_df["Color"].iloc[j] == previous_color
        ):
            count += 1
            j -= 1

        if count >= MIN_SAME_COLOR:
            trigger_idx = i
            break

    if trigger_idx is None:
        return None

    trigger_high = float(
        ha_df["High"].iloc[trigger_idx]
    )

    trigger_low = float(
        ha_df["Low"].iloc[trigger_idx]
    )

    # If a previous candle already broke the range,
    # do not generate a late signal.
    previous_closes = raw_df["Close"].iloc[
        trigger_idx + 1:confirm_idx
    ]

    if len(previous_closes) > 0:

        already_broken = (
            (previous_closes > trigger_high).any()
            or
            (previous_closes < trigger_low).any()
        )

        if already_broken:
            return None

    candle_time = ha_df.index[
        confirm_idx
    ].strftime("%d %b %H:%M")

    # BUY breakout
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
            "t1": round(entry + risk * 1.5, 2),
            "t2": round(entry + risk * 2.5, 2),
            "trigger_high": round(trigger_high, 2),
            "trigger_low": round(trigger_low, 2),
            "candle_time": candle_time
        }

    # SELL breakout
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
            "t1": round(entry - risk * 1.5, 2),
            "t2": round(entry - risk * 2.5, 2),
            "trigger_high": round(trigger_high, 2),
            "trigger_low": round(trigger_low, 2),
            "candle_time": candle_time
        }

    return None


# ==========================================
# DATA EXTRACTION
# ==========================================

def get_symbol_data(all_data, symbol):

    try:

        if isinstance(all_data.columns, pd.MultiIndex):

            if symbol in all_data.columns.get_level_values(0):
                df = all_data[symbol].copy()

            else:
                return pd.DataFrame()

        else:
            df = all_data.copy()

        df = df.dropna(subset=["Close"])

        return df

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


# ==========================================
# MARKET SCANNER
# ==========================================

def run_market_scan():

    vault = load_vault()
    trades = vault["trades"]

    now_str = datetime.now(IST).strftime(
        "%d %b %I:%M:%S %p"
    )

    try:

        all_data = yf.download(
            TOP_100_NSE,
            period="5d",
            interval="5m",
            group_by="ticker",
            progress=False,
            threads=True,
            auto_adjust=False,
            timeout=30
        )

        if all_data is None or all_data.empty:
            return

    except Exception:
        return

    latest_prices = {}
    latest_colors = {}

    for sym in TOP_100_NSE:

        clean_name = sym.replace(".NS", "")

        try:

            raw_5m = get_symbol_data(all_data, sym)

            if raw_5m.empty:
                continue

            raw_5m = convert_timezone(raw_5m)

            if len(raw_5m) < 10:
                continue

            ltp = float(raw_5m["Close"].iloc[-1])

            latest_prices[clean_name] = round(ltp, 2)

            # Build every requested timeframe.
            for minutes in TIMEFRAMES:

                tf = f"{minutes}m"

                df_tf = resample_to_tf(
                    raw_5m,
                    minutes
                )

                df_tf = get_completed_candles(
                    df_tf,
                    minutes
                )

                if len(df_tf) < 5:
                    continue

                ha_df = compute_heikin_ashi(df_tf)

                # Latest completed HA colour.
                current_color = ha_df["Color"].iloc[-1]

                latest_colors[(clean_name, tf)] = current_color

                # Find breakout signal.
                sig = detect_ha_reversal_breakout(
                    ha_df,
                    df_tf
                )

                if sig is None:
                    continue

                trade_id = (
                    f"{clean_name}_{tf}_{sig['candle_time']}"
                )

                # Do not duplicate same candle signal.
                if trade_id not in trades:

                    trades[trade_id] = {
                        "id": trade_id,
                        "symbol": clean_name,
                        "tf": tf,
                        "side": sig["side"],
                        "entry": sig["entry"],
                        "sl": sig["sl"],
                        "t1": sig["t1"],
                        "t2": sig["t2"],
                        "trigger_high": sig["trigger_high"],
                        "trigger_low": sig["trigger_low"],
                        "ltp": round(ltp, 2),
                        "entry_time": datetime.now(
                            IST
                        ).strftime("%a %I:%M %p"),
                        "candle_time": sig["candle_time"],
                        "status": "OPEN",
                        "hit_time": None,
                        "t1_hit": False,
                        "t2_hit": False
                    }

        except Exception:
            continue

    # ======================================
    # UPDATE OPEN TRADES
    # ======================================

    for tid, t in trades.items():

        sym = t["symbol"]
        tf = t["tf"]

        if sym not in latest_prices:
            continue

        curr = round(latest_prices[sym], 2)
        t["ltp"] = curr

        if t["status"] != "OPEN":
            continue

        # Record targets without closing momentum trade.
        if t["side"] == "BUY":

            if curr >= t["t1"]:
                t["t1_hit"] = True

            if curr >= t["t2"]:
                t["t2_hit"] = True

            # SL gets priority.
            if curr <= t["sl"]:
                t["status"] = "SL HIT"

            else:

                current_color = latest_colors.get(
                    (sym, tf)
                )

                # Exit when opposite HA candle closes.
                if current_color == "RED":
                    t["status"] = "COLOR EXIT"

        elif t["side"] == "SELL":

            if curr <= t["t1"]:
                t["t1_hit"] = True

            if curr <= t["t2"]:
                t["t2_hit"] = True

            if curr >= t["sl"]:
                t["status"] = "SL HIT"

            else:

                current_color = latest_colors.get(
                    (sym, tf)
                )

                if current_color == "GREEN":
                    t["status"] = "COLOR EXIT"

        if t["status"] != "OPEN":

            t["hit_time"] = datetime.now(
                IST
            ).strftime("%a %I:%M %p")

    vault["trades"] = trades
    vault["last_scan"] = now_str

    save_vault(vault)


# ==========================================
# BACKGROUND WORKER
# ==========================================

def start_background_worker():

    if not st.session_state.get("worker_started"):

        st.session_state["worker_started"] = True

        def loop():

            while True:

                try:
                    run_market_scan()
                except Exception:
                    pass

                time.sleep(SCAN_SECONDS)

        thread = threading.Thread(
            target=loop,
            daemon=True
        )

        thread.start()


start_background_worker()


# ==========================================
# TRADE CARD
# ==========================================

def render_trade_card(t):

    side_cls = (
        "card-buy"
        if t["side"] == "BUY"
        else "card-sell"
    )

    side_badge = (
        "side-buy"
        if t["side"] == "BUY"
        else "side-sell"
    )

    if t["status"] == "SL HIT":

        side_cls += " card-hit-sl"

        status_html = (
            '<span class="status-pill-loss">'
            '❌ SL HIT'
            '</span>'
        )

    elif t["status"] == "COLOR EXIT":

        side_cls += " card-color-exit"

        status_html = (
            '<span class="status-pill-exit">'
            '↩ COLOR EXIT'
            '</span>'
        )

    else:

        status_html = (
            '<span class="status-pill-open">'
            '● MOMENTUM ACTIVE'
            '</span>'
        )

    t1_text = (
        "✅ T1 HIT"
        if t.get("t1_hit")
        else f"₹{t['t1']}"
    )

    t2_text = (
        "✅ T2 HIT"
        if t.get("t2_hit")
        else f"₹{t['t2']}"
    )

    html = f"""
    <div class="trade-card {side_cls}">

        <div class="row-main">

            <div class="sym-box">

                <span class="sym-name">
                    {t['symbol']}
                </span>

                <span class="tf-pill">
                    {t['tf']}
                </span>

                <span class="{side_badge}">
                    {t['side']}
                </span>

                <span class="small-meta">
                    Signal: {t['entry_time']}
                    | Candle: {t['candle_time']}
                </span>

            </div>

            <div>{status_html}</div>

        </div>

        <div class="levels-row">

            <span>Entry: <b>₹{t['entry']}</b></span>

            <span>
                LTP: <b>₹{t['ltp']}</b>
            </span>

            <span class="lvl-t">
                T1: <b>{t1_text}</b>
            </span>

            <span class="lvl-t">
                T2: <b>{t2_text}</b>
            </span>

            <span class="lvl-sl">
                SL: <b>₹{t['sl']}</b>
            </span>

            <span>
                Trigger H: <b>₹{t['trigger_high']}</b>
            </span>

            <span>
                Trigger L: <b>₹{t['trigger_low']}</b>
            </span>

        </div>

    </div>
    """

    st.markdown(
        html,
        unsafe_allow_html=True
    )


# ==========================================
# LIVE DASHBOARD
# ==========================================

@st.fragment(run_every=15)
def live_dashboard():

    vault = load_vault()

    trades_list = list(
        vault.get("trades", {}).values()
    )

    trades_list.reverse()

    # Header
    st.markdown(f"""
    <div class="top-bar">

        <div class="brand-title">
            📊 QuantPulse HA • TOP 100 NSE
        </div>

        <div class="live-badge">
            ● LIVE • Updated: {vault.get('last_scan')}
        </div>

    </div>
    """, unsafe_allow_html=True)

    # Navigation
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:

        view_mode = st.radio(
            "View",
            [
                "🔥 Live Signals",
                "📒 Weekly History"
            ],
            horizontal=True,
            label_visibility="collapsed"
        )

    with col2:

        tf_filter = st.radio(
            "Timeframe",
            [
                "ALL",
                "5m",
                "10m",
                "15m",
                "20m",
                "25m",
                "30m"
            ],
            horizontal=True,
            label_visibility="collapsed"
        )

    with col3:

        if st.button(
            "🔄 Scan Now",
            use_container_width=True
        ):

            run_market_scan()
            st.rerun()

    # Filter
    if tf_filter != "ALL":

        trades_list = [
            t for t in trades_list
            if t["tf"] == tf_filter
        ]

    # ======================================
    # LIVE SIGNALS
    # ======================================

    if view_mode == "🔥 Live Signals":

        open_trades = [
            t for t in trades_list
            if t["status"] == "OPEN"
        ]

        buy_trades = [
            t for t in open_trades
            if t["side"] == "BUY"
        ]

        sell_trades = [
            t for t in open_trades
            if t["side"] == "SELL"
        ]

        st.markdown(
            "### 🟢 BUY Setups"
        )

        if buy_trades:

            for t in buy_trades:
                render_trade_card(t)

        else:
            st.info("Abhi koi active BUY signal nahi hai.")

        st.markdown(
            "### 🔴 SELL Setups"
        )

        if sell_trades:

            for t in sell_trades:
                render_trade_card(t)

        else:
            st.info("Abhi koi active SELL signal nahi hai.")

    # ======================================
    # WEEKLY HISTORY
    # ======================================

    else:

        closed_trades = [
            t for t in trades_list
            if t["status"] in (
                "SL HIT",
                "COLOR EXIT"
            )
        ]

        active_trades = [
            t for t in trades_list
            if t["status"] == "OPEN"
        ]

        sl_count = sum(
            1 for t in closed_trades
            if t["status"] == "SL HIT"
        )

        exit_count = sum(
            1 for t in closed_trades
            if t["status"] == "COLOR EXIT"
        )

        t1_count = sum(
            1 for t in trades_list
            if t.get("t1_hit")
        )

        t2_count = sum(
            1 for t in trades_list
            if t.get("t2_hit")
        )

        m1, m2, m3, m4, m5 = st.columns(5)

        m1.metric(
            "Week",
            vault.get("week_id", "")
        )

        m2.metric(
            "Active",
            len(active_trades)
        )

        m3.metric(
            "T1 Reached",
            t1_count
        )

        m4.metric(
            "T2 Reached",
            t2_count
        )

        m5.metric(
            "SL Hits",
            sl_count
        )

        st.markdown("---")

        st.markdown(
            f"### ↩ Colour Exits: {exit_count}"
        )

        if closed_trades:

            for t in closed_trades:
                render_trade_card(t)

        else:

            st.info(
                "Is week mein abhi koi closed trade record nahi hai."
            )


# ==========================================
# RUN APP
# ==========================================

live_dashboard()

