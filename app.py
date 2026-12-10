import json
import time
import concurrent.futures
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="QuantPulse Pro — Live NIFTY · BANK NIFTY · SENSEX",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# ZERO-BLINK SMOOTH LIVE UI & SLIM STRIPS
# ==========================================
st.markdown("""
<style>
  .stApp { background-color: #060913; color: #e2e8f0; }
  .block-container { padding: 0.5rem 0.85rem 1.5rem 0.85rem !important; max-width: 1580px !important; }
  header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }

  /* KILL STREAMLIT RERUN DIMMING / FLICKER COMPLETELY */
  [data-testid="stAppViewBlockContainer"],
  [data-testid="stVerticalBlock"],
  [data-testid="stFragment"],
  .element-container, .stMarkdown {
    opacity: 1 !important;
    transition: none !important;
    filter: none !important;
  }
  [data-testid="stStatusWidget"] { display: none !important; }

  .qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }

  /* Ultra-Slim Horizontal Trade Strip */
  .qp-strip {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 8px; border-radius: 8px; padding: 9px 13px; margin-bottom: 7px;
    border: 1.5px solid #1e293b; background: linear-gradient(90deg, #0f172a, #111827);
  }
  .qp-buy { border-color: #38bdf8; border-left: 5px solid #38bdf8; }
  .qp-sell { border-color: #f59e0b; border-left: 5px solid #f59e0b; background: linear-gradient(90deg, #0f172a, #1c1322); }
  .qp-green {
    border-color: #10b981 !important; border-left: 5px solid #10b981 !important;
    background: linear-gradient(90deg, rgba(6,78,59,0.94), rgba(4,120,87,0.75)) !important;
  }
  .qp-red {
    border-color: #ef4444 !important; border-left: 5px solid #ef4444 !important;
    background: linear-gradient(90deg, rgba(127,29,29,0.94), rgba(185,28,28,0.70)) !important;
  }
  .qp-wait { border-color: #334155; border-left: 5px solid #475569; }

  .qp-pill {
    display: inline-block; padding: 1px 5px; border-radius: 4px;
    font-size: 10px; font-weight: 800; margin-right: 2px;
  }
  .qp-bull { background: rgba(16,185,129,0.22); color: #34d399; border: 1px solid rgba(16,185,129,0.45); }
  .qp-bear { background: rgba(244,63,94,0.22); color: #fb7185; border: 1px solid rgba(244,63,94,0.45); }
  .qp-neut { background: rgba(51,65,85,0.45); color: #94a3b8; border: 1px solid #334155; }
  .qp-stat { background: #0f172a; border: 1px solid #1e293b; border-radius: 7px; padding: 6px 10px; text-align: center; }
  
  @keyframes pulseDot {
    0% { opacity: 1; } 50% { opacity: 0.3; } 100% { opacity: 1; }
  }
  .live-dot {
    display: inline-block; width: 8px; height: 8px; border-radius: 50%;
    background: #10b981; margin-right: 5px; animation: pulseDot 1.4s infinite;
  }
</style>
""", unsafe_allow_html=True)

# ==========================================
# SILENT BACKEND CONSTITUENT STOCKS
# ==========================================
NIFTY_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "TCS.NS",
    "ITC.NS", "LT.NS", "BHARTIARTL.NS", "SBIN.NS", "AXISBANK.NS",
    "KOTAKBANK.NS", "HINDUNILVR.NS", "BAJFINANCE.NS", "M&M.NS", "SUNPHARMA.NS",
    "MARUTI.NS", "TATAMOTORS.NS", "NTPC.NS", "TITAN.NS", "ULTRACEMCO.NS",
    "TATASTEEL.NS", "POWERGRID.NS", "ADANIENT.NS", "ASIANPAINT.NS", "HCLTECH.NS"
]

BANKNIFTY_STOCKS = [
    "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS",
    "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS", "FEDERALBNK.NS", "AUBANK.NS",
    "CANBK.NS", "IDFCFIRSTB.NS"
]

