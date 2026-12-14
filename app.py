import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import pytz

# ==========================================
# 1. PAGE CONFIG & PREMIUM THEME STYLING
# ==========================================
st.set_page_config(
    page_title="QuantPulse Pro | Institutional Momentum Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "quantpulse_7d_vault.json"

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #090b10;
        color: #e2e8f0;
    }
    .block-container {
        padding-top: 1.1rem !important;
        padding-bottom: 2rem !important;
        max-width: 1440px !important;
    }
    header, footer, #MainMenu {visibility: hidden;}

    /* Top Header Bar */
    .qp-header {
        background: linear-gradient(135deg, #111622 0%, #0d111a 100%);
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 14px 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 14px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    .qp-title {
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: -0.4px;
        background: linear-gradient(90deg, #f8fafc, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .qp-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        background: rgba(16, 185, 129, 0.12);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 4px 10px;
        border-radius: 999px;
    }

    /* Navigation Buttons (Strictly 3) */
    div.stButton > button {
        width: 100%;
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        padding: 0.65rem 1rem !important;
        border: 1px solid #263042 !important;
        background-color: #111622 !important;
        color: #cbd5e1 !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button:hover {
        border-color: #3b82f6 !important;
        color: #ffffff !important;
        transform: translateY(-1px);
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
        border: 1px solid #3b82f6 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 16px rgba(37, 99, 235, 0.35) !important;
    }

    /* Section Headers */
    .sec-title {
        font-size: 0.92rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        margin: 14px 0 8px 2px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* Ultra-Slim Premium Signal Strip */
    .sig-card {
        background: #101520;
        border: 1px solid #1e293b;
        border-radius: 10px;
        padding: 11px 16px;
        margin-bottom: 8px;
        display: grid;
        grid-template-columns: 1.5fr 1fr 1fr 1fr 1.1fr 2fr;
        align-items: center;
        gap: 10px;
        transition: border-color 0.2s ease;
    }
    .sig-card:hover {
        border-color: #334155;
        background: #131926;
    }
    .sig-buy { border-left: 4px solid #10b981; }
    .sig-sell { border-left: 4px solid #ef4444; }

    .sym-name { font-weight: 800; font-size: 0.98rem; color: #f8fafc; }
    .tf-pill {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        background: #1e293b;
        color: #38bdf8;
        padding: 2px 7px;
        border-radius: 5px;
        margin-left: 6px;
    }
    .strat-sub { font-size: 0.74rem; color: #94a3b8; margin-top: 2px; }

    .dir-buy {
        font-family: 'JetBrains Mono', monospace;
        font-weight: 800;
        font-size: 0.82rem;
        color: #10b981;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.3);
        padding: 4px 10px;
        border-radius: 6px;
        text-align: center;
        display: inline-block;
    }
    .dir-sell {
        font-family: 'JetBrains Mono', monospace;
        font-weight: 800;
        font-size: 0.82rem;
        color: #ef4444;
        background: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.3);
        padding: 4px 10px;
        border-radius: 6px;
        text-align: center;
        display: inline-block;
    }

    .metric-lbl { font-size: 0.68rem; color: #64748b; text-transform: uppercase; font-weight: 600; }
    .metric-val { font-family: 'JetBrains Mono', monospace; font-size: 0.92rem; font-weight: 700; color: #f1f5f9; }
    .val-tgt { color: #10b981; }
    .val-sl { color: #ef4444; }

    .reason-box {
        font-size: 0.76rem;
        color: #cbd5e1;
        background: #0b0f17;
        border: 1px solid #1e293b;
        padding: 6px 10px;
        border-radius: 7px;
        line-height: 1.35;
    }

    /* 7-Day Log Cards (Green Left / Red Right) */
    .log-hit-tgt {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, #0f171a 100%);
        border: 1px solid rgba(16, 185, 129, 0.45);
        border-left: 5px solid #10b981;
        border-radius: 10px;
        padding: 12px 15px;
        margin-bottom: 9px;
    }
    .log-hit-sl {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.14) 0%, #1a1014 100%);
        border: 1px solid rgba(239, 68, 68, 0.45);
        border-left: 5px solid #ef4444;
        border-radius: 10px;
        padding: 12px 15px;
        margin-bottom: 9px;
    }
    .empty-box {
        background: #0f141f;
        border: 1px dashed #263042;
        border-radius: 10px;
        padding: 22px;
        text-align: center;
        color: #64748b;
        font-size: 0.88rem;
    }

    @media (max-width: 900px) {
        .sig-card { grid-template-columns: 1fr 1fr; }
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. UNIVERSE: INDICES + STRICT NIFTY 50 ONLY
# ==========================================
INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN"
}

NIFTY_50_STOCKS = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS",
    "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "INDUSINDBK.NS",
    "INFY.NS", "ITC.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS", "ONGC.NS",
    "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS", "SHRIRAMFIN.NS",
    "SUNPHARMA.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TCS.NS",
    "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS", "WIPRO.NS"
]

# ==========================================
# 3. 7-DAY PERSISTENT STORAGE (MON -> SUN)
# ==========================================
def get_now_ist():
    return datetime.now(IST)

def get_week_id(dt):
    # ISO week resets automatically every Monday 00:00 IST
    monday = dt - timedelta(days=dt.weekday())
    return monday.strftime("%Y-%m-%d")

def load_vault():
    now = get_now_ist()
    curr_week = get_week_id(now)
    default_data = {
        "week_id": curr_week,
        "active_indices": {},
        "active_stocks": {},
        "btst_picks": [],
        "history_7d": [],
        "batch_offset": 0,
        "last_scan": "Initializing..."
    }
    if not os.path.exists(VAULT_FILE):
        return default_data
    try:
        with open(VAULT_FILE, "r") as f:
            data = json.load(f)
        # Keep Monday to Sunday; reset only on new Monday
        if data.get("week_id") != curr_week:
            return default_data
        return data
    except Exception:
        return default_data

def save_vault(data):
    try:
        with open(VAULT_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

# ==========================================
# 4. TECHNICAL INDICATORS (FROM SCREENSHOT)
# ==========================================
def compute_indicators(df):
    df = df.copy()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    vol = df["Volume"].replace(0, np.nan).fillna(1)

    df["EMA9"] = close.ewm(span=9, adjust=False).mean()
    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()

    # RSI (14)
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))

    # Session / Rolling VWAP
    tp = (high + low + close) / 3.0
    df["VWAP"] = (tp * vol).rolling(20, min_periods=1).sum() / vol.rolling(20, min_periods=1).sum()

    # ADX (14)
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14, adjust=False).mean()

    up_move = high - high.shift()
    down_move = low.shift() - low
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr.replace(0, np.nan)
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / atr.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["ADX"] = dx.ewm(alpha=1/14, adjust=False).mean()

    df["VOL_MA20"] = vol.rolling(20, min_periods=1).mean()
    return df

# ==========================================
# 5. STRATEGY ENGINE (3 SCREENSHOT STRATEGIES)
# ==========================================
@st.cache_data(ttl=12, show_spinner=False)
def fetch_ohlcv(ticker, period, interval):
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, threads=False)
        if df is None or df.empty or len(df) < 30:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception:
        return None

def evaluate_symbol(name, ticker, is_index=False, nifty_ret_1d=0.0):
    signals = []
    btst_candidate = None

    # Timeframe configurations covering 1m to 1D per screenshot
    tf_configs = [
        ("1m", "1d", "Strategy 3: Intraday Momentum"),
        ("5m", "5d", "Strategy 3: Intraday Momentum"),
        ("15m", "5d", "Strategy 3: Intraday Momentum"),
        ("30m", "1mo", "Strategy 1: Time-Series Momentum"),
        ("1h", "1mo", "Strategy 1: Time-Series Momentum"),
        ("1d", "6mo", "Strategy 1 & 2: Daily Trend/Momentum")
    ]

    latest_ltp = None

    for tf_label, period, strat_name in tf_configs:
        df = fetch_ohlcv(ticker, period, tf_label)
        if df is None or len(df) < 35:
            continue

        df = compute_indicators(df)
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        prev2 = df.iloc[-3]

        ltp = round(float(curr["Close"]), 2)
        if latest_ltp is None:
            latest_ltp = ltp

        ema9 = float(curr["EMA9"])
        ema20 = float(curr["EMA20"])
        ema50 = float(curr["EMA50"])
        vwap = float(curr["VWAP"])
        rsi = float(curr["RSI"])
        adx = float(curr["ADX"]) if not np.isnan(curr["ADX"]) else 22.0
        vol_ok = True if is_index else (float(curr["Volume"]) >= 1.15 * float(curr["VOL_MA20"]))

        swing_low = round(float(df["Low"].iloc[-8:-1].min()), 2)
        swing_high = round(float(df["High"].iloc[-8:-1].max()), 2)

        # --- STRATEGY 3: Intraday Market Momentum (1m, 5m, 15m) ---
        if tf_label in ["1m", "5m", "15m"]:
            # Liquidity sweep + Breakout + Retest + VWAP + EMA9>EMA20 + RSI
            swept_low = float(df["Low"].iloc[-5:-1].min()) < float(df["Low"].iloc[-12:-5].min())
            swept_high = float(df["High"].iloc[-5:-1].max()) > float(df["High"].iloc[-12:-5].max())

            if ltp > vwap and ema9 > ema20 and 54 <= rsi <= 72 and vol_ok and (ltp > prev["High"] or swept_low):
                sl = min(swing_low, round(ltp * 0.9965, 2))
                risk = max(ltp - sl, ltp * 0.002)
                tgt = round(ltp + (risk * 2.0), 2)  # RR 1:2
                direction = "BUY CALL (CE)" if is_index else "BUY"
                reason = f"VWAP + EMA9>20 Breakout | RSI {rsi:.1f} | Swing SL & 1:2 RR"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl, reason))

            elif ltp < vwap and ema9 < ema20 and 28 <= rsi <= 46 and vol_ok and (ltp < prev["Low"] or swept_high):
                sl = max(swing_high, round(ltp * 1.0035, 2))
                risk = max(sl - ltp, ltp * 0.002)
                tgt = round(ltp - (risk * 2.0), 2)  # RR 1:2
                direction = "BUY PUT (PE)" if is_index else "SELL"
                reason = f"Below VWAP + EMA9<20 Breakdown | RSI {rsi:.1f} | 1:2 RR"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl, reason))

        # --- STRATEGY 1: Time-Series Momentum (30m, 1h, 1D) ---
        elif tf_label in ["30m", "1h"]:
            hh_hl = (curr["High"] > prev["High"]) and (prev["Low"] >= prev2["Low"])
            ll_lh = (curr["Low"] < prev["Low"]) and (prev["High"] <= prev2["High"])

            if ema20 > ema50 and ltp > vwap and adx >= 20 and 55 <= rsi <= 74 and hh_hl and vol_ok:
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.004)
                tgt = round(ltp + (risk * 2.5), 2)  # RR 1:2.5
                direction = "BUY CALL (CE)" if is_index else "BUY"
                reason = f"HH/HL Trend + EMA20>50 | ADX {adx:.1f} | RSI {rsi:.1f} | 1:2.5 RR"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl, reason))

            elif ema20 < ema50 and ltp < vwap and adx >= 20 and 26 <= rsi <= 45 and ll_lh and vol_ok:
                sl = max(swing_high, round(ema20, 2))
                risk = max(sl - ltp, ltp * 0.004)
                tgt = round(ltp - (risk * 2.5), 2)
                direction = "BUY PUT (PE)" if is_index else "SELL"
                reason = f"LL/LH Downtrend + EMA20<50 | ADX {adx:.1f} | RSI {rsi:.1f} | 1:2.5 RR"
                signals.append((tf_label, strat_name, direction, ltp, tgt, sl, reason))

        # --- STRATEGY 2 & 1 (1D): Stock Momentum + Relative Strength + BTST ---
        elif tf_label == "1d":
            stock_ret_1d = ((ltp - float(prev["Close"])) / float(prev["Close"])) * 100.0
            rel_strength = round(stock_ret_1d - nifty_ret_1d, 2)
            breakout_20d = ltp >= float(df["High"].iloc[-20:-1].max()) * 0.995
            strong_close = (ltp - float(curr["Low"])) / max((float(curr["High"]) - float(curr["Low"])), 0.01) >= 0.72

            if ema20 > ema50 and 56 <= rsi <= 75 and rel_strength > 0.35 and (breakout_20d or vol_ok):
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.012)
                tgt = round(ltp + (risk * 2.5), 2)
                direction = "BUY CALL (CE)" if is_index else "BUY"
                reason = f"1D Breakout + RS +{rel_strength}% vs Nifty | EMA20>50 | RSI {rsi:.1f}"
                signals.append(("1D", "Strategy 2: Stock Momentum", direction, ltp, tgt, sl, reason))

                # Qualifying BTST Pick for Tomorrow (Stocks only)
                if not is_index and strong_close and stock_ret_1d >= 0.8:
                    btst_candidate = {
                        "symbol": name,
                        "ltp": ltp,
                        "target": round(ltp + (risk * 2.0), 2),
                        "sl": sl,
                        "rs": rel_strength,
                        "chg_pct": round(stock_ret_1d, 2),
                        "rsi": round(rsi, 1),
                        "reason": f"Strong Day Close (>72% range) | RS +{rel_strength}% | EMA20>50 | Vol Surge"
                    }

    return latest_ltp, signals, btst_candidate

