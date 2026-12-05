import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz

st.set_page_config(page_title="F&O + CoinDCX Compact Scanner", layout="wide")

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #f0f6fc;
}
.tf-bar {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-left: 4px solid #58a6ff;
    border-radius: 6px;
    padding: 7px 12px;
    margin: 14px 0 8px 0;
    font-size: 0.95rem;
    font-weight: 700;
    color: #ffffff;
}
.tbox {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 11px 13px;
    margin-bottom: 10px;
}
.tbox-buy {
    border-left: 4px solid #2ea043;
}
.tbox-sell {
    border-left: 4px solid #f85149;
}
.row-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    margin-bottom: 5px;
}
.t-name {
    font-size: 0.96rem;
    font-weight: 700;
    color: #ffffff;
}
.t-price {
    font-size: 0.96rem;
    font-weight: 700;
    color: #e6edf3;
}
.t-tf {
    font-size: 0.78rem;
    color: #8b949e;
    margin-bottom: 6px;
    font-weight: 600;
}
.badge-buy {
    background-color: #1f6feb;
    color: #ffffff;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.78rem;
    font-weight: 700;
}
.badge-sell {
    background-color: #da3633;
    color: #ffffff;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.78rem;
    font-weight: 700;
}
.hit-green {
    background-color: #194d22;
    color: #3fb950;
    border: 1px solid #2ea043;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.78rem;
    font-weight: 700;
}
.hit-red {
    background-color: #52171a;
    color: #ff7b72;
    border: 1px solid #f85149;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.78rem;
    font-weight: 700;
}
.hit-live {
    background-color: #13233a;
    color: #58a6ff;
    border: 1px solid #1f6feb;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.78rem;
    font-weight: 700;
}
.grid-line {
    font-size: 0.84rem;
    line-height: 1.5;
    color: #e6edf3;
    margin-top: 4px;
}
.lvl-green {
    color: #3fb950;
    font-weight: 700;
}
.lvl-red {
    color: #ff7b72;
    font-weight: 700;
}
.empty-txt {
    color: #7d8590;
    font-size: 0.83rem;
    padding: 2px 2px 10px 2px;
}
</style>
""", unsafe_allow_html=True)

FNO_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "step": 50},
    "BANK NIFTY": {"symbol": "^NSEBANK", "step": 100},
    "SENSEX": {"symbol": "^BSESN", "step": 100},
}

CRYPTO_COINS = {
    "BITCOIN (BTCINR)": {"symbol": "BTC-USD"},
    "ETHEREUM (ETHINR)": {"symbol": "ETH-USD"},
    "SOLANA (SOLINR)": {"symbol": "SOL-USD"},
    "BNB (BNBINR)": {"symbol": "BNB-USD"},
    "XRP (XRPINR)": {"symbol": "XRP-USD"},
    "CHAINLINK (LINKINR)": {"symbol": "LINK-USD"},
}

TIMEFRAMES = [
    ("1m", "1 Minute", "1d", "1m", 30),
    ("5m", "5 Minute", "5d", "5m", 40),
    ("15m", "15 Minute", "1mo", "15m", 50),
    ("30m", "30 Minute", "1mo", "30m", 50),
    ("1d", "1 Day", "1y", "1d", 60),
]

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
            tag = "BUY (COINDCX)" if is_crypto else f"BUY {int(round(price / step) * step)} CE"
            sl = round(min(ema50, price - 1.5 * atr), 2)
            risk = max(price - sl, atr)
            t1 = round(price + 1.5 * risk, 2)
            t2 = round(price + 2.5 * risk, 2)
            t3 = round(price + 3.5 * risk, 2)

            if price >= t3:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T3 HIT", "green", True, True, True, False
            elif price >= t2:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T2 HIT", "green", True, True, False, False
            elif price >= t1:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T1 HIT", "green", True, False, False, False
            elif price <= sl:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "SL HIT", "red", False, False, False, True
            else:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "ACTIVE", "live", False, False, False, False
        else:
            tag = "SELL (COINDCX)" if is_crypto else f"SELL {int(round(price / step) * step)} PE"
            sl = round(max(ema50, price + 1.5 * atr), 2)
            risk = max(sl - price, atr)
            t1 = round(price - 1.5 * risk, 2)
            t2 = round(price - 2.5 * risk, 2)
            t3 = round(price - 3.5 * risk, 2)

            if price <= t3:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T3 HIT", "green", True, True, True, False
            elif price <= t2:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T2 HIT", "green", True, True, False, False
            elif price <= t1:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "T1 HIT", "green", True, False, False, False
            elif price >= sl:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "SL HIT", "red", False, False, False, True
            else:
                status, color, t1_hit, t2_hit, t3_hit, sl_hit = "ACTIVE", "live", False, False, False, False

        return {
            "direction": direction,
            "tag": tag,
            "price": round(price, 2),
            "entry": round(price, 2),
            "sl": sl,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "status": status,
            "color": color,
            "t1_hit": t1_hit,
            "t2_hit": t2_hit,
            "t3_hit": t3_hit,
            "sl_hit": sl_hit,
            "sup": round(sup, 2),
            "res": round(res, 2),
        }
    except Exception:
        return None

def render_compact_box(title, tf_label, d, extra_line=""):
    box_cls = "tbox-buy" if d["direction"] == "BUY" else "tbox-sell"
    pill_cls = "badge-buy" if d["direction"] == "BUY" else "badge-sell"
    st_cls = f"hit-{d['color']}"

    sl_cls = "lvl-red" if d["sl_hit"] else ""
    t1_cls = "lvl-green" if d["t1_hit"] else ""
    t2_cls = "lvl-green" if d["t2_hit"] else ""
    t3_cls = "lvl-green" if d["t3_hit"] else ""

    html = (
        f'<div class="tbox {box_cls}">'
        f'<div class="row-top"><span class="t-name">{title}</span><span class="t-price">₹{d["price"]:,.2f}</span></div>'
        f'<div class="t-tf">{tf_label} — Trade Mila</div>'
        f'<div class="row-top"><span class="{pill_cls}">{d["tag"]}</span><span class="{st_cls}">{d["status"]}</span></div>'
        f'<div class="grid-line">'
        f'<b>Entry:</b> ₹{d["entry"]:,.2f} &nbsp;|&nbsp; <span class="{sl_cls}"><b>SL:</b> ₹{d["sl"]:,.2f}</span><br>'
        f'<span class="{t1_cls}"><b>T1:</b> ₹{d["t1"]:,.2f}</span> &nbsp;|&nbsp; '
        f'<span class="{t2_cls}"><b>T2:</b> ₹{d["t2"]:,.2f}</span> &nbsp;|&nbsp; '
        f'<span class="{t3_cls}"><b>T3:</b> ₹{d["t3"]:,.2f}</span>'
        f'{extra_line}'
        f'</div>'
        f'<div class="grid-line" style="color:#8b949e; font-size:0.79rem;"><b>S/R:</b> ₹{d["sup"]:,.2f} / ₹{d["res"]:,.2f}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

ist = pytz.timezone("Asia/Kolkata")
st.title("F&O + CoinDCX (₹) Trade Boxes")

c1, c2, c3 = st.columns([1, 1, 2])
with c1:
    auto_refresh = st.checkbox("Auto-Refresh (45s)", value=True)
with c2:
    if st.button("Refresh Now"):
        st.cache_data.clear()
        st.rerun()
with c3:
    min_inr = st.number_input("CoinDCX Min Budget (₹)", min_value=100, max_value=100000, value=100, step=50)

@st.fragment(run_every=45 if auto_refresh else None)
def run_dashboard():
    now_str = datetime.now(ist).strftime("%d %b %Y | %I:%M:%S %p IST")
    usd_inr = get_usd_inr()
    st.caption(f"{now_str} | USD/INR: ₹{usd_inr:.2f} | Scroll: 1m → 5m → 15m → 30m → 1d")

    tab_fno, tab_crypto = st.tabs([
        "F&O (Nifty • Bank Nifty • Sensex)",
        "Crypto — CoinDCX (₹)"
    ])

    with tab_fno:
        for tf_code, tf_label, period, interval, lookback in TIMEFRAMES:
            st.markdown(f'<div class="tf-bar">{tf_label} ({tf_code.upper()})</div>', unsafe_allow_html=True)
            items = []
            for name, info in FNO_INDICES.items():
                d = scan_market(info["symbol"], period, interval, lookback, is_crypto=False, step=info["step"], mult=1.0)
                if d:
                    items.append((name, d))
            if items:
                cols = st.columns(min(3, len(items)))
                for idx, (name, d) in enumerate(items):
                    with cols[idx % len(cols)]:
                        render_compact_box(name, tf_label, d)
            else:
                st.markdown(f'<div class="empty-txt">{tf_label}: Koi trade setup nahi.</div>', unsafe_allow_html=True)

    with tab_crypto:
        for tf_code, tf_label, period, interval, lookback in TIMEFRAMES:
            st.markdown(f'<div class="tf-bar">{tf_label} ({tf_code.upper()}) — CoinDCX ₹</div>', unsafe_allow_html=True)
            c_items = []
            for cname, cinfo in CRYPTO_COINS.items():
                d = scan_market(cinfo["symbol"], period, interval, lookback, is_crypto=True, mult=usd_inr)
                if d:
                    qty = min_inr / d["price"] if d["price"] > 0 else 0.0
                    extra = f"<br><b>₹{min_inr} Qty:</b> ~{qty:.6f}"
                    c_items.append((cname, d, extra))
            if c_items:
                cols = st.columns(min(3, len(c_items)))
                for idx, (cname, d, extra) in enumerate(c_items):
                    with cols[idx % len(cols)]:
                        render_compact_box(cname, tf_label, d, extra_line=extra)
            else:
                st.markdown(f'<div class="empty-txt">{tf_label}: Koi trade setup nahi.</div>', unsafe_allow_html=True)

run_dashboard()