SENSEX_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "TCS.NS",
    "ITC.NS", "LT.NS", "BHARTIARTL.NS", "SBIN.NS", "AXISBANK.NS",
    "KOTAKBANK.NS", "HINDUNILVR.NS", "BAJFINANCE.NS", "M&M.NS", "SUNPHARMA.NS"
]

ALL_BACKEND_STOCKS = sorted(list(set(NIFTY_STOCKS + BANKNIFTY_STOCKS + SENSEX_STOCKS)))

FNO_ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "step": 50, "stocks": NIFTY_STOCKS},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "step": 100, "stocks": BANKNIFTY_STOCKS},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "step": 100, "stocks": SENSEX_STOCKS},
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
        return False, "Weekend (Closed)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "LIVE (9:15 AM - 3:30 PM)"
    elif mins < 555:
        return False, "Pre-Open (Starts 9:15 AM)"
    return False, "Closed (3:30 PM Over)"


def http_json(url, headers=None, timeout=4):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ==========================================
# LIVE DATA FETCHERS (UPSTOX + YAHOO)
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


@st.cache_data(ttl=5, show_spinner=False)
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
# TECHNICAL INDICATORS & SILENT STOCK ENGINE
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
    fib50 = sl + rng * 0.5

    res_lvl = max(c["h"] for c in candles[-15:-1]) if len(candles) > 15 else sh
    sup_lvl = min(c["l"] for c in candles[-15:-1]) if len(candles) > 15 else sl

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
    if last["c"] >= res_lvl * 0.999:
        bull_pts += 1
    elif last["c"] <= sup_lvl * 1.001:
        bear_pts += 1
    if 52 < rsi < 78:
        bull_pts += 1
    elif 22 < rsi < 48:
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

    return {"atr": atr, "sig": sig}


def analyze_single_stock_silent(sym):
    spot, prev, c5 = fetch_candles(sym, "5m", "5d")
    if spot <= 0 or len(c5) < 15:
        return sym, "NEUTRAL"
    res = analyze_tf(c5)
    if not res:
        return sym, "NEUTRAL"
    if res["sig"] == "BULLISH" and spot >= prev * 0.998:
        return sym, "BULLISH"
    elif res["sig"] == "BEARISH" and spot <= prev * 1.002:
        return sym, "BEARISH"
    return sym, "NEUTRAL"


@st.cache_data(ttl=6, show_spinner=False)
def scan_all_constituent_stocks():
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(analyze_single_stock_silent, s) for s in ALL_BACKEND_STOCKS]
        for f in concurrent.futures.as_completed(futs):
            sym, sig = f.result()
            results[sym] = sig
    return results


# ==========================================
# FULL-DAY PERSISTENT STATE (AUTO-RESETS NEXT DAY)
# ==========================================
today_str = get_ist_now().strftime("%Y-%m-%d")

if "trade_date" not in st.session_state or st.session_state.trade_date != today_str:
    st.session_state.trade_date = today_str
    st.session_state.active_trades = {}
    st.session_state.daily_ledger = []
    st.session_state.beep = None

# ==========================================
# COMPACT TOP HEADER
# ==========================================
mkt_open, mkt_text = is_indian_market_open()

c1, c2, c3, c4 = st.columns([2.7, 2.1, 1.3, 0.9])
with c1:
    badge_col = "#34d399" if mkt_open else "#fbbf24"
    st.markdown(
        f"#### <span class='live-dot'></span>QuantPulse Pro <span style='font-size:11px; color:{badge_col}; background:rgba(16,185,129,0.12); padding:2px 8px; border-radius:10px; border:1px solid {badge_col};'>NSE/BSE: {mkt_text}</span>",
        unsafe_allow_html=True,
    )
with c2:
    upstox_token = st.text_input("Upstox", type="password", label_visibility="collapsed", placeholder="Optional: Upstox Token (Blank = Free Auto Live)")