# ==========================================
# 6. LIVE PRICE MONITOR & 7-DAY LOG ROUTER
# ==========================================
def check_target_or_sl_hits(vault):
    now_str = get_now_ist().strftime("%a %d %b, %I:%M %p")
    symbols_to_check = set()

    for key, sig in vault["active_indices"].items():
        symbols_to_check.add(sig["ticker"])
    for key, sig in vault["active_stocks"].items():
        symbols_to_check.add(sig["ticker"])

    live_prices = {}
    for tkr in symbols_to_check:
        df = fetch_ohlcv(tkr, "1d", "1m")
        if df is not None and not df.empty:
            live_prices[tkr] = round(float(df["Close"].iloc[-1]), 2)

    for bucket_name in ["active_indices", "active_stocks"]:
        completed_keys = []
        for sig_id, sig in vault[bucket_name].items():
            curr_px = live_prices.get(sig["ticker"], sig["ltp"])
            sig["ltp"] = curr_px
            is_buy = "BUY" in sig["direction"]

            hit_status = None
            if is_buy:
                if curr_px >= sig["target"]:
                    hit_status = "TARGET"
                elif curr_px <= sig["sl"]:
                    hit_status = "SL"
            else:
                if curr_px <= sig["target"]:
                    hit_status = "TARGET"
                elif curr_px >= sig["sl"]:
                    hit_status = "SL"

            if hit_status:
                sig["status"] = hit_status
                sig["hit_price"] = curr_px
                sig["hit_time"] = now_str
                vault["history_7d"].insert(0, sig)
                completed_keys.append(sig_id)

        for k in completed_keys:
            del vault[bucket_name][k]

