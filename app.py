import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
import threading
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import pytz

# ==========================================
# 1. PAGE CONFIG & ULTRA-SMOOTH THEME
# ==========================================
st.set_page_config(
    page_title="QuantPulse Pro | Top 100 Stocks Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "quantpulse_7d_vault.json"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #090b10; color: #e2e8f0; }
.block-container { padding-top: 0.7rem !important; padding-bottom: 1.5rem !important; max-width: 1400px !important; }
header, footer, #MainMenu, [data-testid="stStatusWidget"] { visibility: hidden !important; display: none !important; }
[data-testid="stAppViewBlockContainer"], .element-container, .stMarkdown { opacity: 1 !important; transition: none !important; }
.qp-bar { background: #111622; border: 1px solid #1e293b; border-radius: 10px; padding: 10px 16px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.qp-logo { font-size: 1.15rem; font-weight: 800; color: #f8fafc; letter-spacing: -0.3px; }
.qp-live-dot { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #10b981; background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); padding: 3px 10px; border-radius: 999px; }
.stTabs [data-baseweb="tab-list"] { gap: 8px; background-color: #0f141f; padding: 5px; border-radius: 10px; border: 1px solid #1e293b; }
.stTabs [data-baseweb="tab"] { flex: 1; justify-content: center; height: 40px; border-radius: 8px; font-weight: 700; font-size: 0.88rem; color: #94a3b8; background: transparent; border: none !important; }
.stTabs [aria-selected="true"] { background: #2563eb !important; color: #ffffff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }
.sec-hdr { font-size: 0.8rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; margin: 10px 0 6px 2px; }
.live-strip { background: #101520; border: 1px solid #1e293b; border-radius: 8px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
.strip-buy { border-left: 4px solid #10b981; }
.strip-sell { border-left: 4px solid #ef4444; }
.st-sym { font-weight: 800; font-size: 0.92rem; color: #f8fafc; }
.st-tf { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; background: #1e293b; color: #38bdf8; padding: 2px 6px; border-radius: 4px; margin-left: 5px; }
.st-time { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: #94a3b8; margin-left: 6px; }
.badge-buy { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 800; color: #10b981; background: rgba(16, 185, 129, 0.14); padding: 2px 7px; border-radius: 4px; margin-left: 6px; }
.badge-sell { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 800; color: #ef4444; background: rgba(239, 68, 68, 0.14); padding: 2px 7px; border-radius: 4px; margin-left: 6px; }
.st-nums { font-family: 'JetBrains Mono', monospace; font-size: 0.79rem; color: #cbd5e1; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.audit-bar { background: #101520; border: 1px solid #1e293b; border-radius: 9px; padding: 9px 14px; margin: 8px 0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; }
.hit-green { background: rgba(16, 185, 129, 0.16); border: 1px solid rgba(16, 185, 129, 0.55); border-left: 5px solid #10b981; border-radius: 7px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; }
.hit-red { background: rgba(239, 68, 68, 0.16); border: 1px solid rgba(239, 68, 68, 0.55); border-left: 5px solid #ef4444; border-radius: 7px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; }
.hit-time-tag { font-size: 0.68rem; color: #cbd5e1; display: block; margin-top: 3px; }
.hit-proof-tag { font-size: 0.65rem; color: #94a3b8; display: block; margin-top: 1px; }
.empty-msg { background: #0f141f; border: 1px dashed #263042; border-radius: 8px; padding: 14px; text-align: center; color: #64748b; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. UNIVERSE: STRICT TOP 100 INDIAN NSE STOCKS ONLY (NO F&O)
# ==========================================
TOP_100_STOCKS = [
    # Nifty 50
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS",
    "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "INDUSINDBK.NS",
    "INFY.NS", "ITC.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS", "ONGC.NS",
    "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS", "SHRIRAMFIN.NS",
    "SUNPHARMA.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TCS.NS",
    "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS", "WIPRO.NS",
    # Nifty Next 50 (Top 51-100 Large Cap Stocks)
    "ABB.NS", "ADANIENSOL.NS", "ADANIGREEN.NS", "ADANIPOWER.NS", "AMBUJACEM.NS",
    "ATGL.NS", "BAJAJHLDNG.NS", "BANKBARODA.NS", "BERGEPAINT.NS", "BHEL.NS",
    "BOSCHLTD.NS", "CANBK.NS", "CHOLAFIN.NS", "COLPAL.NS", "DABUR.NS",
    "DIVISLAB.NS", "DLF.NS", "DMART.NS", "GAIL.NS", "GODREJCP.NS",
    "HAL.NS", "HAVELLS.NS", "ICICIGI.NS", "ICICIPRULI.NS", "INDHOTEL.NS",
    "INDIGO.NS", "IOC.NS", "IRCTC.NS", "IRFC.NS", "JINDALSTEL.NS",
    "JIOFIN.NS", "LICI.NS", "LODHA.NS", "LTIM.NS", "LUPIN.NS",
    "MARICO.NS", "MOTHERSON.NS", "NAUKRI.NS", "NHPC.NS", "PFC.NS",
    "PIDILITIND.NS", "PNB.NS", "RECLTD.NS", "SBICARD.NS", "SHREECEM.NS",
    "SIEMENS.NS", "TORNTPHARM.NS", "TVSMOTOR.NS", "UNIONBANK.NS", "VBL.NS",
    "VEDL.NS", "ZYDUSLIFE.NS"
]

# ==========================================
# 3. 7-DAY PERSISTENT VAULT (MON -> SUN FULL LEDGER)
# ==========================================
VAULT_LOCK = threading.Lock()

def get_now_ist():
    return datetime.now(IST)

def get_week_id(dt):
    # Monday 00:00 IST marks the start of the 7-day cycle (Mon to Sun)
    monday = dt - timedelta(days=dt.weekday())
    return monday.strftime("%Y-%m-%d")

def get_week_range_label(dt):
    monday = dt - timedelta(days=dt.weekday())
    sunday = monday + timedelta(days=6)
    return f"{monday.strftime('%d %b')} - {sunday.strftime('%d %b')}"

def load_vault():
    now = get_now_ist()
    curr_week = get_week_id(now)
    default_data = {
        "week_id": curr_week,
        "active_stocks": {},
        "history_7d": [],
        "batch_offset": 0,
        "last_scan": now.strftime("%I:%M:%S %p")
    }
    with VAULT_LOCK:
        if not os.path.exists(VAULT_FILE):
            return default_data
        try:
            with open(VAULT_FILE, "r") as f:
                data = json.load(f)
            # Keep full 7-day data from Monday through Sunday; reset only when next Monday starts
            if data.get("week_id") != curr_week:
                return default_data
            data.setdefault("active_stocks", {})
            data.setdefault("history_7d", [])
            data.setdefault("batch_offset", 0)
            # Filter strictly to Top 100 Stocks (no F&O indices)
            data["active_stocks"] = {
                k: v for k, v in data["active_stocks"].items()
                if v.get("type", "STOCK") == "STOCK" and v.get("symbol") not in ["NIFTY 50", "BANK NIFTY", "SENSEX"]
            }
            data["history_7d"] = [
                x for x in data["history_7d"]
                if x.get("type", "STOCK") == "STOCK" and x.get("symbol") not in ["NIFTY 50", "BANK NIFTY", "SENSEX"]
            ]
            return data
        except Exception:
            return default_data

def save_vault(data):
    with VAULT_LOCK:
        try:
            tmp_file = VAULT_FILE + ".tmp"
            with open(tmp_file, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_file, VAULT_FILE)
        except Exception:
            pass

# ==========================================
# 4. TECHNICAL INDICATORS & 3 EXACT STRATEGIES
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

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))

    tp = (high + low + close) / 3.0
    df["VWAP"] = (tp * vol).rolling(20, min_periods=1).sum() / vol.rolling(20, min_periods=1).sum()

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

def fetch_ohlcv(ticker, period, interval):
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, threads=False, timeout=4)
        if df is None or df.empty or len(df) < 30:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception:
        return None

def evaluate_stock(name, ticker, nifty_ret_1d=0.0):
    signals = []
    tf_configs = [
        ("1m", "1d", "Strategy 3: Intraday Momentum"),
        ("5m", "5d", "Strategy 3: Intraday Momentum"),
        ("15m", "5d", "Strategy 3: Intraday Momentum"),
        ("30m", "1mo", "Strategy 1: Time-Series Momentum"),
        ("1h", "1mo", "Strategy 1: Time-Series Momentum"),
        ("1d", "6mo", "Strategy 2: Stock Momentum")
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
        vol_ok = float(curr["Volume"]) >= 1.15 * float(curr["VOL_MA20"])

        swing_low = round(float(df["Low"].iloc[-8:-1].min()), 2)
        swing_high = round(float(df["High"].iloc[-8:-1].max()), 2)

        # Strategy 3: Intraday Market Momentum (1m, 5m, 15m) + Sweep/Breakout Pattern
        if tf_label in ["1m", "5m", "15m"]:
            swept_low = float(df["Low"].iloc[-5:-1].min()) < float(df["Low"].iloc[-12:-5].min())
            swept_high = float(df["High"].iloc[-5:-1].max()) > float(df["High"].iloc[-12:-5].max())

            if ltp > vwap and ema9 > ema20 and 54 <= rsi <= 72 and vol_ok and (ltp > prev["High"] or swept_low):
                sl = min(swing_low, round(ltp * 0.9965, 2))
                risk = max(ltp - sl, ltp * 0.002)
                tgt = round(ltp + (risk * 2.0), 2)
                signals.append((tf_label, strat_name, "BUY", ltp, tgt, sl))

            elif ltp < vwap and ema9 < ema20 and 28 <= rsi <= 46 and vol_ok and (ltp < prev["Low"] or swept_high):
                sl = max(swing_high, round(ltp * 1.0035, 2))
                risk = max(sl - ltp, ltp * 0.002)
                tgt = round(ltp - (risk * 2.0), 2)
                signals.append((tf_label, strat_name, "SELL", ltp, tgt, sl))

        # Strategy 1: Time-Series Momentum (30m, 1h) + HH/HL & LL/LH Structure Pattern
        elif tf_label in ["30m", "1h"]:
            hh_hl = (curr["High"] > prev["High"]) and (prev["Low"] >= prev2["Low"])
            ll_lh = (curr["Low"] < prev["Low"]) and (prev["High"] <= prev2["High"])

            if ema20 > ema50 and ltp > vwap and adx >= 20 and 55 <= rsi <= 74 and hh_hl and vol_ok:
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.004)
                tgt = round(ltp + (risk * 2.5), 2)
                signals.append((tf_label, strat_name, "BUY", ltp, tgt, sl))

            elif ema20 < ema50 and ltp < vwap and adx >= 20 and 26 <= rsi <= 45 and ll_lh and vol_ok:
                sl = max(swing_high, round(ema20, 2))
                risk = max(sl - ltp, ltp * 0.004)
                tgt = round(ltp - (risk * 2.5), 2)
                signals.append((tf_label, strat_name, "SELL", ltp, tgt, sl))

        # Strategy 2: Stock Momentum (1D) + 20-Day Breakout/Breakdown & Relative Strength
        elif tf_label == "1d":
            stock_ret_1d = ((ltp - float(prev["Close"])) / float(prev["Close"])) * 100.0
            rel_strength = round(stock_ret_1d - nifty_ret_1d, 2)
            breakout_20d = ltp >= float(df["High"].iloc[-20:-1].max()) * 0.995
            breakdown_20d = ltp <= float(df["Low"].iloc[-20:-1].min()) * 1.005

            if ema20 > ema50 and 56 <= rsi <= 75 and rel_strength > 0.35 and (breakout_20d or vol_ok):
                sl = min(swing_low, round(ema20, 2))
                risk = max(ltp - sl, ltp * 0.012)
                tgt = round(ltp + (risk * 2.5), 2)
                signals.append(("1D", strat_name, "BUY", ltp, tgt, sl))

            elif ema20 < ema50 and 25 <= rsi <= 44 and rel_strength < -0.35 and (breakdown_20d or vol_ok):
                sl = max(swing_high, round(ema20, 2))
                risk = max(sl - ltp, ltp * 0.012)
                tgt = round(ltp - (risk * 2.5), 2)
                signals.append(("1D", strat_name, "SELL", ltp, tgt, sl))

    return latest_ltp, signals

# ==========================================
# 5. VERIFIED CANDLE HIGH/LOW TRACKER (NO FAKE HITS)
# ==========================================
def fetch_verified_quote(ticker):
    """Fetches actual 1m candle High, Low, and Close to verify genuine Target/SL touch."""
    try:
        df = yf.download(ticker, period="1d", interval="1m", progress=False, threads=False, timeout=4)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna()
            if not df.empty:
                last_row = df.iloc[-1]
                return {
                    "close": round(float(last_row["Close"]), 2),
                    "high": round(float(last_row["High"]), 2),
                    "low": round(float(last_row["Low"]), 2)
                }
    except Exception:
        pass
    try:
        tk = yf.Ticker(ticker)
        px = tk.fast_info.get("last_price")
        if px and not np.isnan(px):
            val = round(float(px), 2)
            return {"close": val, "high": val, "low": val}
    except Exception:
        pass
    return None

def background_engine_loop():
    cycle = 0
    while True:
        try:
            vault = load_vault()
            now_ist = get_now_ist()
            full_ts = now_ist.strftime("%a %d %b, %I:%M:%S %p")
            day_tag = now_ist.strftime("%a")

            # 1. Every 1 second: verify live candle High/Low & record genuine Target / SL hits
            symbols_to_check = {sig["ticker"] for sig in vault["active_stocks"].values()}

            if symbols_to_check:
                live_quotes = {}
                with ThreadPoolExecutor(max_workers=12) as ex:
                    fut_map = {ex.submit(fetch_verified_quote, tkr): tkr for tkr in symbols_to_check}
                    for fut in as_completed(fut_map):
                        tkr = fut_map[fut]
                        q = fut.result()
                        if q is not None:
                            live_quotes[tkr] = q

                completed_keys = []
                for sig_id, sig in vault["active_stocks"].items():
                    q = live_quotes.get(sig["ticker"])
                    if q is None:
                        continue

                    curr_close = q["close"]
                    candle_high = q["high"]
                    candle_low = q["low"]
                    sig["ltp"] = curr_close
                    is_buy = sig["direction"] == "BUY"

                    hit_status = None
                    verified_px = None

                    if is_buy:
                        # Real market verification: candle High reached Target or Low breached SL
                        if candle_high >= sig["target"]:
                            hit_status = "TARGET"
                            verified_px = sig["target"]
                        elif candle_low <= sig["sl"]:
                            hit_status = "SL"
                            verified_px = sig["sl"]
                    else:
                        # SELL setup: candle Low reached Target or High breached SL
                        if candle_low <= sig["target"]:
                            hit_status = "TARGET"
                            verified_px = sig["target"]
                        elif candle_high >= sig["sl"]:
                            hit_status = "SL"
                            verified_px = sig["sl"]

                    if hit_status:
                        sig["status"] = hit_status
                        sig["hit_price"] = verified_px
                        sig["hit_candle_range"] = f"1m H:₹{candle_high} / L:₹{candle_low}"
                        sig["hit_time"] = full_ts
                        sig["hit_day"] = day_tag
                        sig.setdefault("entry_day", sig.get("time", day_tag)[:3])
                        vault["history_7d"].insert(0, sig)
                        completed_keys.append(sig_id)

                for k in completed_keys:
                    del vault["active_stocks"][k]

            # 2. Every 10 seconds: scan next batch of Top 100 Stocks in background
            if cycle % 10 == 0:
                bench_1d = fetch_ohlcv("^NSEI", "5d", "1d")
                bench_ret = 0.0
                if bench_1d is not None and len(bench_1d) >= 2:
                    bench_ret = ((float(bench_1d["Close"].iloc[-1]) - float(bench_1d["Close"].iloc[-2])) / float(bench_1d["Close"].iloc[-2])) * 100.0

                offset = vault.get("batch_offset", 0)
                batch_stocks = TOP_100_STOCKS[offset:offset + 12]
                vault["batch_offset"] = 0 if (offset + 12) >= len(TOP_100_STOCKS) else (offset + 12)

                tasks = [(s.replace(".NS", ""), s) for s in batch_stocks]

                with ThreadPoolExecutor(max_workers=8) as ex:
                    futs = {
                        ex.submit(evaluate_stock, name, tkr, bench_ret): (name, tkr)
                        for name, tkr in tasks
                    }
                    for fut in as_completed(futs):
                        name, tkr = futs[fut]
                        try:
                            ltp, sigs = fut.result()
                            for tf, strat, direction, entry, tgt, sl in sigs:
                                sig_id = f"{name}_{tf}_{direction}"
                                if sig_id not in vault["active_stocks"]:
                                    vault["active_stocks"][sig_id] = {
                                        "id": sig_id,
                                        "symbol": name,
                                        "ticker": tkr,
                                        "type": "STOCK",
                                        "tf": tf,
                                        "strategy": strat,
                                        "direction": direction,
                                        "entry": entry,
                                        "ltp": ltp or entry,
                                        "target": tgt,
                                        "sl": sl,
                                        "time": full_ts,
                                        "entry_day": day_tag
                                    }
                        except Exception:
                            pass

            vault["last_scan"] = now_ist.strftime("%I:%M:%S %p")
            save_vault(vault)
        except Exception:
            pass

        cycle += 1
        time.sleep(1)

@st.cache_resource
def start_background_worker():
    t = threading.Thread(target=background_engine_loop, daemon=True)
    t.start()
    return True

start_background_worker()

# ==========================================
# 6. SILENT 1-SECOND LIVE UI + 7-DAY SATURDAY AUDIT VIEW
# ==========================================
def render_live_strip(sig):
    is_buy = sig["direction"] == "BUY"
    cls = "strip-buy" if is_buy else "strip-sell"
    bdg = "badge-buy" if is_buy else "badge-sell"
    sig_time = sig.get("time", "")
    t_str = f'<span class="st-time">🕒 {sig_time}</span>' if sig_time else ""
    html_row = (
        f'<div class="live-strip {cls}">'
        f'<div><span class="st-sym">{sig["symbol"]}</span><span class="st-tf">{sig["tf"]}</span><span class="{bdg}">{sig["direction"]}</span>{t_str}</div>'
        f'<div class="st-nums"><span>LTP: <b style="color:#f8fafc;">₹{sig["ltp"]}</b></span><span>ENT: ₹{sig["entry"]}</span><span style="color:#10b981;">TGT: <b>₹{sig["target"]}</b></span><span style="color:#ef4444;">SL: <b>₹{sig["sl"]}</b></span></div>'
        f'</div>'
    )
    st.markdown(html_row, unsafe_allow_html=True)

@st.fragment(run_every=1)
def live_dashboard_fragment():
    vault = load_vault()
    now_ist = get_now_ist()
    week_span = get_week_range_label(now_ist)

    active_stk = list(vault["active_stocks"].values())
    history_7d = vault["history_7d"]

    all_tgt_hits = [x for x in history_7d if x.get("status") == "TARGET"]
    all_sl_hits = [x for x in history_7d if x.get("status") == "SL"]

    # Top Compact Header
    header_html = f'<div class="qp-bar"><div class="qp-logo">⚡ QuantPulse Pro • Top 100 Stocks</div><div class="qp-live-dot">● LIVE 1s | {vault.get("last_scan", "")} IST</div></div>'
    st.markdown(header_html, unsafe_allow_html=True)

    # 2 Clean Swipe / Tap Views
    tab_live, tab_hits = st.tabs([
        f"📈 DAILY TRADES ({len(active_stk)})",
        f"🏆 7-DAY AUDIT: TGT ({len(all_tgt_hits)}) | SL ({len(all_sl_hits)})"
    ])

    # LEFT VIEW: Daily Active Stock Trades (BUY & SELL)
    with tab_live:
        st.markdown('<div class="sec-hdr">📈 TODAY\'S QUALIFIED TOP 100 STOCK SETUPS (BUY & SELL)</div>', unsafe_allow_html=True)
        if active_stk:
            for s in active_stk:
                render_live_strip(s)
        else:
            st.markdown('<div class="empty-msg">Scanning Top 100 Indian Stocks against 3 Momentum & Pattern criteria...</div>', unsafe_allow_html=True)

    # RIGHT VIEW: Full 7-Day (Mon-Sun) Verified Target & SL Audit Log for Saturday Review
    with tab_hits:
        total_closed = len(all_tgt_hits) + len(all_sl_hits)
        win_rate = round((len(all_tgt_hits) / total_closed) * 100, 1) if total_closed > 0 else 0.0

        summary_html = (
            f'<div class="audit-bar">'
            f'<span>📅 <b>7-DAY VAULT ({week_span})</b></span>'
            f'<span style="color:#10b981;">✅ TARGETS: <b>{len(all_tgt_hits)}</b></span>'
            f'<span style="color:#ef4444;">❌ SL HITS: <b>{len(all_sl_hits)}</b></span>'
            f'<span style="color:#38bdf8;">🎯 ACCURACY: <b>{win_rate}%</b></span>'
            f'</div>'
        )
        st.markdown(summary_html, unsafe_allow_html=True)

        # Day filter so on Saturday you can check all 7 days or inspect each day one by one
        day_choice = st.radio(
            "Filter Day",
            ["ALL 7 DAYS", "Mon", "Tue", "Wed", "Thu", "Fri"],
            horizontal=True,
            label_visibility="collapsed"
        )

        if day_choice == "ALL 7 DAYS":
            tgt_hits = all_tgt_hits
            sl_hits = all_sl_hits
        else:
            tgt_hits = [
                x for x in all_tgt_hits
                if day_choice in x.get("hit_time", "") or day_choice in x.get("time", "")
            ]
            sl_hits = [
                x for x in all_sl_hits
                if day_choice in x.get("hit_time", "") or day_choice in x.get("time", "")
            ]

        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown(f'<div class="sec-hdr" style="color:#10b981;">✅ VERIFIED TARGET HITS ({len(tgt_hits)})</div>', unsafe_allow_html=True)
            if tgt_hits:
                for item in tgt_hits:
                    in_t = item.get("time", "-")
                    out_t = item.get("hit_time", "-")
                    hit_px = item.get("hit_price", item["target"])
                    dir_tag = item.get("direction", "BUY")
                    proof = item.get("hit_candle_range", f"Verified @ ₹{hit_px}")
                    row_green = (
                        f'<div class="hit-green">'
                        f'<div><b style="color:#f8fafc;">{item["symbol"]}</b> <span class="st-tf">{item["tf"]}</span> <span style="font-size:0.68rem;color:#10b981;">[{dir_tag}]</span>'
                        f'<span class="hit-time-tag">🕒 Given: {in_t}</span>'
                        f'<span class="hit-time-tag">🏁 Hit: {out_t}</span>'
                        f'<span class="hit-proof-tag">✔ {proof}</span></div>'
                        f'<div style="color:#10b981; text-align:right;">ENT: ₹{item["entry"]}<br><b>TGT: ₹{hit_px}</b></div>'
                        f'</div>'
                    )
                    st.markdown(row_green, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-msg">Is filter mein abhi koi Target hit nahi hai</div>', unsafe_allow_html=True)

        with col_right:
            st.markdown(f'<div class="sec-hdr" style="color:#ef4444;">❌ VERIFIED STOP LOSS HITS ({len(sl_hits)})</div>', unsafe_allow_html=True)
            if sl_hits:
                for item in sl_hits:
                    in_t = item.get("time", "-")
                    out_t = item.get("hit_time", "-")
                    hit_px = item.get("hit_price", item["sl"])
                    dir_tag = item.get("direction", "BUY")
                    proof = item.get("hit_candle_range", f"Verified @ ₹{hit_px}")
                    row_red = (
                        f'<div class="hit-red">'
                        f'<div><b style="color:#f8fafc;">{item["symbol"]}</b> <span class="st-tf">{item["tf"]}</span> <span style="font-size:0.68rem;color:#ef4444;">[{dir_tag}]</span>'
                        f'<span class="hit-time-tag">🕒 Given: {in_t}</span>'
                        f'<span class="hit-time-tag">🏁 Hit: {out_t}</span>'
                        f'<span class="hit-proof-tag">✔ {proof}</span></div>'
                        f'<div style="color:#ef4444; text-align:right;">ENT: ₹{item["entry"]}<br><b>SL: ₹{hit_px}</b></div>'
                        f'</div>'
                    )
                    st.markdown(row_red, unsafe_allow_html=True)
            else:
                st.markdown('<div class="empty-msg">Is filter mein abhi koi SL hit nahi hai</div>', unsafe_allow_html=True)

live_dashboard_fragment()
