
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import time
import html
from datetime import datetime, timedelta
import pytz

# =========================================================
# QUANTPULSE HA PRO - COMPLETE SINGLE FILE APP
# =========================================================

st.set_page_config(
    page_title="QuantPulse HA PRO",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT = "quantpulse_weekly_vault.json"
TIMEFRAMES = [5, 10, 15, 20, 25, 30]
SCAN_INTERVAL = 60
TOP_100 = [
    "RELIANCE.NS","TCS.NS","HDFCBANK.NS","BHARTIARTL.NS",
    "ICICIBANK.NS","INFY.NS","SBIN.NS","LICI.NS",
    "ITC.NS","HINDUNILVR.NS","LT.NS","BAJFINANCE.NS",
    "HCLTECH.NS","MARUTI.NS","SUNPHARMA.NS","ADANIENT.NS",
    "KOTAKBANK.NS","TITAN.NS","ONGC.NS","TMPV.NS",
    "NTPC.NS","AXISBANK.NS","ADANIPORTS.NS","ULTRACEMCO.NS",
    "ASIANPAINT.NS","COALINDIA.NS","BAJAJFINSV.NS","DMART.NS",
    "POWERGRID.NS","NESTLEIND.NS","WIPRO.NS","M&M.NS",
    "HAL.NS","BEL.NS","TRENT.NS","JSWSTEEL.NS",
    "TATASTEEL.NS","DLF.NS","IOC.NS","VBL.NS",
    "ETERNAL.NS","JIOFIN.NS","SIEMENS.NS","IRFC.NS",
    "GRASIM.NS","LTIM.NS","PIDILITIND.NS","HINDZINC.NS",
    "TECHM.NS","SBILIFE.NS","HDFCLIFE.NS","INDIGO.NS",
    "ADANIPOWER.NS","BRITANNIA.NS","GODREJCP.NS","BAJAJ-AUTO.NS",
    "EICHERMOT.NS","PFC.NS","RECLTD.NS","CIPLA.NS",
    "BANKBARODA.NS","PNB.NS","GAIL.NS","AMBUJACEM.NS",
    "BPCL.NS","TATAPOWER.NS","DIVISLAB.NS","ABB.NS",
    "HAVELLS.NS","TVSMOTOR.NS","CHOLAFIN.NS","MANKIND.NS",
    "DRREDDY.NS","APOLLOHOSP.NS","CANBK.NS","UNIONBANK.NS",
    "SHRIRAMFIN.NS","HEROMOTOCO.NS","VEDL.NS","MARICO.NS",
    "DABUR.NS","INDUSINDBK.NS","BHEL.NS","ZYDUSLIFE.NS",
    "ICICIPRULI.NS","TORNTPHARM.NS","NAUKRI.NS","MAXHEALTH.NS",
    "POLYCAB.NS","CGPOWER.NS","ICICIGI.NS","BOSCHLTD.NS",
    "MOTHERSON.NS","SUZLON.NS","IDFCFIRSTB.NS","LODHA.NS",
    "CUMMINSIND.NS","PERSISTENT.NS","DIXON.NS","LUPIN.NS"
]

INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN"
}

# =========================================================
# DESIGN
# =========================================================

st.markdown("""
<style>
.stApp {background:#0b0e14;color:#e2e8f0}
.block-container {padding-top:1rem;max-width:1450px}
.topbar {
 background:#151b28;border:1px solid #293449;
 border-radius:12px;padding:17px;margin-bottom:15px
}
.brand {font-size:23px;font-weight:800;color:white}
.sub {color:#94a3b8;font-size:12px}
.card {
 background:#151b28;border:1px solid #293449;
 border-radius:10px;padding:13px;margin-bottom:9px
}
.buy {border-left:5px solid #10b981}
.sell {border-left:5px solid #ef4444}
.win {border-left:5px solid #10b981;background:#123326}
.loss {border-left:5px solid #ef4444;background:#351d25}
.exit {border-left:5px solid #f59e0b;background:#352b18}
.small {font-size:12px;color:#94a3b8}
.green {color:#34d399;font-weight:800}
.red {color:#fb7185;font-weight:800}
.price {font-size:14px;font-weight:700}
</style>
""", unsafe_allow_html=True)