with c3:
    min_tf_match = st.selectbox("TF Match", [2, 3, 4], index=1, format_func=lambda x: f"Min {x}/5 TF + Stocks Sync", label_visibility="collapsed")
with c4:
    audio_on = st.toggle("🔔 Sound", value=True)


# ==========================================
# CORE SCANNER: STOCKS BREADTH + INDEX S&R
# ==========================================
def process_asset(asset, upstox_ltp, stock_signals):
    aid = asset["id"]
    spot, prev, c1m = fetch_candles(asset["yf"], "1m", "1d")

    if aid in upstox_ltp and upstox_ltp[aid] > 0:
        spot = upstox_ltp[aid]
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
        return {"error": f"{asset['name']}: Connecting live feed..."}

    # Silent Backend Stock Breadth
    const_stocks = asset["stocks"]
    b_cnt = sum(1 for s in const_stocks if stock_signals.get(s) == "BULLISH")
    s_cnt = sum(1 for s in const_stocks if stock_signals.get(s) == "BEARISH")
    tot = len(const_stocks)
    breadth_tag = f"Stocks: {b_cnt}▲ / {s_cnt}▼"

    if b_cnt > s_cnt and b_cnt >= int(tot * 0.32):
        stock_bias = "BUY"
    elif s_cnt > b_cnt and s_cnt >= int(tot * 0.32):
        stock_bias = "SELL"
    else:
        stock_bias = "SIDEWAYS"

    bull_list = [tf for tf, d in tfs.items() if d["sig"] == "BULLISH"]
    bear_list = [tf for tf, d in tfs.items() if d["sig"] == "BEARISH"]
    ref_tf = tfs.get("5m") or tfs.get("1m") or list(tfs.values())[0]

    direction = None
    active_tfs = []
    if len(bull_list) >= min_tf_match and len(bull_list) > len(bear_list) and stock_bias == "BUY":
        direction = "BUY"
        active_tfs = bull_list
    elif len(bear_list) >= min_tf_match and len(bear_list) > len(bull_list) and stock_bias == "SELL":
        direction = "SELL"
        active_tfs = bear_list

    tr = st.session_state.active_trades.get(aid)

    # Open New Trade Only When Previous Trade Is Closed (T2_HIT or SL_HIT)
    if (tr is None or tr["status"] in ("T2_HIT", "SL_HIT")) and direction:
        risk = max(ref_tf["atr"] * 1.4, spot * 0.0012)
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
        now_t = get_ist_now().strftime("%I:%M:%S %p")
        opt_type = "CE" if direction == "BUY" else "PE"

        tr = {
            "time": now_t,
            "asset": aid,
            "dir": direction,
            "title": f"BUY {aid} {int(strike)} {opt_type} ({tf_str})",
            "tfs_used": tf_str,
            "entry": spot,
            "sl": sl,
            "t1": t1,
            "t2": t2,
            "t1_hit_price": None,
            "t1_hit_time": None,
            "exit_price": None,
            "close_time": None,
            "status": "ACTIVE",
        }
        st.session_state.active_trades[aid] = tr
        st.session_state.daily_ledger.insert(0, tr)

    # Live Check for Target 1, Target 2, or Stop-Loss Hit with Exact Price & Time
    if tr and tr["status"] in ("ACTIVE", "T1_HIT"):
        now_hit_t = get_ist_now().strftime("%I:%M:%S %p")
        if (tr["dir"] == "BUY" and spot >= tr["t2"]) or (tr["dir"] == "SELL" and spot <= tr["t2"]):
            if tr["t1_hit_price"] is None:
                tr["t1_hit_price"] = spot
                tr["t1_hit_time"] = now_hit_t
            tr["status"] = "T2_HIT"
            tr["exit_price"] = spot
            tr["close_time"] = now_hit_t
            st.session_state.beep = "win"
        elif ((tr["dir"] == "BUY" and spot >= tr["t1"]) or (tr["dir"] == "SELL" and spot <= tr["t1"])) and tr["status"] == "ACTIVE":
            tr["status"] = "T1_HIT"
            tr["t1_hit_price"] = spot
            tr["t1_hit_time"] = now_hit_t
            tr["exit_price"] = spot
            tr["sl"] = tr["entry"]  # Trail SL to Cost
            st.session_state.beep = "win"
        elif (tr["dir"] == "BUY" and spot <= tr["sl"]) or (tr["dir"] == "SELL" and spot >= tr["sl"]):
            if tr["status"] == "T1_HIT":
                # T1 already booked, trailed SL closed at entry cost -> stays T1_HIT win
                tr["close_time"] = now_hit_t
            else:
                tr["status"] = "SL_HIT"
                tr["exit_price"] = spot
                tr["close_time"] = now_hit_t
                st.session_state.beep = "loss"

    return {"spot": spot, "prev": prev, "tfs": tfs, "trade": tr, "breadth": breadth_tag}


