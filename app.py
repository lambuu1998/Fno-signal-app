import json
import math
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="QuantPulse Pro — Live F&O + CoinDCX Crypto",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# ULTRA-CLEAN DARK UI & SLIM STRIP STYLING
# ==========================================
st.markdown("""
<style>
  .stApp { background-color: #060913; color: #e2e8f0; }
  .block-container { padding: 0.55rem 0.9rem 1.5rem 0.9rem !important; max-width: 1580px !important; }
  header[data-testid="stHeader"] { display: none; }
  .qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
  
  .qp-card {
    border-radius: 10px; padding: 10px 12px; border: 2px solid #1e293b;
    background: linear-gradient(145deg, #0f172a, #111827); margin-bottom: 8px;
  }
  .qp-buy { border-color: #38bdf8; }
  .qp-sell { border-color: #f59e0b; background: linear-gradient(145deg, #0f172a, #1c1322); }
  .qp-green {
    border-color: #10b981 !important;
    background: linear-gradient(145deg, rgba(6,78,59,0.95), rgba(4,120,87,0.78)) !important;
    box-shadow: 0 0 18px rgba(16,185,129,0.35);
  }
  .qp-red {
    border-color: #ef4444 !important;
    background: linear-gradient(145deg, rgba(127,29,29,0.95), rgba(185,28,28,0.70)) !important;
    box-shadow: 0 0 18px rgba(239,68,68,0.35);
  }
  .qp-pill {
    display: inline-block; padding: 2px 6px; border-radius: 4px;
    font-size: 10px; font-weight: 800; margin-right: 3px;
  }
  .qp-bull { background: rgba(16,185,129,0.22); color: #34d399; border: 1px solid rgba(16,185,129,0.45); }
  .qp-bear { background: rgba(244,63,94,0.22); color: #fb7185; border: 1px solid rgba(244,63,94,0.45); }
  .qp-neut { background: rgba(51,65,85,0.45); color: #94a3b8; border: 1px solid #334155; }
  
  .qp-action-box {
    margin-top: 7px; padding: 7px 9px; border-radius: 7px;
    background: rgba(2, 6, 23, 0.78); border-left: 4px solid #38bdf8;
    font-size: 12px; line-height: 1.4;
  }
  .qp-stat { background: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 7px 10px; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# ASSETS: INDIAN F&O + COINDCX INR CRYPTO
# ==========================================
FNO_ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "ex": "NSE F&O", "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "lot": 75, "step": 50, "crypto": False},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "ex": "NSE F&O", "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "lot": 30, "step": 100, "crypto": False},
    {"id": "SENSEX", "name": "SENSEX", "ex": "BSE F&O", "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "lot": 20, "step": 100, "crypto": False},
]

CRYPTO_ASSETS = [
    {"id": "BTCINR", "name": "BITCOIN (BTC)", "ex": "CoinDCX INR", "cdx_pair": "I-BTC_INR", "cdx_market": "BTCINR", "yf": "BTC-INR", "step": 500, "crypto": True},
    {"id": "ETHINR", "name": "ETHEREUM (ETH)", "ex": "CoinDCX INR", "cdx_pair": "I-ETH_INR", "cdx_market": "ETHINR", "yf": "ETH-INR", "step": 50, "crypto": True},
    {"id": "SOLINR", "name": "SOLANA (SOL)", "ex": "CoinDCX INR", "cdx_pair": "I-SOL_INR", "cdx_market": "SOLINR", "yf": "SOL-INR", "step": 10, "crypto": True},
    {"id": "XRPINR", "name": "RIPPLE (XRP)", "ex": "CoinDCX INR", "cdx_pair": "I-XRP_INR", "cdx_market": "XRPINR", "yf": "XRP-INR", "step": 1, "crypto": True},
    {"id": "DOGEINR", "name": "DOGECOIN (DOGE)", "ex": "CoinDCX INR", "cdx_pair": "I-DOGE_INR", "cdx_market": "DOGEINR", "yf": "DOGE-INR", "step": 0.5, "crypto": True},
]

TIMEFRAMES = [
    ("1m", "1m", "1d"),
    ("5m", "5m", "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D", "1d", "6mo"),
]


def get_ist_now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def is_indian_market_open():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False, "Weekend (Market Closed)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:  # 9:15 AM to 3:30 PM IST
        return True, "LIVE (9:15 AM - 3:30 PM)"
    elif mins < 555:
        return False, "Pre-Open (Starts 9:15 AM)"
    return False, "Closed (3:30 PM Over)"


def http_json(url, headers=None, timeout=4):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ==========================================
# LIVE DATA FETCHERS (YAHOO, UPSTOX, COINDCX)
# ==========================================
def fetch_upstox_ltp(token):
    if not token:
        return {}
    keys = ",".join(a["upstox"] for a in FNO_ASSETS)
    try:
        data = http_json(
            f"https://api.upstox.com/v2/market-quote/ltp?instrument_key={urllib.parse.quote(keys)}",
            headers={"Accept": "application/json", "Authorization": f"Bearer {token.strip()}"},
            timeout=3,
        )
        out = {}
        for k, v in data.get("data", {}).items():
            for a in FNO_ASSETS:
                if a["upstox"].replace("|", ":") == k or a["upstox"] == k:
                    lp = float(v.get("last_price", 0))
                    if lp > 0:
                        out[a["id"]] = lp
        return out
    except Exception:
        return {}


def fetch_coindcx_tickers():
    """Fetches real-time INR prices directly from CoinDCX Public API (No API key required)."""
    try:
        rows = http_json("https://api.coindcx.com/exchange/ticker", timeout=4)
        out = {}
        for r in rows:
            mkt = r.get("market", "")
            out[mkt] = {
                "last": float(r.get("last_price", 0)),
                "change_pct": float(r.get("change_24_hour", 0)),
                "high": float(r.get("high", 0)),
                "low": float(r.get("low", 0)),
            }
        return out
    except Exception:
        return {}


@st.cache_data(ttl=20, show_spinner=False)
def fetch_candles(yf_symbol, interval, rng):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yf_symbol)}?interval={interval}&range={rng}"
        res = http_json(url, timeout=4)["chart"]["result"][0]
        meta = res["meta"]
        q = res["indicators"]["quote"][0]
        candles = []
        for o, h, l, c, v in zip(q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
            if None not in (o, h, l, c):
                candles.append({"o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 100)})
        spot = float(meta.get("regularMarketPrice") or (candles[-1]["c"] if candles else 0))
        prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or spot)
        return spot, prev, candles[-65:]
    except Exception:
        return 0.0, 0.0, []


# ==========================================
# TECHNICAL INDICATORS & MULTI-TF ENGINE
# ==========================================
def calc_ema(vals, p):
    if not vals:
        return [0.0]
    k = 2 / (p + 1)
    out = [vals[0]]
    for x in vals[1:]:
        out.append(x * k + out[-1] * (1 - k))
    return out


def calc_rsi(closes, p=14):
    if len(closes) < p + 1:
        return 50.0
    g, l = 0.0, 0.0
    for i in range(len(closes) - p, len(closes)):
        d = closes[i] - closes[i - 1]
        if d >= 0:
            g += d
        else:
            l -= d
    return 95.0 if l == 0 else 100.0 - 100.0 / (1.0 + (g / p) / (l / p))


def calc_atr(candles, p=14):
    if len(candles) < 2:
        return 10.0
    trs = [max(c["h"] - c["l"], abs(c["h"] - candles[i - 1]["c"]), abs(c["l"] - candles[i - 1]["c"])) for i, c in enumerate(candles) if i > 0]
    sl = trs[-p:]
    return sum(sl) / len(sl)


def calc_adx(candles, p=14):
    if len(candles) < p + 2:
        return 22.0
    pdm, mdm, trs = 0.0, 0.0, 0.0
    for i in range(len(candles) - p, len(candles)):
        c, prev = candles[i], candles[i - 1]
        up, dn = c["h"] - prev["h"], prev["l"] - c["l"]
        pdm += up if (up > dn and up > 0) else 0.0
        mdm += dn if (dn > up and dn > 0) else 0.0
        trs += max(c["h"] - c["l"], abs(c["h"] - prev["c"]), abs(c["l"] - prev["c"]))
    if trs == 0:
        return 20.0
    pdi, mdi = (pdm / trs) * 100, (mdm / trs) * 100
    return 20.0 if (pdi + mdi) == 0 else min(70.0, max(10.0, abs(pdi - mdi) / (pdi + mdi) * 100))


def analyze_tf(candles):
    if len(candles) < 15:
        return None
    closes = [c["c"] for c in candles]
    last = candles[-1]
    e9, e21 = calc_ema(closes, 9)[-1], calc_ema(closes, 21)[-1]
    e50, e100 = calc_ema(closes, 50)[-1], calc_ema(closes, min(100, len(closes)))[-1]
    rsi, atr, adx = calc_rsi(closes, 14), calc_atr(candles, 14), calc_adx(candles, 14)

    pv = sum(((c["h"] + c["l"] + c["c"]) / 3) * c["v"] for c in candles[-30:])
    vv = sum(c["v"] for c in candles[-30:])
    vwap = pv / vv if vv > 0 else last["c"]

    lb = candles[-35:]
    sh, sl = max(c["h"] for c in lb), min(c["l"] for c in lb)
    rng = max(atr * 0.5, sh - sl)
    fib50, fib618, fib382 = sl + rng * 0.5, sl + rng * 0.618, sl + rng * 0.382

    bull_pts, bear_pts = 0, 0
    if e9 > e21:
        bull_pts += 2
    else:
        bear_pts += 2
    if last["c"] > e50:
        bull_pts += 2
    else:
        bear_pts += 2
    if last["c"] > vwap:
        bull_pts += 1
    else:
        bear_pts += 1
    if last["c"] > fib50:
        bull_pts += 1
    else:
        bear_pts += 1
    if 53 < rsi < 78:
        bull_pts += 1
    elif 22 < rsi < 47:
        bear_pts += 1
    if adx >= 18:
        if e9 > e21:
            bull_pts += 1
        else:
            bear_pts += 1

    if bull_pts >= 5 and bull_pts > bear_pts:
        sig = "BULLISH"
    elif bear_pts >= 5 and bear_pts > bull_pts:
        sig = "BEARISH"
    else:
        sig = "NEUTRAL"

    return {"e9": e9, "e21": e21, "e50": e50, "e100": e100, "rsi": rsi, "atr": atr, "adx": adx, "vwap": vwap, "fib618": fib618, "fib382": fib382, "sh": sh, "sl": sl, "sig": sig}


# ==========================================
# SESSION STATE INIT
# ==========================================
if "trades" not in st.session_state:
    st.session_state.trades = {}
    st.session_state.wins = 0
    st.session_state.losses = 0
    st.session_state.logs = []
    st.session_state.beep = None

# ==========================================
# HEADER CONTROLS
# ==========================================
mkt_open, mkt_text = is_indian_market_open()
ist_time_str = get_ist_now().strftime("%I:%M:%S %p IST")

c1, c2, c3, c4 = st.columns([2.6, 2.2, 1.3, 0.9])
with c1:
    badge_col = "#34d399" if mkt_open else "#fbbf24"
    st.markdown(
        f"### ⚡ QuantPulse Pro <span style='font-size:11px; color:{badge_col}; background:rgba(16,185,129,0.12); padding:2px 8px; border-radius:10px; border:1px solid {badge_col};'>NSE/BSE: {mkt_text} · CoinDCX: 24/7 LIVE</span>",
        unsafe_allow_html=True,
    )
with c2:
    upstox_token = st.text_input("Upstox", type="password", label_visibility="collapsed", placeholder="Optional: Upstox Token (Blank = Free Auto Live)")
with c3:
    min_tf_match = st.selectbox("TF Match", [2, 3, 4], index=1, format_func=lambda x: f"Min {x}/5 Timeframes Match", label_visibility="collapsed")
with c4:
    audio_on = st.toggle("🔔 Sound", value=True)


# ==========================================
# CORE SCANNER & CLEAR ACTION GENERATOR
# ==========================================
def process_asset(asset, upstox_ltp, cdx_tickers):
    aid = asset["id"]
    is_crypto = asset["crypto"]

    spot, prev, c1m = fetch_candles(asset["yf"], "1m", "1d")
    src = "Yahoo Live"

    # Override with exact Upstox LTP for Indian Indices if provided
    if not is_crypto and aid in upstox_ltp and upstox_ltp[aid] > 0:
        spot = upstox_ltp[aid]
        src = "Upstox Live"
        if c1m:
            c1m[-1]["c"] = spot

    # Override with exact CoinDCX INR Live Price for Crypto
    if is_crypto:
        cdx = cdx_tickers.get(asset["cdx_market"]) or cdx_tickers.get(asset["cdx_pair"])
        if cdx and cdx["last"] > 0:
            spot = cdx["last"]
            chg_pct = cdx["change_pct"]
            prev = spot / (1 + chg_pct / 100.0) if chg_pct != -100 else spot
            src = "CoinDCX INR Live"
            if c1m:
                c1m[-1]["c"] = spot

    tfs = {}
    if c1m:
        a1 = analyze_tf(c1m)
        if a1:
            tfs["1m"] = a1

    for tf_label, yf_int, yf_rng in TIMEFRAMES[1:]:
        _, _, c_tf = fetch_candles(asset["yf"], yf_int, yf_rng)
        if c_tf:
            if spot > 0:
                c_tf[-1]["c"] = spot
            an = analyze_tf(c_tf)
            if an:
                tfs[tf_label] = an

    if spot <= 0 or not tfs:
        return {"error": f"{asset['name']}: Live feed connect ho raha hai..."}

    bull_list = [tf for tf, d in tfs.items() if d["sig"] == "BULLISH"]
    bear_list = [tf for tf, d in tfs.items() if d["sig"] == "BEARISH"]
    ref_tf = tfs.get("5m") or tfs.get("1m") or list(tfs.values())[0]

    # Decide best active timeframe group & direction
    direction = None
    active_tfs = []
    if len(bull_list) >= min_tf_match and len(bull_list) > len(bear_list):
        direction = "BUY"
        active_tfs = bull_list
    elif len(bear_list) >= min_tf_match and len(bear_list) > len(bull_list):
        direction = "SELL"
        active_tfs = bear_list
    elif len(bull_list) > 0 and len(bear_list) == 0:
        direction = "BUY"
        active_tfs = bull_list
    elif len(bear_list) > 0 and len(bull_list) == 0:
        direction = "SELL"
        active_tfs = bear_list

    # Trade Execution & Auto-Tracking
    tr = st.session_state.trades.get(aid)
    if tr is None or tr["status"] in ("T2_HIT", "SL_HIT"):
        if direction:
            risk = max(ref_tf["atr"] * 1.5, spot * (0.004 if is_crypto else 0.0012))
            if direction == "BUY":
                sl = spot - risk
                t1 = spot + risk * 1.4
                t2 = spot + risk * 2.2
            else:
                sl = spot + risk
                t1 = spot - risk * 1.4
                t2 = spot - risk * 2.2

            strike = round(spot / asset["step"]) * asset["step"]
            tf_str = "+".join(active_tfs[:3])

            if is_crypto:
                if direction == "BUY":
                    headline = f"🟢 BUY ON COINDCX ({tf_str} Bullish)"
                    detail = f"₹{spot:,.2f} par Buy karein → Target ₹{t1:,.2f} se ₹{t2:,.2f} tak jayega. SL ₹{sl:,.2f} rakhein."
                else:
                    headline = f"🔴 SELL / AVOID ({tf_str} Bearish)"
                    detail = f"Market neeche ja raha hai (₹{spot:,.2f}). Naya Buy na karein, ₹{t1:,.2f} - ₹{t2:,.2f} support tak gir sakta hai."
            else:
                if direction == "BUY":
                    headline = f"🟢 CALL (CE) BUY — {aid} {int(strike)} CE"
                    detail = f"[{tf_str} UP] Spot ₹{spot:,.2f} se upar ₹{t1:,.2f} → ₹{t2:,.2f} tak jayega. Stop-Loss: ₹{sl:,.2f}"
                else:
                    headline = f"🔴 PUT (PE) BUY — {aid} {int(strike)} PE"
                    detail = f"[{tf_str} DOWN] Spot ₹{spot:,.2f} se neeche ₹{t1:,.2f} → ₹{t2:,.2f} tak girega. Stop-Loss: ₹{sl:,.2f}"

            tr = {
                "dir": direction,
                "headline": headline,
                "detail": detail,
                "tfs_used": tf_str,
                "entry": spot,
                "sl": sl,
                "t1": t1,
                "t2": t2,
                "status": "ACTIVE",
            }
            st.session_state.trades[aid] = tr
            st.session_state.logs.insert(0, f"[{get_ist_now().strftime('%H:%M:%S')}] {aid} ({tf_str}): {headline} @ ₹{spot:,.2f}")

    # Check Live Target / Stop-Loss Hits
    if tr:
        if (tr["dir"] == "BUY" and spot >= tr["t2"]) or (tr["dir"] == "SELL" and spot <= tr["t2"]):
            if tr["status"] in ("ACTIVE", "T1_HIT"):
                st.session_state.wins += 1
                st.session_state.beep = "win"
                st.session_state.logs.insert(0, f"[{get_ist_now().strftime('%H:%M:%S')}] 🎯 {aid} TARGET 2 HIT @ ₹{spot:,.2f}!")
            tr["status"] = "T2_HIT"
        elif ((tr["dir"] == "BUY" and spot >= tr["t1"]) or (tr["dir"] == "SELL" and spot <= tr["t1"])) and tr["status"] == "ACTIVE":
            tr["status"] = "T1_HIT"
            tr["sl"] = tr["entry"]  # Trail SL to Cost
            st.session_state.wins += 1
            st.session_state.beep = "win"
            st.session_state.logs.insert(0, f"[{get_ist_now().strftime('%H:%M:%S')}] ✅ {aid} TARGET 1 HIT @ ₹{spot:,.2f}! (SL Cost par shift)")
        elif ((tr["dir"] == "BUY" and spot <= tr["sl"]) or (tr["dir"] == "SELL" and spot >= tr["sl"])) and tr["status"] == "ACTIVE":
            tr["status"] = "SL_HIT"
            st.session_state.losses += 1
            st.session_state.beep = "loss"
            st.session_state.logs.insert(0, f"[{get_ist_now().strftime('%H:%M:%S')}] 🛑 {aid} STOP-LOSS HIT @ ₹{spot:,.2f}!")

    return {"spot": spot, "prev": prev, "src": src, "tfs": tfs, "trade": tr, "bull_list": bull_list, "bear_list": bear_list}


def render_card_html(asset, res):
    if "error" in res:
        return f"<div class='qp-card'><b style='color:#fbbf24;'>{res['error']}</b></div>"

    spot, prev, tr = res["spot"], res["prev"], res["trade"]
    chg = spot - prev
    chg_pct = (chg / prev * 100) if prev else 0
    chg_col = "#34d399" if chg >= 0 else "#fb7185"

    cls = "qp-card"
    status_badge = "SCANNING (WAIT)"
    badge_bg = "#334155"
    border_accent = "#64748b"

    if tr:
        if tr["status"] in ("T1_HIT", "T2_HIT"):
            cls += " qp-green"
            status_badge = "TARGET 2 HIT ✓" if tr["status"] == "T2_HIT" else "TARGET 1 HIT ✓"
            badge_bg = "#059669"
            border_accent = "#10b981"
        elif tr["status"] == "SL_HIT":
            cls += " qp-red"
            status_badge = "SL HIT ✕"
            badge_bg = "#dc2626"
            border_accent = "#ef4444"
        else:
            cls += " qp-buy" if tr["dir"] == "BUY" else " qp-sell"
            status_badge = f"ACTIVE · {tr['tfs_used']}"
            badge_bg = "#0284c7" if tr["dir"] == "BUY" else "#d97706"
            border_accent = "#38bdf8" if tr["dir"] == "BUY" else "#f59e0b"

    # Timeframe Pills (1m, 5m, 15m, 30m, 1D)
    tf_pills = ""
    for tf, _, _ in TIMEFRAMES:
        sig = res["tfs"].get(tf, {}).get("sig", "NEUTRAL")
        p_cls = "qp-bull" if sig == "BULLISH" else ("qp-bear" if sig == "BEARISH" else "qp-neut")
        arrow = "▲" if sig == "BULLISH" else ("▼" if sig == "BEARISH" else "•")
        tf_pills += f"<span class='qp-pill {p_cls}'>{tf} {arrow}</span>"

    if tr:
        action_block = (
            f"<div class='qp-action-box' style='border-left-color:{border_accent};'>"
            f"<div style='font-weight:800; font-size:13px; color:#ffffff; margin-bottom:2px;'>{tr['headline']}</div>"
            f"<div style='color:#cbd5e1; font-size:11.5px;'>{tr['detail']}</div>"
            f"<div class='qp-mono' style='display:flex; justify-content:space-between; margin-top:6px; padding-top:5px; border-top:1px solid rgba(148,163,184,0.2); font-size:11px;'>"
            f"<span><b style='color:#94a3b8;'>ENTRY:</b> ₹{tr['entry']:,.2f}</span>"
            f"<span><b style='color:#fb7185;'>SL:</b> ₹{tr['sl']:,.2f}</span>"
            f"<span><b style='color:#34d399;'>T1:</b> ₹{tr['t1']:,.2f}</span>"
            f"<span><b style='color:#6ee7b7;'>T2:</b> ₹{tr['t2']:,.2f}</span>"
            f"</div></div>"
        )
    else:
        action_block = (
            f"<div class='qp-action-box' style='border-left-color:#64748b;'>"
            f"<div style='font-weight:700; color:#94a3b8;'>⏳ ABHI KOI CLEAR TRADE NAHI (SIDEWAYS)</div>"
            f"<div style='color:#64748b; font-size:11px;'>Kam se kam {min_tf_match} timeframes ek direction mein aane ka wait karein.</div>"
            f"</div>"
        )

    return (
        f"<div class='{cls}'>"
        f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
        f"<div><span style='font-weight:800; font-size:15px; color:#fff;'>{asset['name']}</span> "
        f"<span style='font-size:10px; color:#94a3b8;'>({res['src']})</span></div>"
        f"<span style='background:{badge_bg}; color:#fff; font-size:10px; font-weight:800; padding:2px 7px; border-radius:5px;'>{status_badge}</span>"
        f"</div>"
        f"<div style='display:flex; justify-content:space-between; align-items:baseline; margin:4px 0 6px 0;'>"
        f"<span class='qp-mono' style='font-size:21px; font-weight:800; color:#ffffff;'>₹{spot:,.2f}</span>"
        f"<span class='qp-mono' style='font-size:12px; font-weight:700; color:{chg_col};'>{chg:+,.2f} ({chg_pct:+.2f}%)</span>"
        f"</div>"
        f"<div>{tf_pills}</div>"
        f"{action_block}"
        f"</div>"
    )


# ==========================================
# AUTO-REFRESH LIVE TERMINAL (NO PAGE BLINK)
# ==========================================
@st.fragment(run_every=8)
def live_dashboard():
    st.session_state.beep = None
    upstox_ltp = fetch_upstox_ltp(upstox_token)
    cdx_tickers = fetch_coindcx_tickers()

    fno_results = {a["id"]: process_asset(a, upstox_ltp, cdx_tickers) for a in FNO_ASSETS}
    crypto_results = {a["id"]: process_asset(a, upstox_ltp, cdx_tickers) for a in CRYPTO_ASSETS}
    st.session_state.logs = st.session_state.logs[:25]

    if audio_on and st.session_state.beep:
        freq = 920 if st.session_state.beep == "win" else 230
        components.html(
            f"<script>try{{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.connect(g);g.connect(c.destination);o.frequency.value={freq};g.gain.value=0.08;o.start();o.stop(c.currentTime+0.18);}}catch(_){{}}</script>",
            height=0,
        )

    # Summary Bar
    tot = st.session_state.wins + st.session_state.losses
    acc = f"{(st.session_state.wins / tot * 100):.1f}%" if tot > 0 else "--%"
    s1, s2, s3, s4 = st.columns(4)
    s1.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>TARGET HIT (GREEN)</div><div class='qp-mono' style='font-size:18px;font-weight:800;color:#34d399;'>{st.session_state.wins}</div></div>", unsafe_allow_html=True)
    s2.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>SL HIT (RED)</div><div class='qp-mono' style='font-size:18px;font-weight:800;color:#fb7185;'>{st.session_state.losses}</div></div>", unsafe_allow_html=True)
    s3.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>ACCURACY</div><div class='qp-mono' style='font-size:18px;font-weight:800;color:#38bdf8;'>{acc}</div></div>", unsafe_allow_html=True)
    s4.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>LAST AUTO-SYNC</div><div class='qp-mono' style='font-size:16px;font-weight:800;color:#fff;'>{get_ist_now().strftime('%I:%M:%S %p')}</div></div>", unsafe_allow_html=True)

    # TABS: F&O INDICES & COINDCX CRYPTO
    tab1, tab2, tab3 = st.tabs(["🇮🇳 NIFTY · BANKNIFTY · SENSEX (F&O)", "🪙 COINDCX CRYPTO LIVE (INR ₹)", "📜 LIVE TRADE LOGS"])

    with tab1:
        cols = st.columns(3)
        for idx, a in enumerate(FNO_ASSETS):
            with cols[idx]:
                st.markdown(render_card_html(a, fno_results[a["id"]]), unsafe_allow_html=True)

    with tab2:
        c_row1 = st.columns(3)
        for idx, a in enumerate(CRYPTO_ASSETS[:3]):
            with c_row1[idx]:
                st.markdown(render_card_html(a, crypto_results[a["id"]]), unsafe_allow_html=True)
        c_row2 = st.columns(2)
        for idx, a in enumerate(CRYPTO_ASSETS[3:]):
            with c_row2[idx]:
                st.markdown(render_card_html(a, crypto_results[a["id"]]), unsafe_allow_html=True)

    with tab3:
        if st.button("Reset Session Stats"):
            st.session_state.trades = {}
            st.session_state.wins = 0
            st.session_state.losses = 0
            st.session_state.logs = []
            st.rerun()
        if not st.session_state.logs:
            st.info("Abhi tak koi naya signal trigger nahi hua hai. Auto-scan chalu hai...")
        else:
            for log in st.session_state.logs:
                st.code(log, language=None)


live_dashboard()
