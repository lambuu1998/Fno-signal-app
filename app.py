import json
import os
from datetime import datetime
import numpy as np
import pandas as pd
import pytz
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="F&O + CoinDCX Trade Log", layout="wide")

LOG_FILE = "recorded_trades.json"

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #f0f6fc;
}
.sec-head {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-left: 4px solid #58a6ff;
    border-radius: 6px;
    padding: 7px 12px;
    margin: 14px 0 8px 0;
    font-size: 0.95rem;
    font-weight: 700;
}
.slim-row {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 7px;
    padding: 8px 11px;
    margin-bottom: 6px;
    font-size: 0.84rem;
    line-height: 1.4;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.slim-buy {
    border-left: 4px solid #2ea043;
}
.slim-sell {
    border-left: 4px solid #f85149;
}
.slim-hit-green {
    background-color: #132a18;
    border-color: #2ea043;
    border-left: 4px solid #3fb950;
}
.slim-hit-red {
    background-color: #2d1215;
    border-color: #f85149;
    border-left: 4px solid #ff7b72;
}
.tag-buy {
    background-color: #1f6feb;
    color: #fff;
    padding: 2px 7px;
    border-radius: 4px;
    font-weight: 700;
    font-size: 0.76rem;
}
.tag-sell {
    background-color: #da3633;
    color: #fff;
    padding: 2px 7px;
    border-radius: 4px;
    font-weight: 700;
    font-size: 0.76rem;
}
.st-green {
    background-color: #194d22;
    color: #3fb950;
    border: 1px solid #2ea043;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 700;
    font-size: 0.76rem;
}
.st-red {
    background-color: #52171a;
    color: #ff7b72;
    border: 1px solid #f85149;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 700;
    font-size: 0.76rem;
}
.st-live {
    background-color: #13233a;
    color: #58a6ff;
    border: 1px solid #1f6feb;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 700;
    font-size: 0.76rem;
}
.muted-note {
    color: #8b949e;
    font-size: 0.82rem;
    margin: 4px 0 10px 2px;
}
</style>
""", unsafe_allow_html=True)

FNO_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "step": 50},
    "BANK NIFTY": {"symbol": "^NSEBANK", "step": 100},
    "SENSEX": {"symbol": "^BSESN", "step": 100},
}

CRYPTO_COINS = {
    "BTCINR": {"symbol": "BTC-USD"},
    "ETHINR": {"symbol": "ETH-USD"},
    "SOLINR": {"symbol": "SOL-USD"},
    "BNBINR": {"symbol": "BNB-USD"},
    "XRPINR": {"symbol": "XRP-USD"},
    "LINKINR": {"symbol": "LINK-USD"},
}

TIMEFRAMES = [
    ("1m", "1M", "1d", "1m", 30),
    ("5m", "5M", "5d", "5m", 40),
    ("15m", "15M", "1mo", "15m", 50),
    ("30m", "30M", "1mo", "30m", 50),
    ("1d", "1D", "1y", "1d", 60),
]


def load_saved_trades():
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
    return []


def save_trades_to_disk(trades):
    try:
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(trades, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


if "trade_book" not in st.session_state:
    st.session_state.trade_book = load_saved_trades()


@st.cache_data(ttl=45)
def get_usd_inr():
    try:
        fx = yf.download("USDINR=X", period="5d", interval="1d", progress=False)
        if fx is not None and not fx.empty:
            if isinstance(fx.columns, pd.MultiIndex):
                fx.columns = fx.columns.get_level_values(0)
            val = float(fx["Close"].iloc[-1])
            if val > 50:
                return val
    except Exception:
        pass
    return 85.0


@st.cache_data(ttl=45)
def get_52w_extremes(symbol, mult=1.0):
    try:
        d1y = yf.download(symbol, period="1y", interval="1d", progress=False)
        if d1y is not None and not d1y.empty:
            if isinstance(d1y.columns, pd.MultiIndex):
                d1y.columns = d1y.columns.get_level_values(0)
            return float(d1y["High"].max()) * mult, float(d1y["Low"].min()) * mult
    except Exception:
        pass
    return None, None


@st.cache_data(ttl=45)
def get_latest_price(symbol, mult=1.0):
    try:
        df = yf.download(symbol, period="1d", interval="1m", progress=False)
        if df is None or df.empty:
            df = yf.download(symbol, period="5d", interval="15m", progress=False)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return round(float(df["Close"].iloc[-1]) * mult, 2)
    except Exception:
        pass
    return None


@st.cache_data(ttl=45)
def scan_market(symbol, period, interval, lookback, is_crypto=False, step=50, mult=1.0):
    try:
        df = yf.download(symbol, period=period, interval=interval, progress=False)
        if df is None or len(df) < 105:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.copy()
        for col in ["Open", "High", "Low", "Close"]:
            df[col] = df[col].astype(float) * mult

        df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()
        df["EMA100"] = df["Close"].ewm(span=100, adjust=False).mean()

        delta = df["Close"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        df["RSI"] = 100 - (100 / (1 + rs))

        tr = pd.concat([
            df["High"] - df["Low"],
            (df["High"] - df["Close"].shift()).abs(),
            (df["Low"] - df["Close"].shift()).abs(),
        ], axis=1).max(axis=1)
        df["ATR"] = tr.rolling(14).mean()

        df["Res"] = df["High"].rolling(lookback).max().shift(1)
        df["Sup"] = df["Low"].rolling(lookback).min().shift(1)

        curr = df.iloc[-1]
        prev = df.iloc[-2]

        price = float(curr["Close"])
        ema50 = float(curr["EMA50"])
        ema100 = float(curr["EMA100"])
        rsi = float(curr["RSI"]) if not np.isnan(curr["RSI"]) else 50.0
        atr = float(curr["ATR"]) if not np.isnan(curr["ATR"]) and curr["ATR"] > 0 else price * 0.0025
        res = float(curr["Res"]) if not np.isnan(curr["Res"]) else price * 1.01
        sup = float(curr["Sup"]) if not np.isnan(curr["Sup"]) else price * 0.99

        win = df.tail(60)
        sw_high = float(win["High"].max())
        sw_low = float(win["Low"].min())
        rng = max(sw_high - sw_low, atr)

        fib_382 = sw_high - 0.382 * rng
        fib_500 = sw_high - 0.500 * rng
        fib_618 = sw_high - 0.618 * rng

        h_52w, l_52w = get_52w_extremes(symbol, mult=mult)
        if h_52w is None:
            h_52w = sw_high
        if l_52w is None:
            l_52w = sw_low

        bull_pts = 0
        bear_pts = 0

        if price > ema50 and ema50 > ema100:
            bull_pts += 2
        elif price < ema50 and ema50 < ema100:
            bear_pts += 2
        elif price > ema50:
            bull_pts += 1
        elif price < ema50:
            bear_pts += 1

        if price > res:
            bull_pts += 2
        elif price < sup:
            bear_pts += 2

        tol = atr * 0.55
        if abs(price - fib_618) <= tol or abs(price - fib_500) <= tol or abs(price - fib_382) <= tol:
            if price >= float(prev["Close"]):
                bull_pts += 2
            else:
                bear_pts += 2

        if h_52w > 0 and (h_52w - price) / h_52w <= 0.006:
            bear_pts += 1
        elif l_52w > 0 and (price - l_52w) / l_52w <= 0.006:
            bull_pts += 1

        if 55 <= rsi <= 78:
            bull_pts += 1
        elif 22 <= rsi <= 45:
            bear_pts += 1

        direction = None
        if bull_pts >= 4 and bull_pts > bear_pts:
            direction = "BUY"
        elif bear_pts >= 4 and bear_pts > bull_pts:
            direction = "SELL"

        if direction is None:
            return None

        if direction == "BUY":
            call_label = "BUY" if is_crypto else f"BUY {int(round(price / step) * step)} CE"
            sl = round(min(ema50, price - 1.5 * atr), 2)
            risk = max(price - sl, atr)
            t1 = round(price + 1.5 * risk, 2)
            t2 = round(price + 2.5 * risk, 2)
            t3 = round(price + 3.5 * risk, 2)
        else:
            call_label = "SELL" if is_crypto else f"SELL {int(round(price / step) * step)} PE"
            sl = round(max(ema50, price + 1.5 * atr), 2)
            risk = max(sl - price, atr)
            t1 = round(price - 1.5 * risk, 2)
            t2 = round(price - 2.5 * risk, 2)
            t3 = round(price - 3.5 * risk, 2)

        return {
            "direction": direction,
            "call_label": call_label,
            "entry": round(price, 2),
            "sl": sl,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "ltp": round(price, 2),
        }
    except Exception:
        return None


def evaluate_hit_status(trade, ltp):
    direction = trade["direction"]
    sl = float(trade["sl"])
    t1 = float(trade["t1"])
    t2 = float(trade["t2"])
    t3 = float(trade["t3"])
    cur_status = trade.get("status", "ACTIVE")

    # Once T3 or SL is hit, keep the final state locked in the record
    if cur_status in ("T3 HIT", "SL HIT"):
        return cur_status, ltp

    if direction == "BUY":
        if ltp >= t3:
            return "T3 HIT", ltp
        if ltp >= t2 or cur_status == "T2 HIT":
            return "T2 HIT", ltp
        if ltp >= t1 or cur_status == "T1 HIT":
            return "T1 HIT", ltp
        if ltp <= sl:
            return "SL HIT", ltp
        return "ACTIVE", ltp
    else:
        if ltp <= t3:
            return "T3 HIT", ltp
        if ltp <= t2 or cur_status == "T2 HIT":
            return "T2 HIT", ltp
        if ltp <= t1 or cur_status == "T1 HIT":
            return "T1 HIT", ltp
        if ltp >= sl:
            return "SL HIT", ltp
        return "ACTIVE", ltp


def sync_and_record_trades(usd_inr, ist_now_str):
    existing = st.session_state.trade_book
    by_id = {t["id"]: dict(t) for t in existing}

    # 1. Update LTP & Target/SL hit status of already recorded trades
    for tid, tr in by_id.items():
        mult = usd_inr if tr["market"] == "CRYPTO" else 1.0
        latest = get_latest_price(tr["symbol"], mult=mult)
        if latest is not None:
            new_st, upd_ltp = evaluate_hit_status(tr, latest)
            tr["ltp"] = upd_ltp
            tr["status"] = new_st
            tr["updated_at"] = ist_now_str

    # 2. Scan for new confirmed setups and append (never remove old ones)
    for tf_code, tf_short, period, interval, lookback in TIMEFRAMES:
        for name, info in FNO_INDICES.items():
            sig = scan_market(info["symbol"], period, interval, lookback, is_crypto=False, step=info["step"], mult=1.0)
            if sig:
                trade_id = f"FNO|{name}|{tf_code}|{sig['direction']}|{sig['entry']}"
                if trade_id not in by_id:
                    st_now, _ = evaluate_hit_status(sig, sig["ltp"])
                    by_id[trade_id] = {
                        "id": trade_id,
                        "market": "FNO",
                        "asset": name,
                        "symbol": info["symbol"],
                        "tf": tf_short,
                        "direction": sig["direction"],
                        "call_label": sig["call_label"],
                        "entry": sig["entry"],
                        "sl": sig["sl"],
                        "t1": sig["t1"],
                        "t2": sig["t2"],
                        "t3": sig["t3"],
                        "ltp": sig["ltp"],
                        "status": st_now,
                        "time": ist_now_str,
                        "updated_at": ist_now_str,
                    }

        for cname, cinfo in CRYPTO_COINS.items():
            sig = scan_market(cinfo["symbol"], period, interval, lookback, is_crypto=True, mult=usd_inr)
            if sig:
                trade_id = f"CRYPTO|{cname}|{tf_code}|{sig['direction']}|{sig['entry']}"
                if trade_id not in by_id:
                    st_now, _ = evaluate_hit_status(sig, sig["ltp"])
                    by_id[trade_id] = {
                        "id": trade_id,
                        "market": "CRYPTO",
                        "asset": cname,
                        "symbol": cinfo["symbol"],
                        "tf": tf_short,
                        "direction": sig["direction"],
                        "call_label": sig["call_label"],
                        "entry": sig["entry"],
                        "sl": sig["sl"],
                        "t1": sig["t1"],
                        "t2": sig["t2"],
                        "t3": sig["t3"],
                        "ltp": sig["ltp"],
                        "status": st_now,
                        "time": ist_now_str,
                        "updated_at": ist_now_str,
                    }

    updated_list = list(by_id.values())
    st.session_state.trade_book = updated_list
    save_trades_to_disk(updated_list)
    return updated_list


def render_slim_trade_line(tr, is_crypto=False, min_inr=100):
    dir_cls = "slim-buy" if tr["direction"] == "BUY" else "slim-sell"
    tag_cls = "tag-buy" if tr["direction"] == "BUY" else "tag-sell"

    if "HIT" in tr["status"] and tr["status"] != "SL HIT":
        row_extra = "slim-hit-green"
        st_cls = "st-green"
    elif tr["status"] == "SL HIT":
        row_extra = "slim-hit-red"
        st_cls = "st-red"
    else:
        row_extra = ""
        st_cls = "st-live"

    qty_part = ""
    if is_crypto and tr["entry"] > 0:
        qty = min_inr / float(tr["entry"])
        qty_part = f" &nbsp;|&nbsp; <b>₹{min_inr}:</b> {qty:.5f}"

    html = (
        f'<div class="slim-row {dir_cls} {row_extra}">'
        f'<div>'
        f'<b>[{tr["tf"]}]</b> <b>{tr["asset"]}</b> &nbsp;'
        f'<span class="{tag_cls}">{tr["call_label"]}</span> &nbsp;'
        f'<b>Ent:</b> ₹{tr["entry"]:,.2f} &nbsp;|&nbsp; '
        f'<b>SL:</b> ₹{tr["sl"]:,.2f} &nbsp;|&nbsp; '
        f'<b>T1:</b> ₹{tr["t1"]:,.2f} &nbsp;|&nbsp; '
        f'<b>T2:</b> ₹{tr["t2"]:,.2f} &nbsp;|&nbsp; '
        f'<b>T3:</b> ₹{tr["t3"]:,.2f} &nbsp;|&nbsp; '
        f'<b>LTP:</b> ₹{tr["ltp"]:,.2f}'
        f'{qty_part}'
        f'</div>'
        f'<div><span class="{st_cls}">{tr["status"]}</span></div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


ist = pytz.timezone("Asia/Kolkata")
st.title("Persistent Trade Record — F&O + CoinDCX (₹)")

c1, c2, c3 = st.columns([1, 1, 2])
with c1:
    if st.button("Refresh & Check Hit"):
        st.cache_data.clear()
        st.rerun()
with c2:
    if st.button("Clear Record"):
        st.session_state.trade_book = []
        if os.path.exists(LOG_FILE):
            os.remove(LOG_FILE)
        st.rerun()
with c3:
    min_inr = st.number_input("CoinDCX Min Budget (₹)", min_value=100, max_value=100000, value=100, step=50)

now_str = datetime.now(ist).strftime("%d %b %Y | %I:%M:%S %p IST")
usd_inr = get_usd_inr()
all_trades = sync_and_record_trades(usd_inr, now_str)

fno_list = [t for t in all_trades if t["market"] == "FNO"]
crypto_list = [t for t in all_trades if t["market"] == "CRYPTO"]

t_hit_count = sum(1 for t in all_trades if "T1 HIT" in t["status"] or "T2 HIT" in t["status"] or "T3 HIT" in t["status"])
sl_hit_count = sum(1 for t in all_trades if t["status"] == "SL HIT")

st.caption(
    f"{now_str} | USD/INR: ₹{usd_inr:.2f} | "
    f"Total Recorded: {len(all_trades)} | "
    f"Target Hit: {t_hit_count} | SL Hit: {sl_hit_count}"
)

tab1, tab2 = st.tabs(["F&O Record (Nifty • Bank Nifty • Sensex)", "Crypto Record — CoinDCX (₹)"])

with tab1:
    st.markdown('<div class="sec-head">F&O Recorded Trades (1M → 5M → 15M → 30M → 1D)</div>', unsafe_allow_html=True)
    if fno_list:
        for tr in reversed(fno_list):
            render_slim_trade_line(tr, is_crypto=False)
    else:
        st.markdown('<div class="muted-note">Abhi koi F&O setup trigger nahi hua hai. Jab aayega, yahan patli line mein lock ho jayega.</div>', unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="sec-head">CoinDCX Crypto Recorded Trades (1M → 5M → 15M → 30M → 1D)</div>', unsafe_allow_html=True)
    if crypto_list:
        for tr in reversed(crypto_list):
            render_slim_trade_line(tr, is_crypto=True, min_inr=min_inr)
    else:
        st.markdown('<div class="muted-note">Abhi koi Crypto setup trigger nahi hua hai. Jab aayega, yahan patli line mein lock ho jayega.</div>', unsafe_allow_html=True)