def run_scan_cycle():
    vault = load_vault()
    now_ist = get_now_ist()

    # 1. Check if any active signal hit Target or SL first
    check_target_or_sl_hits(vault)

    # 2. Fetch Nifty 1D return for Relative Strength benchmark
    nifty_1d = fetch_ohlcv("^NSEI", "5d", "1d")
    nifty_ret = 0.0
    if nifty_1d is not None and len(nifty_1d) >= 2:
        nifty_ret = ((float(nifty_1d["Close"].iloc[-1]) - float(nifty_1d["Close"].iloc[-2])) / float(nifty_1d["Close"].iloc[-2])) * 100.0

    # 3. Always scan all 3 Indices (NIFTY 50, BANK NIFTY, SENSEX)
    with ThreadPoolExecutor(max_workers=6) as ex:
        idx_futures = {
            ex.submit(evaluate_symbol, name, tkr, True, nifty_ret): (name, tkr)
            for name, tkr in INDICES.items()
        }
        for fut in as_completed(idx_futures):
            name, tkr = idx_futures[fut]
            try:
                ltp, sigs, _ = fut.result()
                for tf, strat, direction, entry, tgt, sl, reason in sigs:
                    sig_id = f"{name}_{tf}_{direction}"
                    if sig_id not in vault["active_indices"]:
                        vault["active_indices"][sig_id] = {
                            "id": sig_id,
                            "symbol": name,
                            "ticker": tkr,
                            "type": "INDEX",
                            "tf": tf,
                            "strategy": strat,
                            "direction": direction,
                            "entry": entry,
                            "ltp": ltp or entry,
                            "target": tgt,
                            "sl": sl,
                            "reason": reason,
                            "created_at": now_ist.strftime("%a %I:%M %p")
                        }
            except Exception:
                pass

    # 4. Scan Nifty 50 Stocks in smooth fast rotating batches of 15 (covers all 50 in ~30s)
    offset = vault.get("batch_offset", 0)
    batch = NIFTY_50_STOCKS[offset:offset + 15]
    vault["batch_offset"] = 0 if (offset + 15) >= len(NIFTY_50_STOCKS) else (offset + 15)

    btst_map = {item["symbol"]: item for item in vault.get("btst_picks", [])}

    with ThreadPoolExecutor(max_workers=8) as ex:
        stk_futures = {
            ex.submit(evaluate_symbol, tkr.replace(".NS", ""), tkr, False, nifty_ret): tkr
            for tkr in batch
        }
        for fut in as_completed(stk_futures):
            tkr = stk_futures[fut]
            clean_name = tkr.replace(".NS", "")
            try:
                ltp, sigs, btst_item = fut.result()
                for tf, strat, direction, entry, tgt, sl, reason in sigs:
                    sig_id = f"{clean_name}_{tf}_{direction}"
                    if sig_id not in vault["active_stocks"]:
                        vault["active_stocks"][sig_id] = {
                            "id": sig_id,
                            "symbol": clean_name,
                            "ticker": tkr,
                            "type": "STOCK",
                            "tf": tf,
                            "strategy": strat,
                            "direction": direction,
                            "entry": entry,
                            "ltp": ltp or entry,
                            "target": tgt,
                            "sl": sl,
                            "reason": reason,
                            "created_at": now_ist.strftime("%a %I:%M %p")
                        }
                if btst_item:
                    btst_map[clean_name] = btst_item
            except Exception:
                pass

    vault["btst_picks"] = sorted(btst_map.values(), key=lambda x: x["rs"], reverse=True)[:15]
    vault["last_scan"] = now_ist.strftime("%d %b %Y | %I:%M:%S %p IST")
    save_vault(vault)
    return vault