def render_slim_strip(asset, res):
    if "error" in res:
        return f"<div class='qp-strip qp-wait'><span style='color:#fbbf24; font-size:12px;'>{res['error']}</span></div>"

    spot, prev, tr, breadth = res["spot"], res["prev"], res["trade"], res["breadth"]
    chg = spot - prev
    chg_pct = (chg / prev * 100) if prev else 0
    chg_col = "#34d399" if chg >= 0 else "#fb7185"

    strip_cls = "qp-strip "
    badge_txt = "WAIT / SIDEWAYS"
    badge_bg = "#334155"

    if tr:
        if tr["status"] == "T2_HIT":
            strip_cls += "qp-green"
            badge_txt = f"T2 HIT ✓ @ ₹{tr['exit_price']:,.2f} ({tr['close_time']})"
            badge_bg = "#059669"
        elif tr["status"] == "T1_HIT":
            strip_cls += "qp-green"
            badge_txt = f"T1 HIT ✓ @ ₹{tr['t1_hit_price']:,.2f} ({tr['t1_hit_time']})"
            badge_bg = "#059669"
        elif tr["status"] == "SL_HIT":
            strip_cls += "qp-red"
            badge_txt = f"SL HIT ✕ @ ₹{tr['exit_price']:,.2f} ({tr['close_time']})"
            badge_bg = "#dc2626"
        else:
            strip_cls += "qp-buy" if tr["dir"] == "BUY" else "qp-sell"
            badge_txt = f"LIVE · {tr['tfs_used']}"
            badge_bg = "#0284c7" if tr["dir"] == "BUY" else "#d97706"
    else:
        strip_cls += "qp-wait"

    tf_pills = ""
    for tf, _, _ in TIMEFRAMES:
        sig = res["tfs"].get(tf, {}).get("sig", "NEUTRAL")
        p_cls = "qp-bull" if sig == "BULLISH" else ("qp-bear" if sig == "BEARISH" else "qp-neut")
        arr = "▲" if sig == "BULLISH" else ("▼" if sig == "BEARISH" else "•")
        tf_pills += f"<span class='qp-pill {p_cls}'>{tf}{arr}</span>"

    breadth_html = f"<span style='font-size:10px; color:#94a3b8; background:#020617; padding:2px 6px; border-radius:4px; border:1px solid #1e293b;'>{breadth}</span>"

    if tr:
        t1_note = f" <span style='color:#a7f3d0;'>[Hit @ ₹{tr['t1_hit_price']:,.2f}]</span>" if tr["t1_hit_price"] else ""
        t2_note = f" <span style='color:#6ee7b7;'>[Hit @ ₹{tr['exit_price']:,.2f}]</span>" if tr["status"] == "T2_HIT" else ""
        sl_note = f" <span style='color:#fecaca;'>[Hit @ ₹{tr['exit_price']:,.2f}]</span>" if tr["status"] == "SL_HIT" else ""

        trade_html = (
            f"<div style='display:flex; align-items:center; gap:10px; flex-wrap:wrap;'>"
            f"<span style='font-weight:900; font-size:13.5px; color:#ffffff;'>{tr['title']}</span>"
            f"<span class='qp-mono' style='font-size:12px; color:#e2e8f0;'>"
            f"<b>ENTRY:</b> ₹{tr['entry']:,.2f} &nbsp;|&nbsp; "
            f"<span style='color:#fca5a5;'><b>SL:</b> ₹{tr['sl']:,.2f}{sl_note}</span> &nbsp;|&nbsp; "
            f"<span style='color:#6ee7b7;'><b>T1:</b> ₹{tr['t1']:,.2f}{t1_note}</span> &nbsp;|&nbsp; "
            f"<span style='color:#34d399;'><b>T2:</b> ₹{tr['t2']:,.2f}{t2_note}</span>"
            f"</span></div>"
        )
    else:
        trade_html = "<span style='font-size:12px; color:#94a3b8; font-weight:600;'>Scanning constituent stocks & index S/R — Waiting for clean breakout</span>"

    return f"""
    <div class="{strip_cls}">
      <div style="display:flex; align-items:center; gap:8px; min-width:250px;">
        <span style="font-weight:900; font-size:14px; color:#f8fafc;">{asset['name']}</span>
        <span class="qp-mono" style="font-weight:800; font-size:14.5px; color:#ffffff;">₹{spot:,.2f}</span>
        <span class="qp-mono" style="font-size:11px; color:{chg_col};">({chg:+.1f} / {chg_pct:+.2f}%)</span>
      </div>
      <div>{tf_pills} {breadth_html}</div>
      <div>{trade_html}</div>
      <div>
        <span style="background:{badge_bg}; color:#fff; padding:3px 9px; border-radius:5px; font-size:10.5px; font-weight:900; letter-spacing:0.3px;">
          {badge_txt}
        </span>
      </div>
    </div>
    """