# =========================================================
# TIME AND WEEKLY STORAGE
# =========================================================

def now_ist():
    return datetime.now(IST)


def week_id():
    d = now_ist()
    monday = d - timedelta(days=d.weekday())
    return monday.strftime("%Y-%m-%d")


def load_vault():
    if os.path.exists(VAULT):
        try:
            with open(VAULT, "r") as f:
                data = json.load(f)
            if data.get("week_id") == week_id():
                return data
        except Exception:
            pass

    return {
        "week_id": week_id(),
        "trades": {},
        "last_scan": "Not scanned",
        "error": ""
    }


def save_vault(data):
    temp = VAULT + ".tmp"
    with open(temp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(temp, VAULT)


# =========================================================
# DATA DOWNLOAD
# =========================================================

@st.cache_data(ttl=45, show_spinner=False)
def download_data(tickers, period, interval):
    return yf.download(
        tickers=list(tickers),
        period=period,
        interval=interval,
        group_by="ticker",
        auto_adjust=False,
        progress=False,
        threads=True,
        timeout=35
    )


def extract_symbol(data, symbol):
    try:
        if isinstance(data.columns, pd.MultiIndex):
            if symbol in data.columns.get_level_values(0):
                df = data[symbol].copy()
            elif symbol in data.columns.get_level_values(1):
                df = data.xs(symbol, axis=1, level=1).copy()
            else:
                return pd.DataFrame()
        else:
            df = data.copy()

        required = ["Open", "High", "Low", "Close"]
        if not all(c in df.columns for c in required):
            return pd.DataFrame()

        if "Volume" not in df.columns:
            df["Volume"] = 0

        df = df.dropna(subset=required)

        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC").tz_convert(IST)
        else:
            df.index = df.index.tz_convert(IST)

        return df.sort_index()

    except Exception:
        return pd.DataFrame()


# =========================================================
# HEIKIN ASHI
# =========================================================

def heikin_ashi(df):
    if df.empty:
        return pd.DataFrame()

    ha = pd.DataFrame(index=df.index)

    ha["Close"] = (
        df["Open"] + df["High"] +
        df["Low"] + df["Close"]
    ) / 4

    opens = np.zeros(len(df))
    opens[0] = (
        float(df["Open"].iloc[0]) +
        float(df["Close"].iloc[0])
    ) / 2

    for i in range(1, len(df)):
        opens[i] = (
            opens[i-1] + ha["Close"].iloc[i-1]
        ) / 2

    ha["Open"] = opens
    ha["High"] = pd.concat(
        [df["High"], ha["Open"], ha["Close"]], axis=1
    ).max(axis=1)
    ha["Low"] = pd.concat(
        [df["Low"], ha["Open"], ha["Close"]], axis=1
    ).min(axis=1)

    ha["Color"] = np.where(
        ha["Close"] >= ha["Open"], "GREEN", "RED"
    )

    return ha


def make_timeframe(df, minutes):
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

    now = pd.Timestamp(now_ist())
    end = df.index + pd.Timedelta(minutes=minutes)
    return df.loc[end <= now].copy()


# =========================================================
# TREND AND VOLUME CONFIRMATION
# =========================================================

def trend_confirmation(df, side):
    if len(df) < 50:
        return False

    close = df["Close"].astype(float)
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    volume = df["Volume"].fillna(0)
    avg_volume = volume.iloc[-21:-1].mean()
    current_volume = volume.iloc[-1]

    volume_ok = (
        avg_volume <= 0
        or current_volume >= avg_volume * 1.10
    )

    if side == "BUY":
        trend_ok = close.iloc[-1] > ema20.iloc[-1] > ema50.iloc[-1]
    else:
        trend_ok = close.iloc[-1] < ema20.iloc[-1] < ema50.iloc[-1]

    return bool(trend_ok and volume_ok)


# =========================================================
# MAIN HEIKIN ASHI STRATEGY
# =========================================================

def ha_signal(df):
    if len(df) < 50:
        return None

    ha = heikin_ashi(df)
    last = len(ha) - 1

    trigger = None

    for i in range(last, 1, -1):
        if ha["Color"].iloc[i] != ha["Color"].iloc[i-1]:
            trigger = i
            break

    if trigger is None:
        return None

    previous_color = ha["Color"].iloc[trigger-1]

    count = 0
    j = trigger - 1

    while j >= 0 and ha["Color"].iloc[j] == previous_color:
        count += 1
        j -= 1

    if count < 2:
        return None

    high = float(ha["High"].iloc[trigger])
    low = float(ha["Low"].iloc[trigger])

    breakout = None

    for i in range(trigger + 1, last + 1):
        close = float(df["Close"].iloc[i])
        color = ha["Color"].iloc[i]

        if close > high and color == "GREEN":
            breakout = ("BUY", i)
            break

        if close < low and color == "RED":
            breakout = ("SELL", i)
            break

    if breakout is None or breakout[1] != last:
        return None

    side = breakout[0]

    if not trend_confirmation(df, side):
        return None

    entry = float(df["Close"].iloc[-1])

    if side == "BUY":
        sl = low
        risk = entry - sl
        t1 = entry + 1.5 * risk
        t2 = entry + 2.5 * risk
    else:
        sl = high
        risk = sl - entry
        t1 = entry - 1.5 * risk
        t2 = entry - 2.5 * risk

    if risk <= 0 or risk / entry > 0.025:
        return None

    return {
        "side": side,
        "entry": round(entry, 2),
        "sl": round(sl, 2),
        "t1": round(t1, 2),
        "t2": round(t2, 2),
        "trigger_high": round(high, 2),
        "trigger_low": round(low, 2),
        "trigger_time": str(ha.index[trigger]),
        "candle_time": str(ha.index[-1])
    }


# =========================================================
# MOMENTUM SCANNERS: 1H / 4H
# =========================================================

def momentum_signal(df, minutes):
    if len(df) < 55:
        return None

    candles = make_timeframe(df, minutes)
    candles = completed_candles(candles, minutes)

    if len(candles) < 50:
        return None

    close = candles["Close"]
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    if close.iloc[-1] > ema20.iloc[-1] > ema50.iloc[-1]:
        side = "BUY"
    elif close.iloc[-1] < ema20.iloc[-1] < ema50.iloc[-1]:
        side = "SELL"
    else:
        return None

    if not trend_confirmation(candles, side):
        return None

    return {
        "side": side,
        "entry": round(float(close.iloc[-1]), 2),
        "time": str(candles.index[-1])
    }


# =========================================================
# DAILY MOMENTUM / BTST / 52 WEEK
# =========================================================

def daily_analysis(df):
    if len(df) < 55:
        return None

    close = df["Close"].astype(float)
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    side = "WAIT"

    if close.iloc[-1] > ema20.iloc[-1] > ema50.iloc[-1]:
        side = "BUY"
    elif close.iloc[-1] < ema20.iloc[-1] < ema50.iloc[-1]:
        side = "SELL"

    high52 = float(df["High"].tail(252).max())
    low52 = float(df["Low"].tail(252).min())

    return {
        "side": side,
        "price": round(float(close.iloc[-1]), 2),
        "high52": round(high52, 2),
        "low52": round(low52, 2),
        "ema20": round(float(ema20.iloc[-1]), 2),
        "ema50": round(float(ema50.iloc[-1]), 2)
    }


# =========================================================
# OPENING RANGE BREAKOUT
# =========================================================

def orb_signal(df):
    if df.empty:
        return None

    today = df[df.index.date == now_ist().date()]

    if len(today) < 4:
        return None

    opening = today.between_time("09:15", "09:30")

    if len(opening) < 2:
        return None

    high = float(opening["High"].max())
    low = float(opening["Low"].min())
    last = float(today["Close"].iloc[-1])

    if last > high:
        return {
            "side": "BUY",
            "entry": round(last, 2),
            "sl": round(low, 2),
            "time": str(today.index[-1])
        }

    if last < low:
        return {
            "side": "SELL",
            "entry": round(last, 2),
            "sl": round(high, 2),
            "time": str(today.index[-1])
        }

    return None


# =========================================================
# SCANNER
# =========================================================

def run_scan():

    vault = load_vault()
    trades = vault["trades"]

    symbols = list(dict.fromkeys(
        TOP_100 + list(INDICES.values())
    ))

    try:
        intraday = download_data(
            symbols, "5d", "5m"
        )

        daily = download_data(
            TOP_100, "1y", "1d"
        )

        if intraday is None or intraday.empty:
            raise ValueError("Intraday data unavailable")

        prices = {}
        colors = {}
        daily_results = {}
        momentum_results = {}
        orb_results = {}

        for symbol in symbols:

            name = symbol.replace(".NS", "")

            try:
                raw = extract_symbol(intraday, symbol)

                if raw.empty:
                    continue

                prices[name] = round(
                    float(raw["Close"].iloc[-1]), 2
                )

                if symbol not in INDICES.values():

                    ddf = extract_symbol(daily, symbol)

                    analysis = daily_analysis(ddf)

                    if analysis:
                        daily_results[name] = analysis

                    for minutes in [60, 240]:
                        result = momentum_signal(raw, minutes)

                        if result:
                            momentum_results[
                                f"{name}_{minutes}"
                            ] = result

                    orb = orb_signal(raw)

                    if orb:
                        orb_results[name] = orb

                    for minutes in TIMEFRAMES:

                        tf = f"{minutes}m"
                        candles = make_timeframe(raw, minutes)
                        candles = completed_candles(candles, minutes)

                        if len(candles) < 50:
                            continue

                        ha = heikin_ashi(candles)

                        colors[(name, tf)] = ha["Color"].iloc[-1]

                        signal = ha_signal(candles)

                        if signal is None:
                            continue

                        trade_id = (
                            f"{name}_{tf}_"
                            f"{signal['candle_time']}"
                        )

                        if trade_id in trades:
                            continue

                        entry = signal["entry"]

                        trades[trade_id] = {
                            "id": trade_id,
                            "symbol": name,
                            "tf": tf,
                            "side": signal["side"],
                            "entry": entry,
                            "sl": signal["sl"],
                            "t1": signal["t1"],
                            "t2": signal["t2"],
                            "trigger_high": signal["trigger_high"],
                            "trigger_low": signal["trigger_low"],
                            "trigger_time": signal["trigger_time"],
                            "candle_time": signal["candle_time"],
                            "entry_time": now_ist().strftime(
                                "%d %b %Y %I:%M:%S %p"
                            ),
                            "ltp": entry,
                            "status": "OPEN",
                            "hit_time": None
                        }

            except Exception:
                continue

        # Update open trade results
        for trade in trades.values():

            name = trade["symbol"]

            if name not in prices:
                continue

            ltp = prices[name]
            trade["ltp"] = ltp

            if trade["status"] != "OPEN":
                continue

            side = trade["side"]

            if side == "BUY":
                if ltp <= trade["sl"]:
                    trade["status"] = "SL HIT"
                elif ltp >= trade["t1"]:
                    trade["status"] = "TARGET HIT"
                elif colors.get((name, trade["tf"])) == "RED":
                    trade["status"] = "COLOR EXIT"

            else:
                if ltp >= trade["sl"]:
                    trade["status"] = "SL HIT"
                elif ltp <= trade["t1"]:
                    trade["status"] = "TARGET HIT"
                elif colors.get((name, trade["tf"])) == "GREEN":
                    trade["status"] = "COLOR EXIT"

            if trade["status"] != "OPEN":
                trade["hit_time"] = now_ist().strftime(
                    "%d %b %Y %I:%M:%S %p"
                )

        vault.update({
            "trades": trades,
            "last_scan": now_ist().strftime(
                "%d %b %Y %I:%M:%S %p"
            ),
            "error": ""
        })

        save_vault(vault)

        st.session_state["daily_results"] = daily_results
        st.session_state["momentum_results"] = momentum_results
        st.session_state["orb_results"] = orb_results
        st.session_state["index_prices"] = {
            name: prices.get(symbol.replace(".NS", ""), None)
            for name, symbol in INDICES.items()
        }

    except Exception as e:
        vault["error"] = str(e)[:300]
        save_vault(vault)


# =========================================================
# TRADE CARD
# =========================================================

def trade_card(t):

    status = t["status"]

    if status == "TARGET HIT":
        cls = "win"
        badge = "🟢 TARGET HIT"
    elif status == "SL HIT":
        cls = "loss"
        badge = "🔴 SL HIT"
    elif status == "COLOR EXIT":
        cls = "exit"
        badge = "🟡 COLOR REVERSAL EXIT"
    else:
        cls = "buy" if t["side"] == "BUY" else "sell"
        badge = "🔵 ACTIVE"

    st.markdown(f"""
    <div class="card {cls}">
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap">
        <b style="font-size:17px">{html.escape(t['symbol'])}
        &nbsp; {html.escape(t['tf'])}</b>
        <b>{t['side']} | {badge}</b>
      </div>
      <div style="display:flex;gap:16px;flex-wrap:wrap;margin-top:12px">
        <span>Entry <b>₹{t['entry']}</b></span>
        <span>LTP <b>₹{t['ltp']}</b></span>
        <span class="green">T1 ₹{t['t1']}</span>
        <span class="green">T2 ₹{t['t2']}</span>
        <span class="red">SL ₹{t['sl']}</span>
      </div>
      <div class="small" style="margin-top:10px">
        Trigger High: ₹{t['trigger_high']} |
        Trigger Low: ₹{t['trigger_low']}
      </div>
      <div class="small">
        Entry: {html.escape(t['entry_time'])} |
        Result: {html.escape(t['hit_time'] or 'Pending')}
      </div>
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# DASHBOARD
# =========================================================

@st.fragment(run_every=60)
def dashboard():

    run_scan()

    vault = load_vault()
    trades = list(vault["trades"].values())

    trades.sort(
        key=lambda x: x.get("entry_time", ""),
        reverse=True
    )

    st.markdown("""
    <div class="topbar">
      <div class="brand">📊 QUANTPULSE HA PRO</div>
      <div class="sub">TOP 100 NSE | MULTI STRATEGY SCANNER</div>
    </div>
    """, unsafe_allow_html=True)

    if vault.get("error"):
        st.warning("Data error: " + vault["error"])

    st.caption(
        f"Week: {vault['week_id']} | "
        f"Last scan: {vault['last_scan']} | "
        f"Auto refresh: 60 seconds"
    )

    # INDEX OVERVIEW
    st.subheader("🇮🇳 Market Overview")

    indices = st.session_state.get("index_prices", {})

    cols = st.columns(3)

    for i, name in enumerate(INDICES):
        value = indices.get(name)
        cols[i].metric(
            name,
            f"₹{value:,.2f}" if value is not None else "Unavailable"
        )

    # PERFORMANCE
    active = [t for t in trades if t["status"] == "OPEN"]
    wins = [t for t in trades if t["status"] == "TARGET HIT"]
    losses = [t for t in trades if t["status"] == "SL HIT"]
    exits = [t for t in trades if t["status"] == "COLOR EXIT"]

    a, b, c, d = st.columns(4)
    a.metric("ACTIVE", len(active))
    b.metric("TARGET HIT", len(wins))
    c.metric("SL HIT", len(losses))
    d.metric("COLOR EXIT", len(exits))

    total = len(wins) + len(losses)
    accuracy = round(100 * len(wins) / total, 1) if total else 0

    st.metric("Recorded Target Win Rate", f"{accuracy}%")

    # NAVIGATION
    sections = st.tabs([
        "🔥 LIVE SIGNALS",
        "📒 WEEKLY HISTORY",
        "⚡ MOMENTUM",
        "🚀 ORB",
        "🌙 BTST",
        "📈 52 WEEK HIGH/LOW"
    ])

    # LIVE SIGNALS
    with sections[0]:

        timeframe = st.selectbox(
            "Timeframe",
            ["ALL"] + [f"{x}m" for x in TIMEFRAMES],
            key="live_tf"
        )

        buys = [
            t for t in active
            if t["side"] == "BUY"
            and (timeframe == "ALL" or t["tf"] == timeframe)
        ]

        sells = [
            t for t in active
            if t["side"] == "SELL"
            and (timeframe == "ALL" or t["tf"] == timeframe)
        ]

        bt, stt = st.tabs([
            f"🟢 BUY ({len(buys)})",
            f"🔴 SELL ({len(sells)})"
        ])

        with bt:
            if buys:
                for t in buys:
                    trade_card(t)
            else:
                st.info("No confirmed BUY signal.")

        with stt:
            if sells:
                for t in sells:
                    trade_card(t)
            else:
                st.info("No confirmed SELL signal.")

    # HISTORY
    with sections[1]:

        closed = [
            t for t in trades
            if t["status"] != "OPEN"
        ]

        hb, hs = st.tabs(["BUY HISTORY", "SELL HISTORY"])

        with hb:
            for t in closed:
                if t["side"] == "BUY":
                    trade_card(t)

        with hs:
            for t in closed:
                if t["side"] == "SELL":
                    trade_card(t)

        if not closed:
            st.info("No completed trades this week.")

    # MOMENTUM
    with sections[2]:

        momentum = st.session_state.get("momentum_results", {})

        for minutes, label in [(60, "1 HOUR"), (240, "4 HOUR")]:

            st.markdown(f"### {label}")

            results = [
                (name, result)
                for name, result in momentum.items()
                if name.endswith(f"_{minutes}")
            ]

            if not results:
                st.info("No confirmed momentum.")
            else:
                for name, result in results:
                    st.write(
                        f"**{name.rsplit('_',1)[0]}** | "
                        f"{result['side']} | "
                        f"Entry ₹{result['entry']}"
                    )

    # ORB
    with sections[3]:

        orb = st.session_state.get("orb_results", {})

        if not orb:
            st.info("No opening range breakout detected.")

        for name, result in orb.items():
            st.write(
                f"**{name}** | {result['side']} | "
                f"Entry ₹{result['entry']} | "
                f"SL ₹{result['sl']}"
            )

    # BTST
    with sections[4]:

        daily = st.session_state.get("daily_results", {})

        btst = [
            (name, result)
            for name, result in daily.items()
            if result["side"] == "BUY"
        ]

        if not btst:
            st.info("No daily bullish momentum candidates.")

        for name, result in btst:
            st.write(
                f"**{name}** | ₹{result['price']} | "
                f"Daily bullish trend"
            )

        st.caption(
            "BTST candidates are watchlist ideas, not guaranteed overnight trades."
        )

    # 52 WEEK
    with sections[5]:

        daily = st.session_state.get("daily_results", {})

        rows = []

        for name, result in daily.items():
            rows.append({
                "Stock": name,
                "Price": result["price"],
                "52W High": result["high52"],
                "52W Low": result["low52"],
                "Daily Trend": result["side"]
            })

        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("52-week data unavailable.")

    st.divider()

    if st.button("🔄 FORCE SCAN NOW", use_container_width=True):
        st.cache_data.clear()
        run_scan()
        st.rerun()


# =========================================================
# APPLICATION START
# =========================================================

dashboard()
