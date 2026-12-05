import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
import time

st.set_page_config(page_title="F&O + CoinDCX Crypto Scanner", layout="wide")

st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .signal-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 12px;
    }
    .buy-badge {
        background-color: #1f6feb;
        color: white;
        padding: 4px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .sell-badge {
        background-color: #da3633;
        color: white;
        padding: 4px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .wait-badge {
        background-color: #484f58;
        color: #c9d1d9;
        padding: 4px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .hit-target { background-color: #238636; color: white; padding: 3px 8px; border-radius: 4px; font-weight: bold; }
    .hit-sl { background-color: #b62324; color: white; padding: 3px 8px; border-radius: 4px; font-weight: bold; }
    .reason-box {
        background-color: #0d1117;
        border-left: 3px solid #f0883e;
        padding: 8px 12px;
        margin-top: 8px;
        font-size: 0.9rem;
        color: #e6edf3;
    }
    .crypto-box {
        background-color: #111827;
        border: 1px solid #1f2937;
        border-left: 3px solid #eab308;
        padding: 8px 12px;
        margin-top: 8px;
        font-size: 0.88rem;
        color: #f3f4f6;
    }
    </style>
""", unsafe_allow_html=True)

# 1. Strictly Only F&O Indices
FNO_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "step": 50, "currency": "₹"},
    "BANK NIFTY": {"symbol": "^NSEBANK", "step": 100, "currency": "₹"},
    "SENSEX": {"symbol": "^BSESN", "step": 100, "currency": "₹"}
}

# 2. Crypto Coins (BTC-USD + 5 strong/growing coins for CoinDCX starting from ₹100)
CRYPTO_COINS = {
    "BITCOIN (BTC/USD)": {
        "symbol": "BTC-USD",
        "coindcx_pair": "BTCINR",
        "growth_tag": "Market Leader & Institutional Reserve",
        "min_inr": 100
    },
    "ETHEREUM (ETH/USD)": {
        "symbol": "ETH-USD",
        "coindcx_pair": "ETHINR",
        "growth_tag": "Smart Contracts & Layer-2 Ecosystem",
        "min_inr": 100
    },
    "SOLANA (SOL/USD)": {
        "symbol": "SOL-USD",
        "coindcx_pair": "SOLINR",
        "growth_tag": "High-Speed DeFi & Consumer Apps",
        "min_inr": 100
    },
    "BNB (BNB/USD)": {
        "symbol": "BNB-USD",
        "coindcx_pair": "BNBINR",
        "growth_tag": "Exchange Utility & Ecosystem Demand",
        "min_inr": 100
    },
    "XRP (XRP/USD)": {
        "symbol": "XRP-USD",
        "coindcx_pair": "XRPINR",
        "growth_tag": "Cross-Border Settlement & Liquidity",
        "min_inr": 100
    },
    "CHAINLINK (LINK/USD)": {
        "symbol": "LINK-USD",
        "coindcx_pair": "LINKINR",
        "growth_tag": "Oracle Infrastructure & Tokenization",
        "min_inr": 100
    }
}

TIMEFRAMES = {
    "1m": {"label": "1 Minute", "period": "1d", "interval": "1m", "lookback": 30},
    "5m": {"label": "5 Minute", "period": "5d", "interval": "5m", "lookback": 40},
    "15m": {"label": "15 Minute", "period": "1mo", "interval": "15m", "lookback": 50},
    "30m": {"label": "30 Minute", "period": "1mo", "interval": "30m", "lookback": 50},
    "1d": {"label": "1 Day", "period": "1y", "interval": "1d", "lookback": 60}
}

@st.cache_data(ttl=60)
def get_usd_to_inr():
    try:
        fx = yf.download("USDINR=X", period="5d", interval="1d", progress=False)
        if fx is not None and not fx.empty:
            if isinstance(fx.columns, pd.MultiIndex):
                fx.columns = fx.columns.get_level_values(0)
            return float(fx['Close'].iloc[-1])
    except Exception:
        pass
    return 85.0

def calculate_indicators(df, lookback):
    df['EMA50'] = df['Close'].ewm(span=50, adjust=False).mean()
    df['EMA100'] = df['Close'].ewm(span=100, adjust=False).mean()

    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df['ATR'] = true_range.rolling(14).mean()

    df['Resistance'] = df['High'].rolling(window=lookback).max().shift(1)
    df['Support'] = df['Low'].rolling(window=lookback).min().shift(1)
    return df

def analyze_asset(symbol, tf_config, is_crypto=False, step=50):
    try:
        df = yf.download(symbol, period=tf_config["period"], interval=tf_config["interval"], progress=False)
        if df is None or len(df) < 105:
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = calculate_indicators(df, tf_config["lookback"])
        curr = df.iloc[-1]
        prev = df.iloc[-2]

        price = float(curr['Close'])
        ema50 = float(curr['EMA50'])
        ema100 = float(curr['EMA100'])
        rsi = float(curr['RSI'])
        atr = float(curr['ATR']) if not np.isnan(curr['ATR']) else price * 0.003
        res = float(curr['Resistance'])
        sup = float(curr['Support'])

        recent_df = df.tail(60)
        swing_high = float(recent_df['High'].max())
        swing_low = float(recent_df['Low'].min())
        diff = swing_high - swing_low

        fib_382 = swing_high - (0.382 * diff)
        fib_500 = swing_high - (0.500 * diff)
        fib_618 = swing_high - (0.618 * diff)

        df_1y = yf.download(symbol, period="1y", interval="1d", progress=False)
        if isinstance(df_1y.columns, pd.MultiIndex):
            df_1y.columns = df_1y.columns.get_level_values(0)
        high_52w = float(df_1y['High'].max()) if df_1y is not None and not df_1y.empty else swing_high
        low_52w = float(df_1y['Low'].min()) if df_1y is not None and not df_1y.empty else swing_low

        reasons = []
        bull_score = 0
        bear_score = 0

        # 1. 50 & 100 EMA
        if price > ema50 and ema50 > ema100:
            bull_score += 2
            reasons.append("50 EMA > 100 EMA (Strong Uptrend)")
        elif price < ema50 and ema50 < ema100:
            bear_score += 2
            reasons.append("50 EMA < 100 EMA (Strong Downtrend)")
        elif price > ema50:
            bull_score += 1
            reasons.append("Price 50 EMA ke upar sustain kar raha hai")
        elif price < ema50:
            bear_score += 1
            reasons.append("Price 50 EMA ke niche weak hai")

        # 2. S&R Breakout / Breakdown
        if price > res:
            bull_score += 2
            reasons.append(f"Resistance Breakout ({res:.2f} ke upar nikla)")
        elif price < sup:
            bear_score += 2
            reasons.append(f"Support Breakdown ({sup:.2f} ke niche toota)")

        # 3. Fibonacci Retracement
        tol = atr * 0.5
        if abs(price - fib_618) <= tol or abs(price - fib_500) <= tol:
            if price > prev['Close']:
                bull_score += 2
                reasons.append(f"Fib Golden Zone ({fib_500:.2f} - {fib_618:.2f}) se Bounce")
            else:
                bear_score += 2
                reasons.append(f"Fib Level ({fib_500:.2f} - {fib_618:.2f}) se Rejection")

        # 4. High / Low Extreme
        if high_52w > 0 and (high_52w - price) / high_52w < 0.008:
            bear_score += 1
            reasons.append(f"High Zone ({high_52w:.2f}) ke paas Rejection risk")
        elif low_52w > 0 and (price - low_52w) / low_52w < 0.008:
            bull_score += 1
            reasons.append(f"Low Zone ({low_52w:.2f}) ke paas Bounce support")

        # 5. RSI Filter
        if 55 <= rsi <= 75:
            bull_score += 1
            reasons.append(f"RSI ({rsi:.1f}) Bullish Momentum mein")
        elif 25 <= rsi <= 45:
            bear_score += 1
            reasons.append(f"RSI ({rsi:.1f}) Bearish Pressure mein")

        signal = "WAIT / NO CLEAR SETUP"
        trade_tag = "-"
        sl = 0.0
        t1 = t2 = t3 = 0.0

        if bull_score >= 4 and bull_score > bear_score:
            signal = "BUY (CE)" if not is_crypto else "BUY / LONG (SPOT)"
            if not is_crypto:
                atm_strike = round(price / step) * step
                trade_tag = f"{atm_strike} CE"
            sl = round(min(ema50, price - (1.5 * atr)), 2)
            risk = max(price - sl, atr)
            t1 = round(price + (1.5 * risk), 2)
            t2 = round(price + (2.5 * risk), 2)
            t3 = round(price + (3.5 * risk), 2)
        elif bear_score >= 4 and bear_score > bull_score:
            signal = "SELL (PE)" if not is_crypto else "SELL / SHORT ALERT"
            if not is_crypto:
                atm_strike = round(price / step) * step
                trade_tag = f"{atm_strike} PE"
            sl = round(max(ema50, price + (1.5 * atr)), 2)
            risk = max(sl - price, atr)
            t1 = round(price - (1.5 * risk), 2)
            t2 = round(price - (2.5 * risk), 2)
            t3 = round(price - (3.5 * risk), 2)

        status = "ACTIVE / LIVE"
        if "BUY" in signal:
            if price >= t3 and t3 > 0: status = "T3 HIT"
            elif price >= t2 and t2 > 0: status = "T2 HIT"
            elif price >= t1 and t1 > 0: status = "T1 HIT"
            elif price <= sl and sl > 0: status = "SL HIT"
        elif "SELL" in signal:
            if price <= t3 and t3 > 0: status = "T3 HIT"
            elif price <= t2 and t2 > 0: status = "T2 HIT"
            elif price <= t1 and t1 > 0: status = "T1 HIT"
            elif price >= sl and sl > 0: status = "SL HIT"

        return {
            "price": round(price, 2),
            "signal": signal,
            "trade_tag": trade_tag,
            "entry": round(price, 2),
            "sl": sl,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "status": status,
            "ema50": round(ema50, 2),
            "ema100": round(ema100, 2),
            "sup": round(sup, 2),
            "res": round(res, 2),
            "fib_382": round(fib_382, 2),
            "fib_500": round(fib_500, 2),
            "fib_618": round(fib_618, 2),
            "high_52w": round(high_52w, 2),
            "low_52w": round(low_52w, 2),
            "reasons": reasons if reasons else ["Clear breakout ya Fibonacci setup ka wait karein."]
        }
    except Exception:
        return None

def render_card(title, currency, data, extra_crypto_html=""):
    if not data:
        st.warning(f"{title}: Data unavailable right now.")
        return

    if "BUY" in data["signal"]:
        badge_text = f"{data['signal']} | {data['trade_tag']}" if data['trade_tag'] != "-" else data['signal']
        badge_html = f'<span class="buy-badge">{badge_text}</span>'
    elif "SELL" in data["signal"]:
        badge_text = f"{data['signal']} | {data['trade_tag']}" if data['trade_tag'] != "-" else data['signal']
        badge_html = f'<span class="sell-badge">{badge_text}</span>'
    else:
        badge_html = f'<span class="wait-badge">{data["signal"]}</span>'

    status_html = ""
    if data["signal"] != "WAIT / NO CLEAR SETUP":
        if "T" in data["status"]:
            status_html = f'<span class="hit-target">{data["status"]}</span>'
        elif "SL" in data["status"]:
            status_html = f'<span class="hit-sl">{data["status"]}</span>'
        else:
            status_html = f'<span style="color:#58a6ff; font-weight:bold;">● {data["status"]}</span>'

    levels_html = ""
    if data["signal"] != "WAIT / NO CLEAR SETUP":
        levels_html = f"""
        <div style="margin-top:10px; font-size:0.95rem;">
            <b>Entry:</b> {currency}{data['entry']} &nbsp;|&nbsp; <b style="color:#ff7b72;">SL:</b> {currency}{data['sl']}<br>
            <b style="color:#3fb950;">T1:</b> {currency}{data['t1']} &nbsp;|&nbsp;
            <b style="color:#3fb950;">T2:</b> {currency}{data['t2']} &nbsp;|&nbsp;
            <b style="color:#3fb950;">T3:</b> {currency}{data['t3']}
        </div>
        """

    reasons_list = "".join([f"<li>{r}</li>" for r in data["reasons"]])

    card_html = f"""
    <div class="signal-card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <h4 style="margin:0;">{title}</h4>
            <span style="font-size:1.05rem; font-weight:bold; color:#f0f6fc;">{currency}{data['price']}</span>
        </div>
        <div style="margin-top:8px; display:flex; justify-content:space-between; align-items:center;">
            {badge_html}
            {status_html}
        </div>
        {levels_html}
        {extra_crypto_html}
        <hr style="border-color:#30363d; margin:10px 0;">
        <div style="font-size:0.84rem; color:#8b949e;">
            <b>Support:</b> {currency}{data['sup']} &nbsp;|&nbsp; <b>Resistance:</b> {currency}{data['res']}<br>
            <b>50 EMA:</b> {currency}{data['ema50']} &nbsp;|&nbsp; <b>100 EMA:</b> {currency}{data['ema100']}<br>
            <b>Fib:</b> 0.382: {currency}{data['fib_382']} | 0.50: {currency}{data['fib_500']} | 0.618: {currency}{data['fib_618']}<br>
            <b>High/Low:</b> {currency}{data['high_52w']} / {currency}{data['low_52w']}
        </div>
        <div class="reason-box">
            <b>📌 Move & Setup Reason:</b>
            <ul style="margin:4px 0 0 18px; padding:0;">
                {reasons_list}
            </ul>
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

# --- HEADER ---
ist = pytz.timezone('Asia/Kolkata')
now_ist = datetime.now(ist).strftime('%d %b %Y | %I:%M:%S %p IST')
usd_inr = get_usd_to_inr()

st.title("⚡ Dual Scanner: F&O Indices + CoinDCX Crypto (₹100 Min Plan)")
st.caption(f"Updated: {now_ist} | Approx USD/INR: ₹{usd_inr:.2f} | 50 & 100 EMA • Fibonacci • S&R Breakouts • High/Low")

col_a, col_b, col_c = st.columns([1, 1, 2])
with col_a:
    auto_refresh = st.checkbox("Auto-Refresh (45s)", value=True)
with col_b:
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()
with col_c:
    min_budget = st.number_input("CoinDCX Minimum Trade Budget (₹)", min_value=100, max_value=100000, value=100, step=50)

tf_keys = list(TIMEFRAMES.keys())
tabs = st.tabs([f"⏱️ {k.upper()} ({TIMEFRAMES[k]['label']})" for k in tf_keys])

for idx, tf_key in enumerate(tf_keys):
    with tabs[idx]:
        tf_info = TIMEFRAMES[tf_key]

        # ================= MESSAGE / SECTION 1: F&O INDICES ONLY =================
        st.markdown("### 1️⃣ F&O Indices (Nifty 50 • Bank Nifty • Sensex)")
        fno_cols = st.columns(3)
        for i, (name, info) in enumerate(FNO_INDICES.items()):
            with fno_cols[i]:
                fno_data = analyze_asset(info["symbol"], tf_info, is_crypto=False, step=info["step"])
                render_card(name, info["currency"], fno_data)

        st.divider()

        # ================= MESSAGE / SECTION 2: CRYPTO MARKET (COINDCX ₹100+) =================
        st.markdown(f"### 2️⃣ Crypto Market for CoinDCX (BTC/USD + 5 Coins | Min Budget: ₹{min_budget})")
        crypto_cols = st.columns(3)
        for j, (coin_name, c_info) in enumerate(CRYPTO_COINS.items()):
            with crypto_cols[j % 3]:
                c_data = analyze_asset(c_info["symbol"], tf_info, is_crypto=True)
                extra_html = ""
                if c_data and c_data["price"] > 0:
                    approx_inr_price = c_data["price"] * usd_inr
                    approx_qty = min_budget / approx_inr_price if approx_inr_price > 0 else 0
                    extra_html = f"""
                    <div class="crypto-box">
                        <b>🪙 CoinDCX ({c_info['coindcx_pair']}):</b> ~₹{approx_inr_price:,.2f} / coin<br>
                        <b>₹{min_budget} Allocation:</b> ~{approx_qty:.6f} units<br>
                        <b>Growth Role:</b> {c_info['growth_tag']}
                    </div>
                    """
                render_card(coin_name, "$", c_data, extra_crypto_html=extra_html)

if auto_refresh:
    time.sleep(45)
    st.rerun()
