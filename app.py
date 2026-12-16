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
# 1. PAGE CONFIG & CLEAN TERMINAL UI
# ==========================================
st.set_page_config(
    page_title="QuantPulse Pro | Index S&R Breakout",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

IST = pytz.timezone("Asia/Kolkata")
VAULT_FILE = "index_sr_vault.json"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #090b10; color: #e2e8f0; }
.block-container { padding-top: 0.7rem !important; padding-bottom: 1.5rem !important; max-width: 1400px !important; }
header, footer, #MainMenu, [data-testid="stStatusWidget"] { visibility: hidden !important; display: none !important; }
[data-testid="stAppViewBlockContainer"], .element-container, .stMarkdown { opacity: 1 !important; transition: none !important; }

.qp-bar { background: #111622; border: 1px solid #1e293b; border-radius: 10px; padding: 10px 16px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; flex-wrap: wrap; gap: 8px; }
.qp-logo { font-size: 1.15rem; font-weight: 800; color: #f8fafc; letter-spacing: -0.3px; }
.qp-live-dot { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #10b981; background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); padding: 3px 10px; border-radius: 999px; }

.idx-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; margin-bottom: 10px; }
.idx-card { background: #101520; border: 1px solid #1e293b; border-radius: 8px; padding: 8px 12px; font-family: 'JetBrains Mono', monospace; }
.idx-name { font-size: 0.78rem; color: #94a3b8; font-weight: 700; }
.idx-ltp { font-size: 1.05rem; color: #f8fafc; font-weight: 800; margin: 2px 0; }
.idx-sr { font-size: 0.72rem; color: #cbd5e1; }

.stTabs [data-baseweb="tab-list"] { gap: 8px; background-color: #0f141f; padding: 5px; border-radius: 10px; border: 1px solid #1e293b; }
.stTabs [data-baseweb="tab"] { flex: 1; justify-content: center; height: 40px; border-radius: 8px; font-weight: 700; font-size: 0.88rem; color: #94a3b8; background: transparent; border: none !important; }
.stTabs [aria-selected="true"] { background: #2563eb !important; color: #ffffff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }

.sec-hdr { font-size: 0.8rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; margin: 10px 0 6px 2px; }
.live-strip { background: #101520; border: 1px solid #1e293b; border-radius: 8px; padding: 9px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
.strip-buy { border-left: 4px solid #10b981; }
.strip-sell { border-left: 4px solid #ef4444; }
.st-sym { font-weight: 800; font-size: 0.94rem; color: #f8fafc; }
.st-tf { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; background: #1e293b; color: #38bdf8; padding: 2px 6px; border-radius: 4px; margin-left: 5px; }
.st-conf { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; background: rgba(56, 189, 248, 0.14); color: #38bdf8; padding: 2px 6px; border-radius: 4px; margin-left: 5px; }
.st-time { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: #94a3b8; margin-left: 6px; }
.badge-buy { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 800; color: #10b981; background: rgba(16, 185, 129, 0.14); padding: 2px 7px; border-radius: 4px; margin-left: 6px; }
.badge-sell { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 800; color: #ef4444; background: rgba(239, 68, 68, 0.14); padding: 2px 7px; border-radius: 4px; margin-left: 6px; }
.st-nums { font-family: 'JetBrains Mono', monospace; font-size: 0.79rem; color: #cbd5e1; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }

.audit-bar { background: #101520; border: 1px solid #1e293b; border-radius: 9px; padding: 10px 14px; margin: 8px 0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; }
.hit-green { background: rgba(16, 185, 129, 0.16); border: 1px solid rgba(16, 185, 129, 0.55); border-left: 5px solid #10b981; border-radius: 7px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; }
.hit-red { background: rgba(239, 68, 68, 0.16); border: 1px solid rgba(239, 68, 68, 0.55); border-left: 5px solid #ef4444; border-radius: 7px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; }
.hit-time-tag { font-size: 0.68rem; color: #cbd5e1; display: block; margin-top: 3px; }
.empty-msg { background: #0f141f; border: 1px dashed #263042; border-radius: 8px; padding: 14px; text-align: center; color: #64748b; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. ONLY 3 INDICES & 1m-15m TIMEFRAMES
# ==========================================
INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX": "^BSESN"
}

TIMEFRAMES = [
    ("1m", "1d"),
    ("3m", "1d"),
    ("5m", "5d"),
    ("15m", "5d")
]

VAULT_LOCK = threading.Lock()

def get_now_ist():
    return datetime.now(IST)

def get_week_id(dt):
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
        "active_trades": {},
        "history_7d": [],
        "levels": {
            "NIFTY 50": {"ltp": 0, "res": 0, "sup": 0},
            "BANK NIFTY": {"ltp": 0, "res": 0, "sup": 0},
            "SENSEX": {"ltp": 0, "res": 0, "sup": 0}
        },
        "last_scan": now.strftime("%I:%M:%S %p")
    }
    with VAULT_LOCK:
        if not os.path.exists(VAULT_FILE):
            return default_data
        try:
            with open(VAULT_FILE, "r") as f:
                data = json.load(f)
            if data.get("week_id") != curr_week:
                return default_data
            data.setdefault("active_trades", {})
            data.setdefault("history_7d", [])
            data.setdefault("levels", default_data["levels"])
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
# 3. SUPPORT & RESISTANCE + CONFIRMATION CANDLE ENGINE
# ==========================================
def fetch_ohlcv(ticker, period, interval):
    try:
        # yfinance supports 1m, 5m, 15m directly; for 3m resample 1m candles cleanly
        fetch_int = "1m" if interval == "3m" else interval
        df = yf.download(ticker, period=period, interval=fetch_int, progress=False, threads=False, timeout=4)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if interval == "3m":
            df = df.resample("3min").agg({
                "Open": "first",
                "High": "max",
                "Low": "min",
                "Close": "last",
                "Volume": "sum"
            }).dropna()
        if len(df) < 25:
            return None
        return df
    except Exception:
        return None

def detect_sr_breakout_confirmed(df, tf_label):
    """
    1. Identifies strong Support & Resistance zone from previous 20 candles (excluding last 2 candles).
    2. Checks Breakout Candle (iloc[-2]): closed cleanly above Resistance or below Support.
    3. Checks Confirmation Candle (iloc[-1]): strong follow-through candle confirming breakout
       without falling back inside the S&R zone.
    """
    zone = df.iloc[-22:-2]
    res_level = round(float(zone["High"].max()), 2)
    sup_level = round(float(zone["Low"].min()), 2)

    brk_candle = df.iloc[-2]   # Candle that broke S/R
    conf_candle = df.iloc[-1]  # Confirmation candle after breakout

    brk_open = float(brk_candle["Open"])
    brk_close = float(brk_candle["Close"])
    brk_high = float(brk_candle["High"])
    brk_low = float(brk_candle["Low"])

    conf_open = float(conf_candle["Open"])
    conf_close = float(conf_candle["Close"])
    conf_high = float(conf_candle["High"])
    conf_low = float(conf_candle["Low"])

    # Average candle range to avoid tiny doji fakeouts
    avg_range = float((zone["High"] - zone["Low"]).mean())
    brk_body = abs(brk_close - brk_open)
    conf_body = abs(conf_close - conf_open)

    # RR multiplier based on timeframe
    rr = 2.0 if tf_label in ["1m", "3m"] else 2.2

    # --- RESISTANCE BREAKOUT + BULLISH CONFIRMATION ---
    # 1) Breakout candle closed above Resistance with solid body
    # 2) Confirmation candle is green, holds above Resistance, and breaks Breakout Candle High
    if (
        brk_close > res_level
        and brk_body >= avg_range * 0.35
        and conf_close > conf_open
        and conf_low >= res_level * 0.9992
        and conf_close > brk_high
        and conf_body >= avg_range * 0.25
    ):
        entry = round(conf_close, 2)
        sl = round(min(brk_low, res_level - (avg_range * 0.4)), 2)
        risk = max(entry - sl, entry * 0.0012)
        target = round(entry + (risk * rr), 2)
        return ("BUY", entry, target, sl, res_level, sup_level, f"Res {res_level} Break + Confirm")

    # --- SUPPORT BREAKDOWN + BEARISH CONFIRMATION ---
    # 1) Breakout candle closed below Support with solid body
    # 2) Confirmation candle is red, stays below Support, and breaks Breakout Candle Low
    if (
        brk_close < sup_level
        and brk_body >= avg_range * 0.35
        and conf_close < conf_open
        and conf_high <= sup_level * 1.0008
        and conf_close < brk_low
        and conf_body >= avg_range * 0.25
    ):
        entry = round(conf_close, 2)
        sl = round(max(brk_high, sup_level + (avg_range * 0.4)), 2)
        risk = max(sl - entry, entry * 0.0012)
        target = round(entry - (risk * rr), 2)
        return ("SELL", entry, target, sl, res_level, sup_level, f"Sup {sup_level} Break + Confirm")

    return (None, round(conf_close, 2), None, None, res_level, sup_level, None)

def fetch_verified_1m_quote(ticker):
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
    return None

# ==========================================
# 4. BACKGROUND SCANNER & HIT VERIFIER
# ==========================================
def background_engine_loop():
    cycle = 0
    while True:
        try:
            vault = load_vault()
            now_ist = get_now_ist()
            full_ts = now_ist.strftime("%a %d %b, %I:%M:%S %p")
            day_tag = now_ist.strftime("%a")

            # 1. Verify active trades against 1m candle High/Low every 1 second
            live_quotes = {}
            with ThreadPoolExecutor(max_workers=3) as ex:
                fut_map = {ex.submit(fetch_verified_1m_quote, tkr): name for name, tkr in INDICES.items()}
                for fut in as_completed(fut_map):
                    name = fut_map[fut]
                    q = fut.result()
                    if q is not None:
                        live_quotes[name] = q
                        vault["levels"][name]["ltp"] = q["close"]

            completed_keys = []
            for sig_id, sig in vault["active_trades"].items():
                q = live_quotes.get(sig["symbol"])
                if q is None:
                    continue

                sig["ltp"] = q["close"]
                is_buy = sig["direction"] == "BUY"
                hit_status = None
                verified_px = None

                if is_buy:
                    if q["high"] >= sig["target"]:
                        hit_status = "TARGET"
                        verified_px = sig["target"]
                    elif q["low"] <= sig["sl"]:
                        hit_status = "SL"
                        verified_px = sig["sl"]
                else:
                    if q["low"] <= sig["target"]:
                        hit_status = "TARGET"
                        verified_px = sig["target"]
                    elif q["high"] >= sig["sl"]:
                        hit_status = "SL"
                        verified_px = sig["sl"]

                if hit_status:
                    sig["status"] = hit_status
                    sig["hit_price"] = verified_px
                    sig["hit_time"] = full_ts
                    sig["hit_day"] = day_tag
                    vault["history_7d"].insert(0, sig)
                    completed_keys.append(sig_id)

            for k in completed_keys:
                del vault["active_trades"][k]

            # 2. Scan 1m, 3m, 5m, 15m S&R breakouts with confirmation candle every 5 seconds
            if cycle % 5 == 0:
                for idx_name, tkr in INDICES.items():
                    for tf_label, period in TIMEFRAMES:
                        df = fetch_ohlcv(tkr, period, tf_label)
                        if df is None:
                            continue
                        direction, ltp, tgt, sl, res_lvl, sup_lvl, reason = detect_sr_breakout_confirmed(df, tf_label)
                        if tf_label == "5m":
                            vault["levels"][idx_name]["res"] = res_lvl
                            vault["levels"][idx_name]["sup"] = sup_lvl
                        if vault["levels"][idx_name]["ltp"] == 0:
                            vault["levels"][idx_name]["ltp"] = ltp

                        if direction is not None:
                            sig_id = f"{idx_name}_{tf_label}_{direction}"
                            if sig_id not in vault["active_trades"]:
                                vault["active_trades"][sig_id] = {
                                    "symbol": idx_name,
                                    "ticker": tkr,
                                    "tf": tf_label,
                                    "direction": direction,
                                    "entry": ltp,
                                    "ltp": ltp,
                                    "target": tgt,
                                    "sl": sl,
                                    "level": res_lvl if direction == "BUY" else sup_lvl,
                                    "reason": reason,
                                    "time": full_ts,
                                    "status": "ACTIVE"
                                }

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
# 5. LIVE UI FRAGMENT (1-SECOND REFRESH)
# ==========================================
@st.fragment(run_every=1)
def render_live_terminal():
    vault = load_vault()
    now_ist = get_now_ist()
    week_range = get_week_range_label(now_ist)

    active_trades = list(vault["active_trades"].values())
    history_7d = vault["history_7d"]
    levels = vault["levels"]

    tgt_hits_all = [x for x in history_7d if x.get("status") == "TARGET"]
    sl_hits_all = [x for x in history_7d if x.get("status") == "SL"]

    # Calculate Total Net Points across 7 Days
    net_pts = 0.0
    for item in history_7d:
        ent = float(item.get("entry", 0))
        ex_px = float(item.get("hit_price", ent))
        pts = (ex_px - ent) if item.get("direction") == "BUY" else (ent - ex_px)
        net_pts += pts
    net_pts = round(net_pts, 2)

    st.markdown(f"""
    <div class="qp-bar">
        <div class="qp-logo">⚡ QuantPulse Pro &bull; NIFTY 50 &bull; BANK NIFTY &bull; SENSEX (1m–15m S&amp;R)</div>
        <div class="qp-live-dot">&bull; LIVE 1s | {now_ist.strftime("%I:%M:%S %p")} IST</div>
    </div>
    """, unsafe_allow_html=True)

    # Live Index Levels & 5m Support / Resistance Strip
    cards_html = '<div class="idx-grid">'
    for idx_name in ["NIFTY 50", "BANK NIFTY", "SENSEX"]:
        lv = levels.get(idx_name, {"ltp": 0, "res": 0, "sup": 0})
        cards_html += f"""
        <div class="idx-card">
            <div class="idx-name">{idx_name}</div>
            <div class="idx-ltp">{lv['ltp']:,.2f}</div>
            <div class="idx-sr"><span style="color:#ef4444;">RES: {lv['res']:,.2f}</span> &nbsp;|&nbsp; <span style="color:#10b981;">SUP: {lv['sup']:,.2f}</span></div>
        </div>
        """
    cards_html += "</div>"
    st.markdown(cards_html, unsafe_allow_html=True)

    tab_live, tab_audit = st.tabs([
        f"📈 CONFIRMED S&R TRADES ({len(active_trades)})",
        f"🏆 7-DAY P&L LOG: {net_pts:+,.1f} PTS | TGT ({len(tgt_hits_all)}) | SL ({len(sl_hits_all)})"
    ])

    with tab_live:
        buy_trades = [s for s in active_trades if s["direction"] == "BUY"]
        sell_trades = [s for s in active_trades if s["direction"] == "SELL"]

        st.markdown(f'<div class="sec-hdr">🟢 RESISTANCE BREAKOUT + CONFIRMATION — BUY / CE ({len(buy_trades)})</div>', unsafe_allow_html=True)
        if buy_trades:
            for s in buy_trades:
                st.markdown(f"""
                <div class="live-strip strip-buy">
                    <div>
                        <span class="st-sym">{s['symbol']}</span>
                        <span class="st-tf">{s['tf']}</span>
                        <span class="badge-buy">BUY (CE)</span>
                        <span class="st-conf">{s.get('reason', 'Confirmed Breakout')}</span>
                        <span class="st-time">Time: {s['time']}</span>
                    </div>
                    <div class="st-nums">
                        <span>Entry: <b>{s['entry']}</b></span>
                        <span>LTP: <b>{s['ltp']}</b></span>
                        <span style="color:#10b981;">TGT: <b>{s['target']}</b></span>
                        <span style="color:#ef4444;">SL: <b>{s['sl']}</b></span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-msg">1m–15m Resistance breakout ke baad confirmation candle ka wait ho raha hai...</div>', unsafe_allow_html=True)

        st.markdown(f'<div class="sec-hdr">🔴 SUPPORT BREAKDOWN + CONFIRMATION — SELL / PE ({len(sell_trades)})</div>', unsafe_allow_html=True)
        if sell_trades:
            for s in sell_trades:
                st.markdown(f"""
                <div class="live-strip strip-sell">
                    <div>
                        <span class="st-sym">{s['symbol']}</span>
                        <span class="st-tf">{s['tf']}</span>
                        <span class="badge-sell">SELL (PE)</span>
                        <span class="st-conf">{s.get('reason', 'Confirmed Breakdown')}</span>
                        <span class="st-time">Time: {s['time']}</span>
                    </div>
                    <div class="st-nums">
                        <span>Entry: <b>{s['entry']}</b></span>
                        <span>LTP: <b>{s['ltp']}</b></span>
                        <span style="color:#10b981;">TGT: <b>{s['target']}</b></span>
                        <span style="color:#ef4444;">SL: <b>{s['sl']}</b></span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-msg">1m–15m Support breakdown ke baad confirmation candle ka wait ho raha hai...</div>', unsafe_allow_html=True)

    with tab_audit:
        day_filter = st.radio(
            "Filter Day",
            ["ALL 7 DAYS", "Mon", "Tue", "Wed", "Thu", "Fri"],
            horizontal=True,
            label_visibility="collapsed",
            key="sr_day_filter"
        )

        if day_filter == "ALL 7 DAYS":
            filtered_hist = history_7d
        else:
            filtered_hist = [
                x for x in history_7d
                if x.get("hit_day") == day_filter or str(x.get("hit_time", "")).startswith(day_filter)
            ]

        f_tgts = [x for x in filtered_hist if x.get("status") == "TARGET"]
        f_sls = [x for x in filtered_hist if x.get("status") == "SL"]
        total_closed = len(f_tgts) + len(f_sls)
        acc = round((len(f_tgts) / total_closed) * 100, 1) if total_closed > 0 else 0.0

        f_pts = 0.0
        for item in filtered_hist:
            ent = float(item.get("entry", 0))
            ex_px = float(item.get("hit_price", ent))
            f_pts += (ex_px - ent) if item.get("direction") == "BUY" else (ent - ex_px)

        pts_color = "#10b981" if f_pts >= 0 else "#ef4444"

        st.markdown(f"""
        <div class="audit-bar">
            <span>📅 <b>7-DAY VAULT ({week_range})</b></span>
            <span style="color:{pts_color};">💰 <b>NET POINTS: {f_pts:+,.2f}</b></span>
            <span style="color:#10b981;">✅ TGT: {len(f_tgts)}</span>
            <span style="color:#ef4444;">❌ SL: {len(f_sls)}</span>
            <span style="color:#38bdf8;">🎯 ACCURACY: {acc}%</span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f'<div class="sec-hdr" style="color:#10b981;">✅ VERIFIED TARGET HITS ({len(f_tgts)})</div>', unsafe_allow_html=True)
        if f_tgts:
            for item in f_tgts:
                pts = round(abs(float(item["hit_price"]) - float(item["entry"])), 2)
                st.markdown(f"""
                <div class="hit-green">
                    <div>
                        <b>{item['symbol']}</b> [{item['tf']} &bull; {item['direction']}] &mdash; <b>+{pts} PTS PROFIT</b>
                        <span class="hit-time-tag">🟢 Entry: {item.get('time', '-')} &nbsp;|&nbsp; ✅ TGT Hit: {item.get('hit_time', '-')}</span>
                    </div>
                    <div>Entry {item['entry']} &rarr; <b>TGT {item['hit_price']}</b></div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-msg">Abhi koi Target hit log nahi hai</div>', unsafe_allow_html=True)

        st.markdown(f'<div class="sec-hdr" style="color:#ef4444;">❌ VERIFIED STOP LOSS HITS ({len(f_sls)})</div>', unsafe_allow_html=True)
        if f_sls:
            for item in f_sls:
                pts = round(abs(float(item["hit_price"]) - float(item["entry"])), 2)
                st.markdown(f"""
                <div class="hit-red">
                    <div>
                        <b>{item['symbol']}</b> [{item['tf']} &bull; {item['direction']}] &mdash; <b>-{pts} PTS LOSS</b>
                        <span class="hit-time-tag">🟢 Entry: {item.get('time', '-')} &nbsp;|&nbsp; ❌ SL Hit: {item.get('hit_time', '-')}</span>
                    </div>
                    <div>Entry {item['entry']} &rarr; <b>SL {item['hit_price']}</b></div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-msg">Abhi koi SL hit log nahi hai</div>', unsafe_allow_html=True)

render_live_terminal()