# ==========================================
# SEAMLESS LIVE TICKER (NO VISUAL REFRESH)
# ==========================================
@st.fragment(run_every=6)
def live_scanner_board():
    upstox_ltp = fetch_upstox_ltp(upstox_token)
    stock_signals = scan_all_constituent_stocks()
    fno_results = [(a, process_asset(a, upstox_ltp, stock_signals)) for a in FNO_ASSETS]

    ledger = st.session_state.daily_ledger
    total_given = len(ledger)
    targets_hit = sum(1 for x in ledger if x["status"] in ("T1_HIT", "T2_HIT"))
    sl_hit = sum(1 for x in ledger if x["status"] == "SL_HIT")
    running_cnt = sum(1 for x in ledger if x["status"] == "ACTIVE")
    closed_cnt = targets_hit + sl_hit
    acc = (targets_hit / closed_cnt * 100) if closed_cnt > 0 else 0.0

    # Build entire dashboard in one single HTML block so updates happen in-place without flicker
    html_parts = [f"""
    <div style="display:grid; grid-template-columns: repeat(6, 1fr); gap:8px; margin-bottom:10px;">
      <div class='qp-stat'><span style='font-size:10px;color:#94a3b8;'>TODAY TRADES</span><br><b class='qp-mono' style='font-size:15px;'>{total_given}</b></div>
      <div class='qp-stat'><span style='font-size:10px;color:#34d399;'>TARGET HIT ✓</span><br><b class='qp-mono' style='font-size:15px;color:#34d399;'>{targets_hit}</b></div>
      <div class='qp-stat'><span style='font-size:10px;color:#fb7185;'>SL HIT ✕</span><br><b class='qp-mono' style='font-size:15px;color:#fb7185;'>{sl_hit}</b></div>
      <div class='qp-stat'><span style='font-size:10px;color:#38bdf8;'>RUNNING</span><br><b class='qp-mono' style='font-size:15px;color:#38bdf8;'>{running_cnt}</b></div>
      <div class='qp-stat'><span style='font-size:10px;color:#fbbf24;'>ACCURACY</span><br><b class='qp-mono' style='font-size:15px;color:#fbbf24;'>{acc:.0f}%</b></div>
      <div class='qp-stat'><span style='font-size:10px;color:#94a3b8;'>LIVE TICKER</span><br><b class='qp-mono' style='font-size:13px;color:#34d399;'>{get_ist_now().strftime('%H:%M:%S')} IST</b></div>
    </div>
    """]

    for asset, res in fno_results:
        html_parts.append(render_slim_strip(asset, res))

    html_parts.append(f"""
    <div style='margin-top:12px; margin-bottom:6px; font-size:12px; font-weight:800; color:#cbd5e1;'>
      📋 TODAY'S FULL TRADE RECORD ({today_str}) — Total: {total_given} | Target Hit: {targets_hit} | SL Hit: {sl_hit}
    </div>
    """)

    if not ledger:
        html_parts.append(
            "<div style='padding:9px 12px; border-radius:7px; background:#0f172a; border:1px solid #1e293b; color:#64748b; font-size:12px;'>"
            "Aaj abhi tak koi trade generate nahi hua hai. Jaise hi constituent stocks aur index S/R match honge, har trade exact hit price ke saath yahan poora din save rahega.</div>"
        )
    else:
        for item in ledger:
            st_code = item["status"]
            if st_code == "T2_HIT":
                row_cls = "qp-strip qp-green"
                st_lbl = f"T2 HIT ✓ @ ₹{item['exit_price']:,.2f} ({item['close_time']})"
                b_col = "#059669"
            elif st_code == "T1_HIT":
                row_cls = "qp-strip qp-green"
                st_lbl = f"T1 HIT ✓ @ ₹{item['t1_hit_price']:,.2f} ({item['t1_hit_time']})"
                b_col = "#059669"
            elif st_code == "SL_HIT":
                row_cls = "qp-strip qp-red"
                st_lbl = f"SL HIT ✕ @ ₹{item['exit_price']:,.2f} ({item['close_time']})"
                b_col = "#dc2626"
            else:
                row_cls = "qp-strip qp-buy" if item["dir"] == "BUY" else "qp-strip qp-sell"
                st_lbl = "RUNNING LIVE ⏳"
                b_col = "#0284c7" if item["dir"] == "BUY" else "#d97706"

            html_parts.append(
                f"<div class='{row_cls}' style='padding:6px 11px; margin-bottom:4px;'>"
                f"<div class='qp-mono' style='font-size:11.5px; color:#e2e8f0;'>"
                f"<span style='color:#94a3b8;'>[{item['time']}]</span> &nbsp;"
                f"<b style='color:#fff; font-size:12.5px;'>{item['title']}</b> &nbsp;|&nbsp; "
                f"Entry: <b>₹{item['entry']:,.2f}</b> &nbsp;|&nbsp; "
                f"SL: <span style='color:#fca5a5;'>₹{item['sl']:,.2f}</span> &nbsp;|&nbsp; "
                f"T1: <span style='color:#6ee7b7;'>₹{item['t1']:,.2f}</span> &nbsp;|&nbsp; "
                f"T2: <span style='color:#34d399;'>₹{item['t2']:,.2f}</span>"
                f"</div>"
                f"<div><span style='background:{b_col}; color:#fff; padding:2px 8px; border-radius:4px; font-size:10px; font-weight:900;'>{st_lbl}</span></div>"
                f"</div>"
            )

    st.markdown("".join(html_parts), unsafe_allow_html=True)

    if audio_on and st.session_state.beep:
        freq = 880 if st.session_state.beep == "win" else 240
        st.session_state.beep = None
        components.html(
            f"<script>try{{const c=new(window.AudioContext||window.webkitAudioContext)();const o=c.createOscillator();o.frequency.value={freq};o.connect(c.destination);o.start();o.stop(c.currentTime+0.25);}}catch(e){{}}</script>",
            height=0,
        )


live_scanner_board()
