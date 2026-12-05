import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz

st.set_page_config(page_title="F&O + CoinDCX INR Scanner", layout="wide")

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #f0f6fc;
}
.tf-header {
    background-color: #1c2128;
    border: 1px solid #30363d;
    border-left: 5px solid #58a6ff;
    border-radius: 8px;
    padding: 10px 14px;
    margin-top: 18px;
    margin-bottom: 10px;
    font-size: 1rem;
    font-weight: 700;
    color: #ffffff;
}
.trade-box {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 15px;
    margin-bottom: 12px;
}
.trade-box-buy {
    border-left: 5px solid #2ea043;
}
.trade-box-sell {
    border-left: 5px solid #f85149;
}
.tf-banner {
    background-color: #0d1117;
    border: 1px solid #21262d;
    color: #79c0ff;
    font-size: 0.84rem;
    font-weight: 700;
    padding: 6px 10px;
    border-radius: 6px;
    margin-bottom: 10px;
}
.box-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
}
.asset-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #ffffff;
}
.live-price {
    font-size: 1.05rem;
    font-weight: 700;
    color: #e6edf3;
}
.pill-buy {
    display: inline-block;
    background-color: #1f6feb;
    color: #ffffff;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.84rem;
    font-weight: 700;
}
.pill-sell {
    display: inline-block;
    background-color: #da3633;
    color: #ffffff;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.84rem;
    font-weight: 700;
}
.status-green {
    display: inline-block;
    background-color: #1b4721;
    color: #3fb950;
    border: 1px solid #2ea043;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.82rem;
    font-weight: 700;
}
.status-red {
    display: inline-block;
    background-color: #491618;
    color: #ff7b72;
    border: 1px solid #f85149;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.82rem;
    font-weight: 700;
}
.status-live {
    display: inline-block;
    background-color: #13233a;
    color: #58a6ff;
    border: 1px solid #1f6feb;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.82rem;
    font-weight: 700;
}
.levels-grid {
    background-color: #0d1117;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 10px 12px;
    margin: 8px 0;
    font-size: 0.9rem;
    line-height: 1.65;
}
.meta-line {
    font-size: 0.8rem;
    color: #8b949e;
    line-height: 1.5;
    margin-bottom: 8px;
}
.why-box {
    background-color: #11161d;
    border-left: 3px solid #d29922;
    padding: 8px 12px;
    border-radius: 6px;
    font-size: 0.85rem;
    color: #e6edf3;
    line-height: 1.45;
}
.no-trade-line {
    color: #8b949e;
    font-size: 0.88rem;
    padding: 8px 4px 14px 4px;
}
</style>
""", unsafe_allow_html=True)

FNO_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "step": 50},
    "BANK NIFTY": {"symbol": "^NSEBANK", "step": 100},
    "SENSEX": {"symbol": "^BSESN", "step": 100},
}

CRYPTO_COINS = {
    "BITCOIN (BTCINR)": {"symbol": "BTC-USD", "role": "Market Leader"},
    "ETHEREUM (ETHINR)": {"symbol": "ETH-USD", "role": "Smart Contracts & L2"},
    "SOLANA (SOLINR)": {"symbol": "SOL-USD", "role": "High-Speed Ecosystem"},
    "BNB (BNBINR)": {"symbol": "BNB-USD", "role": "Exchange Utility"},
    "XRP (XRPINR)": {"symbol": "XRP-USD", "role": "Payments & Liquidity"},
    "CHAINLINK (LINKINR)": {"symbol": "LINK-USD", "role": "Oracle & Tokenization"},
}

# Vertical scroll order: 1m -> 5m -> 15m -> 30m -> 1d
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
        reasons = []

        if price > ema50 and ema50 > ema100:
            bull_pts += 2
            reasons.append("50 EMA > 100 EMA & Price upar (Bullish)")
        elif price < ema50 and ema50 < ema100:
            bear_pts += 2
            reasons.append("50 EMA < 100 EMA & Price niche (Bearish)")
        elif price > ema50:
            bull_pts += 1
            reasons.append("Price 50 EMA ke upar")
        elif price < ema50:
            bear_pts += 1
            reasons.append("Price 50 EMA ke niche")

        if price > res:
            bull_pts += 2
            reasons.append(f"Resistance Breakout (₹{res:,.2f})")
        elif price < sup:
            bear_pts += 2
            reasons.append(f"Support Breakdown (₹{sup:,.2f})")

        tol = atr * 0.55
        if abs(price - fib_618) <= tol or abs(price - fib_500) <= tol or abs(price - fib_382) <= tol:
            if price >= float(prev["Close"]):
                bull_pts += 2
                reasons.append(f"Fibonacci Bounce (₹{fib_500:,.2f} / ₹{fib_618:,.2f})")
            else:
                bear_pts += 2
                reasons.append(f"Fibonacci Rejection (₹{fib_500:,.2f} / ₹{fib_618:,.2f})")

        if h_52w > 0 and (h_52w - price) / h_52w <= 0.006:
            bear_pts += 1
            reasons.append(f"Top High (₹{h_52w:,.2f}) ke paas Rejection risk")
        elif l_52w > 0 and (price - l_52w) / l_52w <= 0.006:
            bull_pts += 1
            reasons.append(f"Bottom Low (₹{l_52w:,.2f}) ke paas Bounce support")

        if 55 <= rsi <= 78:
            bull_pts += 1
            reasons.append(f"RSI {rsi:.1f} Up-Momentum")
        elif 22 <= rsi <= 45:
            bear_pts += 1
            reasons.append(f"RSI {rsi:.1f} Down-Pressure")

        direction = None
        if bull_pts >= 4 and bull_pts > bear_pts:
            direction = "BUY"
        elif bear_pts >= 4 and bear_pts > bull_pts:
            direction = "SELL"

        if direction is None:
            return None

        if direction == "BUY":
            tag = "BUY / PURCHASE (COINDCX)" if is_crypto else f"BUY ({int(round(price / step) * step)} CE)"
            sl = round(min(ema50, price - 1.5 * atr), 2)
            risk = max(price - sl, atr)
            t1 = round(price + 1.5 * risk, 2)
            t2 = round(price + 2.5 * risk, 2)
            t3 = round(price + 3.5 * risk, 2)

            if price >= t3:
                hit_state = ("T3 HIT", "green")
            elif price >= t2:
                hit_state = ("T2 HIT", "green")
            elif price >= t1:
                hit_state = ("T1 HIT", "green")
            elif price <= sl:
                hit_state = ("SL HIT", "red")
            else:
                hit_state = ("ACTIVE", "live")
        else:
            tag = "SELL / BOOK PROFIT ALERT" if is_crypto else f"SELL ({int(round(price / step) * step)} PE)"
            sl = round(max(ema50, price + 1.5 * atr), 2)
            risk = max(sl - price, atr)
            t1 = round(price - 1.5 * risk, 2)
            t2 = round(price - 2.5 * risk, 2)
            t3 = round(price - 3.5 * risk, 2)

            if price <= t3:
                hit_state = ("T3 HIT", "green")
            elif price <= t2:
                hit_state = ("T2 HIT", "green")
            elif price <= t1:
                hit_state = ("T1 HIT", "green")
            elif price >= sl:
                hit_state = ("SL HIT", "red")
            else:
                hit_state = ("ACTIVE", "live")

        return {
            "direction": direction,
            "tag": tag,
            "price": round(price, 2),
            "entry": round(price, 2),
            "sl": sl,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "status_text": hit_state[0],
            "status_color": hit_state[1],
            "sup": round(sup, 2),
            "res": round(res, 2),
            "ema50": round(ema50, 2),
            "ema100": round(ema100, 2),
            "fib_500": round(fib_500, 2),
            "fib_618": round(fib_618, 2),
            "h_52w": round(h_52w, 2),
            "l_52w": round(l_52w, 2),
            "reasons": reasons,
        }
    except Exception:
        return None

def render_trade_box(title, tf_label, data, crypto_extra=""):
    d_class = "trade-box-buy" if data["direction"] == "BUY" else "trade-box-sell"
    pill_class = "pill-buy" if data["direction"] == "BUY" else "pill-sell"
    st_class = f"status-{data['status_color']}"
    reasons_joined = " • ".join(data["reasons"])

    html = (
        f'<div class="trade-box {d_class}">'
        f'<div class="tf-banner">Timeframe: {tf_label} — Aapko yeh trade mila hai</div>'
        f'<div class="box-top"><span class="asset-title">{title}</span><span class="live-price">₹{data["price"]:,.2f}</span></div>'
        f'<div class="box-top"><span class="{pill_class}">{data["tag"]}</span><span class="{st_class}">{data["status_text"]}</span></div>'
        f'<div class="levels-grid">'
        f'<b>Entry:</b> ₹{data["entry"]:,.2f} &nbsp;|&nbsp; <b style="color:#ff7b72;">Stop-Loss (SL):</b> ₹{data["sl"]:,.2f}<br>'
        f'<b style="color:#3fb950;">Target 1:</b> ₹{data["t1"]:,.2f} &nbsp;|&nbsp; '
        f'<b style="color:#3fb950;">Target 2:</b> ₹{data["t2"]:,.2f} &nbsp;|&nbsp; '
        f'<b style="color:#3fb950;">Target 3:</b> ₹{data["t3"]:,.2f}'
        f'{crypto_extra}'
        f'</div>'
        f'<div class="meta-line">'
        f'<b>Support / Resistance:</b> ₹{data["sup"]:,.2f} / ₹{data["res"]:,.2f} &nbsp;|&nbsp; '
        f'<b>EMA 50 / 100:</b> ₹{data["ema50"]:,.2f} / ₹{data["ema100"]:,.2f}<br>'
        f'<b>Fib 0.5 / 0.618:</b> ₹{data["fib_500"]:,.2f} / ₹{data["fib_618"]:,.2f} &nbsp;|&nbsp; '
        f'<b>High / Low:</b> ₹{data["h_52w"]:,.2f} / ₹{data["l_52w"]:,.2f}'
        f'</div>'
        f'<div class="why-box"><b>Reason:</b> {reasons_joined}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

ist = pytz.timezone("Asia/Kolkata")
st.title("F&O + CoinDCX Crypto (₹ INR) Trade Scanner")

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
def render_scanner():
    now_str = datetime.now(ist).strftime("%d %b %Y | %I:%M:%S %p IST")
    usd_inr = get_usd_inr()
    st.caption(f"Last Check: {now_str} | USD/INR Rate: ₹{usd_inr:.2f} | Vertical Scroll: 1m → 5m → 15m → 30m → 1d")

    tab_fno, tab_crypto = st.tabs([
        "1️⃣ F&O Indices (Nifty • Bank Nifty • Sensex)",
        "2️⃣ Crypto Market — CoinDCX (₹ INR)"
    ])

    # --- TAB 1: F&O VERTICAL SCROLL (1m -> 5m -> 15m -> 30m -> 1d) ---
    with tab_fno:
        for tf_code, tf_label, period, interval, lookback in TIMEFRAMES:
            st.markdown(f'<div class="tf-header">{tf_label} Timeframe ({tf_code.upper()})</div>', unsafe_allow_html=True)
            found = []
            for name, info in FNO_INDICES.items():
                item = scan_market(info["symbol"], period, interval, lookback, is_crypto=False, step=info["step"], mult=1.0)
                if item:
                    found.append((name, item))
            if found:
                cols = st.columns(min(3, len(found)))
                for idx, (name, item) in enumerate(found):
                    with cols[idx % len(cols)]:
                        render_trade_box(name, tf_label, item)
            else:
                st.markdown(
                    f'<div class="no-trade-line">{tf_label}: Abhi F&O mein koi confirmed trade setup nahi bana hai.</div>',
                    unsafe_allow_html=True,
                )

    # --- TAB 2: CRYPTO MARKET IN INR (COINDCX) VERTICAL SCROLL (1m -> 5m -> 15m -> 30m -> 1d) ---
    with tab_crypto:
        for tf_code, tf_label, period, interval, lookback in TIMEFRAMES:
            st.markdown(f'<div class="tf-header">{tf_label} Timeframe ({tf_code.upper()}) — CoinDCX ₹</div>', unsafe_allow_html=True)
            c_found = []
            for cname, cinfo in CRYPTO_COINS.items():
                c_item = scan_market(cinfo["symbol"], period, interval, lookback, is_crypto=True, mult=usd_inr)
                if c_item:
                    qty = min_inr / c_item["price"] if c_item["price"] > 0 else 0.0
                    extra = (
                        f'<br><b>CoinDCX ₹{min_inr} Qty:</b> ~{qty:.6f} units &nbsp;|&nbsp; '
                        f'<b>Focus:</b> {cinfo["role"]}'
                    )
                    c_found.append((cname, c_item, extra))
            if c_found:
                cols = st.columns(min(3, len(c_found)))
                for idx, (cname, c_item, extra) in enumerate(c_found):
                    with cols[idx % len(cols)]:
                        render_trade_box(cname, tf_label, c_item, crypto_extra=extra)
            else:
                st.markdown(
                    f'<div class="no-trade-line">{tf_label}: Abhi CoinDCX coins mein koi confirmed trade setup nahi bana hai.</div>',
                    unsafe_allow_html=True,
                )

render_scanner()