# ==========================================
# 7. UI RENDERING HELPERS
# ==========================================
def render_signal_card(sig):
    is_buy = "BUY" in sig["direction"]
    card_cls = "sig-buy" if is_buy else "sig-sell"
    dir_cls = "dir-buy" if is_buy else "dir-sell"

    st.markdown(f"""
    <div class="sig-card {card_cls}">
        <div>
            <span class="sym-name">{sig['symbol']}</span>
            <span class="tf-pill">{sig['tf']}</span>
            <div class="strat-sub">{sig['strategy']} • {sig['created_at']}</div>
        </div>
        <div><span class="{dir_cls}">{sig['direction']}</span></div>
        <div>
            <div class="metric-lbl">Entry / Live</div>
            <div class="metric-val">₹{sig['entry']:,.2f} <span style="font-size:0.76rem;color:#94a3b8;">({sig['ltp']:,.2f})</span></div>
        </div>
        <div>
            <div class="metric-lbl">Target</div>
            <div class="metric-val val-tgt">₹{sig['target']:,.2f}</div>
        </div>
        <div>
            <div class="metric-lbl">Stop Loss</div>
            <div class="metric-val val-sl">₹{sig['sl']:,.2f}</div>
        </div>
        <div class="reason-box">{sig['reason']}</div>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 8. MAIN APPLICATION & 12-SECOND AUTO-REFRESH
# ==========================================
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "LIVE"

@st.fragment(run_every="12s")
def live_terminal_fragment():
    vault = run_scan_cycle()

    idx_count = len(vault["active_indices"])
    stk_count = len(vault["active_stocks"])
    btst_count = len(vault["btst_picks"])
    tgt_hits = [x for x in vault["history_7d"] if x.get("status") == "TARGET"]
    sl_hits = [x for x in vault["history_7d"] if x.get("status") == "SL"]

    # Header
    st.markdown(f"""
    <div class="qp-header">
        <div>
            <div class="qp-title">⚡ QuantPulse Pro — Institutional Momentum Terminal</div>
            <div style="font-size:0.78rem; color:#64748b; margin-top:2px;">
                NIFTY 50 • BANK NIFTY • SENSEX &nbsp;|&nbsp; Strict Nifty 50 Stocks (1m–1D) &nbsp;|&nbsp; Auto-Refresh: 12s
            </div>
        </div>
        <div class="qp-badge">SYNCED: {vault['last_scan']}</div>
    </div>
    """, unsafe_allow_html=True)

    # Strictly 3 Navigation Buttons
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button(
            f"📡 LIVE SIGNALS ({idx_count + stk_count})",
            type="primary" if st.session_state.active_tab == "LIVE" else "secondary",
            use_container_width=True
        ):
            st.session_state.active_tab = "LIVE"
            st.rerun()
    with b2:
        if st.button(
            f"🌙 BTST PICKS ({btst_count})",
            type="primary" if st.session_state.active_tab == "BTST" else "secondary",
            use_container_width=True
        ):
            st.session_state.active_tab = "BTST"
            st.rerun()
    with b3:
        if st.button(
            f"📊 7-DAY LOG (✅ {len(tgt_hits)} | ❌ {len(sl_hits)})",
            type="primary" if st.session_state.active_tab == "LOG7D" else "secondary",
            use_container_width=True
        ):
            st.session_state.active_tab = "LOG7D"
            st.rerun()

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # ------------------------------------------
    # VIEW 1: LIVE SIGNALS (INDICES + NIFTY 50)
    # ------------------------------------------
    if st.session_state.active_tab == "LIVE":
        st.markdown('<div class="sec-title">🏛️ INDEX MOMENTUM — NIFTY 50 • BANK NIFTY • SENSEX (CALL / PUT)</div>', unsafe_allow_html=True)
        idx_list = list(vault["active_indices"].values())
        if idx_list:
            for sig in idx_list:
                render_signal_card(sig)
        else:
            st.markdown('<div class="empty-box">Scanning NIFTY 50, BANK NIFTY & SENSEX across 1m–1D for confirmed VWAP/EMA/ADX momentum setups...</div>', unsafe_allow_html=True)

        st.markdown('<div class="sec-title">📈 NIFTY 50 STOCKS — HIGH-CONVICTION MOMENTUM SETUPS (1m TO 1D)</div>', unsafe_allow_html=True)
        stk_list = list(vault["active_stocks"].values())
        if stk_list:
            # Show BUY setups first, then SELL setups
            stk_sorted = sorted(stk_list, key=lambda x: (0 if "BUY" in x["direction"] else 1, x["symbol"]))
            for sig in stk_sorted:
                render_signal_card(sig)
        else:
            st.markdown('<div class="empty-box">Scanning Nifty 50 stocks across 1m, 5m, 15m, 30m, 1H & 1D timeframes...</div>', unsafe_allow_html=True)

    # ------------------------------------------
    # VIEW 2: BTST (TOMORROW'S MOMENTUM STOCKS)
    # ------------------------------------------
    elif st.session_state.active_tab == "BTST":
        st.markdown('<div class="sec-title">🌙 TODAY\'S STRONGEST NIFTY 50 BTST CANDIDATES (FOR TOMORROW)</div>', unsafe_allow_html=True)
        if vault["btst_picks"]:
            for item in vault["btst_picks"]:
                st.markdown(f"""
                <div class="sig-card sig-buy">
                    <div>
                        <span class="sym-name">{item['symbol']}</span>
                        <span class="tf-pill">BTST • 1D</span>
                        <div class="strat-sub">Day Gain: +{item['chg_pct']}% • RS: +{item['rs']}%</div>
                    </div>
                    <div><span class="dir-buy">BUY BTST</span></div>
                    <div>
                        <div class="metric-lbl">Closing Price</div>
                        <div class="metric-val">₹{item['ltp']:,.2f}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">Tomorrow Target</div>
                        <div class="metric-val val-tgt">₹{item['target']:,.2f}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">Stop Loss</div>
                        <div class="metric-val val-sl">₹{item['sl']:,.2f}</div>
                    </div>
                    <div class="reason-box">{item['reason']} (RSI {item['rsi']})</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-box">Evaluating Nifty 50 stocks for strong daily closing (>72% candle range) & positive Relative Strength vs Nifty...</div>', unsafe_allow_html=True)

    # ------------------------------------------
    # VIEW 3: 7-DAY LOG (LEFT GREEN / RIGHT RED)
    # ------------------------------------------
    elif st.session_state.active_tab == "LOG7D":
        st.markdown(f'<div class="sec-title">📅 WEEKLY PERFORMANCE VAULT (MONDAY TO SUNDAY • WEEK OF {vault["week_id"]})</div>', unsafe_allow_html=True)
        left_col, right_col = st.columns(2)

        with left_col:
            st.markdown(f"<div style='color:#10b981; font-weight:800; font-size:0.95rem; margin-bottom:8px;'>✅ TARGET HIT ({len(tgt_hits)})</div>", unsafe_allow_html=True)
            if tgt_hits:
                for item in tgt_hits:
                    st.markdown(f"""
                    <div class="log-hit-tgt">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-weight:800; color:#f8fafc; font-size:0.96rem;">{item['symbol']} <span class="tf-pill">{item['tf']}</span></span>
                            <span style="font-family:'JetBrains Mono'; font-size:0.76rem; color:#10b981; font-weight:700;">TARGET HIT @ ₹{item.get('hit_price', item['target']):,.2f}</span>
                        </div>
                        <div style="font-size:0.78rem; color:#cbd5e1; margin-top:5px;">
                            <b>{item['direction']}</b> | Entry: ₹{item['entry']:,.2f} → Target: <b style="color:#10b981;">₹{item['target']:,.2f}</b> | SL: ₹{item['sl']:,.2f}
                        </div>
                        <div style="font-size:0.72rem; color:#94a3b8; margin-top:4px;">
                            {item['strategy']} • Hit: {item.get('hit_time', '')}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-box">Abhi tak is hafte koi Target hit record nahi hua hai.</div>', unsafe_allow_html=True)

        with right_col:
            st.markdown(f"<div style='color:#ef4444; font-weight:800; font-size:0.95rem; margin-bottom:8px;'>❌ STOP LOSS HIT ({len(sl_hits)})</div>", unsafe_allow_html=True)
            if sl_hits:
                for item in sl_hits:
                    st.markdown(f"""
                    <div class="log-hit-sl">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-weight:800; color:#f8fafc; font-size:0.96rem;">{item['symbol']} <span class="tf-pill">{item['tf']}</span></span>
                            <span style="font-family:'JetBrains Mono'; font-size:0.76rem; color:#ef4444; font-weight:700;">SL HIT @ ₹{item.get('hit_price', item['sl']):,.2f}</span>
                        </div>
                        <div style="font-size:0.78rem; color:#cbd5e1; margin-top:5px;">
                            <b>{item['direction']}</b> | Entry: ₹{item['entry']:,.2f} | Target: ₹{item['target']:,.2f} | SL: <b style="color:#ef4444;">₹{item['sl']:,.2f}</b>
                        </div>
                        <div style="font-size:0.72rem; color:#94a3b8; margin-top:4px;">
                            {item['strategy']} • Hit: {item.get('hit_time', '')}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-box">Abhi tak is hafte koi Stop-Loss hit record nahi hua hai.</div>', unsafe_allow_html=True)

live_terminal_fragment()
