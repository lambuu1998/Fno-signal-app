import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
import time

st.set_page_config(page_title="F&O & CoinDCX Trade Boxes", layout="wide")

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #f0f6fc;
}
.trade-box {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 14px;
}
.trade-box-buy {
    border-left: 5px solid #2ea043;
}
.trade-box-sell {
    border-left: 5px solid #f85149;
}
.box-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
}
.asset-title {
    font-size: 1.08rem;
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
    font-size: 0.85rem;
    font-weight: 700;
}
.pill-sell {
    display: inline-block;
    background-color: #da3633;
    color: #ffffff;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.85rem;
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
    margin: 10px 0;
    font-size: 0.92rem;
    line-height: 1.6;
}
.meta-line {
    font-size: 0.82rem;
    color: #8b949e;
    line-height: 1.5;
    margin-bottom: 8px;
}
.why-box {
    background-color: #11161d;
    border-left: 3px solid #d29922;
    padding: 8px 12px;
    border-radius: 6px;
    font-size: 0.86rem;
    color: #e6edf3;
    line-height: 1.45;
}
.empty-note {
    background-color: #161b22;
    border: 1px dashed #30363d;
    border-radius: 10px;
    padding: 14px;
    color: #8b949e;
    font-size: 0.92rem;
    margin-bottom: 12px;
}
</style>
""", unsafe_allow_html=True)

FNO_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "step": 50, "currency": "₹"},
    "BANK NIFTY": {"symbol": "^NSEBANK", "step": 100, "currency": "₹"},
    "SENSEX": {"symbol": "^BSESN", "step": 100, "currency": "₹"},
}

CRYPTO_COINS = {
    "BITCOIN (BTC/USD)": {"symbol": "BTC-USD", "pair": "BTCINR", "role": "Market Leader"},
    "ETHEREUM (ETH/USD)": {"symbol": "ETH-USD", "pair": "ETHINR", "role": "Smart Contracts & L2"},
    "SOLANA (SOL/USD)": {"symbol": "SOL-USD", "pair": "SOLINR", "role": "High-Speed Ecosystem"},
    "BNB (BNB/USD)": {"symbol": "BNB-USD", "pair": "BNBINR", "role": "Exchange Utility"},
    "XRP (XRP/USD)": {"symbol": "XRP-USD", "pair": "XRPINR", "role": "Payments & Liquidity"},
    "CHAINLINK (LINK/USD)": {"symbol": "LINK-USD", "pair": "LINKINR", "role": "Oracle & Tokenization"},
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
            return float(fx["Close"].iloc[-1])
    except Exception:
        pass
    return 85.0

@st.cache_data(ttl=45)
def get_52w_extremes(symbol):
    try:
        d1y = yf.download(symbol, period="1y", interval="1d", progress=False)
        if d1y is not None and not d1y.empty:
            if isinstance(d1y.columns, pd.MultiIndex):
                d1y.columns = d1y.columns.get_level_values(0)
            return float(d1y["High"].max()), float(d1y["Low"].min())
    except Exception:
        pass
    return None, None

@st.cache_data(ttl=45)
def scan_market(symbol, period, interval, lookback, is_crypto=False, step=50):
    try:
        df = yf.download(symbol, period=period, interval=interval, progress=False)
        if df is None or len(df) < 105:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.copy()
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

        h_52w, l_52w = get_52w_extremes(symbol)
        if h_52w is None:
            h_52w = sw_high
        if l_52w is None:
            l_52w = sw_low

        bull_pts = 0
        bear_pts = 0
        reasons = []

        # 1. 50 & 100 EMA Alignment
        if price > ema50 and ema50 > ema100:
            bull_pts += 2
            reasons.append("50 EMA > 100 EMA & Price upar (Bullish Trend)")
        elif price < ema50 and ema50 < ema100:
            bear_pts += 2
            reasons.append("50 EMA < 100 EMA & Price niche (Bearish Trend)")
        elif price > ema50:
            bull_pts += 1
            reasons.append("Price 50 EMA ke upar")
        elif price < ema50:
            bear_pts += 1
            reasons.append("Price 50 EMA ke niche")

        # 2. Support / Resistance Breakout or Breakdown
        if price > res:
            bull_pts += 2
            reasons.append(f"Resistance Breakout ({res:.2f})")
        elif price < sup:
            bear_pts += 2
            reasons.append(f"Support Breakdown ({sup:.2f})")

        # 3. Fibonacci Retracement Reaction
        tol = atr * 0.55
        if abs(price - fib_618) <= tol or abs(price - fib_500) <= tol or abs(price - fib_382) <= tol:
            if price >= float(prev["Close"]):
                bull_pts += 2
                reasons.append(f"Fibonacci Bounce ({fib_500:.2f} / {fib_618:.2f})")
            else:
                bear_pts += 2
                reasons.append(f"Fibonacci Rejection ({fib_500:.2f} / {fib_618:.2f})")

        # 4. 52W / Swing High-Low Rejection or Bounce
        if h_52w > 0 and (h_52w - price) / h_52w <= 0.006:
            bear_pts += 1
            reasons.append(f"Top High ({h_52w:.2f}) ke paas Rejection risk")
        elif l_52w > 0 and (price - l_52w) / l_52w <= 0.006:
            bull_pts += 1
            reasons.append(f"Bottom Low ({l_52w:.2f}) ke paas Bounce support")

        # 5. RSI Momentum Confirmation
        if 55 <= rsi <= 78:
            bull_pts += 1
            reasons.append(f"RSI {rsi:.1f} Up-Momentum")
        elif 22 <= rsi <= 45:
            bear_pts += 1
            reasons.append(f"RSI {rsi:.1f} Down-Pressure")

        # Only emit a trade when multiple criteria align (>= 4 points)
        direction = None
        if bull_pts >= 4 and bull_pts > bear_pts:
            direction = "BUY"
        elif bear_pts >= 4 and bear_pts > bull_pts:
            direction = "SELL"

        if direction is None:
            return None

        if direction == "BUY":
            tag = "BUY (LONG)" if is_crypto else f"BUY ({int(round(price / step) * step)} CE)"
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
            tag = "SELL (SHORT)" if is_crypto else f"SELL ({int(round(price / step) * step)} PE)"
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

def render_trade_box(title, currency, data, crypto_extra=""):
    d_class = "trade-box-buy" if data["direction"] == "BUY" else "trade-box-sell"
    pill_class = "pill-buy" if data["direction"] == "BUY" else "pill-sell"
    st_class = f"status-{data['status_color']}"
    reasons_joined = " • ".join(data["reasons"])

    # Single-line compact HTML without leading spaces so Streamlit never renders code blocks
    html = (
        f'<div class="trade-box {d_class}">'
        f'<div class="box-top"><span class="asset-title">{title}</span><span class="live-price">{currency}{data["price"]:,.2f}</span></div>'
        f'<div class="box-top"><span class="{pill_class}">{data["tag"]}</span><span class="{st_class}">{data["status_text"]}</span></div>'
        f'<div class="levels-grid">'
        f'<b>Entry:</b> {currency}{data["entry"]:,.2f} &nbsp;|&nbsp; <b style="color:#ff7b72;">SL:</b> {currency}{data["sl"]:,.2f}<br>'
        f'<b style="color:#3fb950;">Target 1:</b> {currency}{data["t1"]:,.2f} &nbsp;|&nbsp; <b style="color:#3fb950;">Target 2:</b> {currency}{data["t2"]:,.2f} &nbsp;|&nbsp; <b style="color:#3fb950;">Target 3:</b> {currency}{data["t3"]:,.2f}'
        f'{crypto_extra}'
        f'</div>'
        f'<div class="meta-line">'
        f'<b>S/R:</b> {currency}{data["sup"]:,.2f} / {currency}{data["res"]:,.2f} &nbsp;|&nbsp; '
        f'<b>EMA 50/100:</b> {currency}{data["ema50"]:,.2f} / {currency}{data["ema100"]:,.2f}<br>'
        f'<b>Fib 0.5/0.618:</b> {currency}{data["fib_500"]:,.2f} / {currency}{data["fib_618"]:,.2f} &nbsp;|&nbsp; '
        f'<b>High/Low:</b> {currency}{data["h_52w"]:,.2f} / {currency}{data["l_52w"]:,.2f}'
        f'</div>'
        f'<div class="why-box"><b>Reason:</b> {reasons_joined}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

ist = pytz.timezone("Asia/Kolkata")
st.title("Confirmed Trade Boxes — F&O & CoinDCX Crypto")

ctrl1, ctrl2, ctrl3 = st.columns([1, 1, 2])
with ctrl1:
    auto_refresh = st.checkbox("Auto-Refresh (45s)", value=True)
with ctrl2:
    if st.button("Refresh Now"):
        st.cache_data.clear()
        st.rerun()
with ctrl3:
    min_inr = st.number_input("CoinDCX Min Budget (₹)", min_value=100, max_value=100000, value=100, step=50)

@st.fragment(run_every=45 if auto_refresh else None)
def render_live_dashboard():
    now_str = datetime.now(ist).strftime("%d %b %Y | %I:%M:%S %p IST")
    usd_inr = get_usd_inr()
    st.caption(f"Last Check: {now_str} | USD/INR: ₹{usd_inr:.2f} | Sirf confirmed multi-rule setups dikhenge")

    tab_labels = [f"{tf[0].upper()} ({tf[1]})" for tf in TIMEFRAMES]
    tabs = st.tabs(tab_labels)

    for idx, (tf_code, tf_name, period, interval, lookback) in enumerate(TIMEFRAMES):
        with tabs[idx]:
            # --- 1. F&O INDICES ONLY ---
            st.subheader(f"F&O Indices ({tf_name})")
            fno_trades = []
            for name, info in FNO_INDICES.items():
                res_data = scan_market(info["symbol"], period, interval, lookback, is_crypto=False, step=info["step"])
                if res_data:
                    fno_trades.append((name, info["currency"], res_data))

            if fno_trades:
                f_cols = st.columns(min(3, len(fno_trades)))
                for i, (name, curr, item) in enumerate(fno_trades):
                    with f_cols[i % len(f_cols)]:
                        render_trade_box(name, curr, item)
            else:
                st.markdown(
                    f'<div class="empty-note"><b>{tf_name} F&O:</b> Abhi Nifty 50, Bank Nifty ya Sensex mein saare breakout/EMA/Fibonacci criteria match nahi hue hain.</div>',
                    unsafe_allow_html=True,
                )

            # --- 2. CRYPTO MARKET (COINDCX ₹100+) ---
            st.subheader(f"Crypto Market — CoinDCX (Min ₹{min_inr} | {tf_name})")
            crypto_trades = []
            for cname, cinfo in CRYPTO_COINS.items():
                c_data = scan_market(cinfo["symbol"], period, interval, lookback, is_crypto=True)
                if c_data:
                    inr_price = c_data["price"] * usd_inr
                    qty = min_inr / inr_price if inr_price > 0 else 0.0
                    extra = (
                        f'<br><b>CoinDCX ({cinfo["pair"]}):</b> ~₹{inr_price:,.2f} &nbsp;|&nbsp; '
                        f'<b>₹{min_inr} Qty:</b> ~{qty:.6f} ({cinfo["role"]})'
                    )
                    crypto_trades.append((cname, "$", c_data, extra))

            if crypto_trades:
                c_cols = st.columns(min(3, len(crypto_trades)))
                for j, (cname, curr, c_item, c_extra) in enumerate(crypto_trades):
                    with c_cols[j % len(c_cols)]:
                        render_trade_box(cname, curr, c_item, crypto_extra=c_extra)
            else:
                st.markdown(
                    f'<div class="empty-note"><b>{tf_name} Crypto:</b> Abhi kisi coin mein strong confirmation setup nahi bana hai.</div>',
                    unsafe_allow_html=True,
                )

render_live_dashboard()
