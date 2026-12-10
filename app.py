import os
import glob
import json
import time
import threading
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
# ULTRA-CLEAN ZERO-BLINK LIVE UI & CLICKABLE STATS CSS
# ==========================================
st.markdown("""
<style>
  .stApp { background-color: #060913; color: #e2e8f0; }
  .block-container { padding: 0.55rem 0.9rem 1.5rem 0.9rem !important; max-width: 1580px !important; }
  header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }

  /* KILL ALL STREAMLIT FADE / DIMMING / BLINKING */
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

  /* Top Clean Live Index Bar */
  .qp-topbar {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; background: #0b1120; border: 1px solid #1e293b;
    border-radius: 8px; padding: 8px 14px; margin-bottom: 10px;
  }
  .qp-idx-box {
    display: flex; align-items: center; gap: 8px;
    background: #0f172a; border: 1px solid #1e293b; border-radius: 6px; padding: 5px 11px;
  }

  /* Ultra-Slim Horizontal Trade Strip */
  .qp-strip {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 8px; border-radius: 8px; padding: 10px 14px; margin-bottom: 8px;
    border: 1.5px solid #1e293b; background: linear-gradient(90deg, #0f172a, #111827);
  }
  .qp-buy { border-color: #38bdf8; border-left: 5px solid #38bdf8; }
  .qp-sell { border-color: #f59e0b; border-left: 5px solid #f59e0b; background: linear-gradient(90deg, #0f172a, #1c1322); }
  .qp-green {
    border-color: #10b981 !important; border-left: 5px solid #10b981 !important;
    background: linear-gradient(90deg, rgba(6,78,59,0.95), rgba(4,120,87,0.78)) !important;
  }
  .qp-red {
    border-color: #ef4444 !important; border-left: 5px solid #ef4444 !important;
    background: linear-gradient(90deg, rgba(127,29,29,0.95), rgba(185,28,28,0.72)) !important;
  }
  .qp-wait { border-color: #334155; border-left: 5px solid #475569; }

  .qp-pill {
    display: inline-block; padding: 1px 6px; border-radius: 4px;
    font-size: 10px; font-weight: 800; margin-right: 2px;
  }
  .qp-bull { background: rgba(16,185,129,0.22); color: #34d399; border: 1px solid rgba(16,185,129,0.45); }
  .qp-bear { background: rgba(244,63,94,0.22); color: #fb7185; border: 1px solid rgba(244,63,94,0.45); }
  .qp-neut { background: rgba(51,65,85,0.45); color: #94a3b8; border: 1px solid #334155; }

  /* Clickable Filter Buttons Styled Like Stat Cards */
  div.stButton > button {
    width: 100% !important;
    background-color: #0f172a !important;
    color: #f8fafc !important;
    border: 1.5px solid #1e293b !important;
    border-radius: 8px !important;
    padding: 8px 10px !important;
    font-weight: 800 !important;
    font-size: 13px !important;
    transition: none !important;
  }
  div.stButton > button:hover {
    border-color: #38bdf8 !important;
    background-color: #131c31 !important;
  }
  div.stButton > button[kind="primary"] {
    background-color: #172554 !important;
    border: 1.5px solid #38bdf8 !important;
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.25) !important;
  }

  /* Professional Daily Audit Log Card */
  .qp-log-card {
    background: #0b1120;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 9px 14px;
    margin-bottom: 7px;
  }
  .qp-log-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
    gap: 8px;
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px solid #1e293b;
    font-size: 12px;
  }

  @keyframes pulseDot {
    0% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.35; transform: scale(0.85); }
    100% { opacity: 1; transform: scale(1); }
  }
  .live-dot {
    display: inline-block; width: 8px; height: 8px; border-radius: 50%;
    background: #10b981; margin-right: 6px; animation: pulseDot 1s infinite;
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
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "groww": "nifty", "step": 50, "stocks": NIFTY_STOCKS},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "groww": "nifty-bank", "step": 100, "stocks": BANKNIFTY_STOCKS},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "groww": "sp-bse-sensex", "step": 100, "stocks": SENSEX_STOCKS},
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


# ==========================================
# REFRESH-PROOF 24-HOUR PERSISTENT STORAGE
# Survives unlimited browser reloads until 12:00 AM IST!
# ==========================================
@st.cache_resource
def get_global_vault():
    return {
        "lock": threading.Lock(),
        "date": "",
        "active_trades": {},
        "daily_ledger": [],
    }


def _vault_filepath(date_str):
    return f"/tmp/quantpulse_trades_{date_str}.json"


def load_daily_vault():
    vault = get_global_vault()
    today_str = get_ist_now().strftime("%Y-%m-%d")

    with vault["lock"]:
        if vault["date"] != today_str:
            # Clean up previous day's files automatically after midnight 12:00 AM
            for old_f in glob.glob("/tmp/quantpulse_trades_*.json"):
                if today_str not in old_f:
                    try:
                        os.remove(old_f)
                    except Exception:
                        pass

            vault["date"] = today_str
            vault["active_trades"] = {}
            vault["daily_ledger"] = []

            # Restore from disk if exists for today
            fpath = _vault_filepath(today_str)
            if os.path.exists(fpath):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        saved = json.load(f)
                        vault["active_trades"] = saved.get("active_trades", {})
                        vault["daily_ledger"] = saved.get("daily_ledger", [])
                except Exception:
                    pass

        # Re-link active_trades references to exact objects inside daily_ledger
        for aid, tr in list(vault["active_trades"].items()):
            tid = tr.get("uid")
            for item in vault["daily_ledger"]:
                if item.get("uid") == tid:
                    vault["active_trades"][aid] = item
                    break

    return vault, today_str


def save_daily_vault(vault):
    today_str = vault["date"]
    if not today_str:
        return
    fpath = _vault_filepath(today_str)
    tmp_path = f"{fpath}.tmp"
    try:
        with vault["lock"]:
            payload = {
                "date": today_str,
                "active_trades": vault["active_trades"],
                "daily_ledger": vault["daily_ledger"],
            }
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f)
            os.replace(tmp_path, fpath)
    except Exception:
        pass


def http_json(url, headers=None, timeout=2.5):
    default_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
        "Accept": "application/json,text/plain,*/*",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }
    if headers:
        default_headers.update(headers)
    req = urllib.request.Request(url, headers=default_headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ==========================================
# SYNCHRONIZED 3-INDEX LIVE SPOT ENGINE
# ==========================================
def fetch_nse_direct_ltp():
    try:
        data = http_json(
            f"https://www.nseindia.com/api/allIndices?_={int(time.time() * 1000)}",
            headers={"Referer": "https://www.nseindia.com/market-data/live-equity-market"},
            timeout=2.0,
        )
        out = {}
        for item in data.get("data", []):
            idx = item.get("index")
            if idx == "NIFTY 50":
                out["NIFTY"] = (float(item["last"]), float(item["previousClose"]))
            elif idx == "NIFTY BANK":
                out["BANKNIFTY"] = (float(item["last"]), float(item["previousClose"]))
        return out
    except Exception:
        return {}


def fetch_groww_instant_spot(groww_slug):
    try:
        ts = int(time.time() * 1000)
        url = f"https://groww.in/v1/api/stocks_data/v1/accord_points/exchange/NSE/segment/CASH/latest_indices_ohlc/{groww_slug}?_={ts}"
        data = http_json(url, timeout=2.0)
        ltp = float(data.get("ltp") or data.get("close") or 0)
        prev = float(data.get("close") or ltp)
        return ltp, prev
    except Exception:
        return 0.0, 0.0


def fetch_yahoo_instant_spot(yf_symbol):
    try:
        ts = int(time.time() * 1000)
        url = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yf_symbol)}?interval=1m&range=1d&_={ts}"
        res = http_json(url, timeout=2.2)["chart"]["result"][0]["meta"]
        spot = float(res.get("regularMarketPrice") or 0)
        prev = float(res.get("chartPreviousClose") or res.get("previousClose") or spot)
        return spot, prev
    except Exception:
        return 0.0, 0.0


def get_synchronized_spots():
    spots = {}
    sync_ts = get_ist_now().strftime("%I:%M:%S %p")
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as ex:
        f_nse = ex.submit(fetch_nse_direct_ltp)
        f_groww = {a["id"]: ex.submit(fetch_groww_instant_spot, a["groww"]) for a in FNO_ASSETS}
        f_yf = {a["id"]: ex.submit(fetch_yahoo_instant_spot, a["yf"]) for a in FNO_ASSETS}

        nse_res = f_nse.result()

        for a in FNO_ASSETS:
            aid = a["id"]
            g_spot, g_prev = f_groww[aid].result()
            yf_spot, yf_prev = f_yf[aid].result()

            if aid in nse_res and nse_res[aid][0] > 0:
                spots[aid] = (nse_res[aid][0], nse_res[aid][1], "NSE LIVE", sync_ts)
            elif g_spot > 0:
                spots[aid] = (g_spot, yf_prev if yf_prev > 0 else g_prev, "FAST LIVE", sync_ts)
            elif yf_spot > 0:
                spots[aid] = (yf_spot, yf_prev, "AUTO LIVE", sync_ts)
    return spots, sync_ts


# ==========================================
# BACKGROUND CANDLES & STOCKS (TTL 12s)
# ==========================================
@st.cache_data(ttl=12, show_spinner=False)
def fetch_candles_cached(yf_symbol, interval, rng):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yf_symbol)}?interval={interval}&range={rng}"
        res = http_json(url, timeout=3.5)["chart"]["result"][0]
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
    e50 = calc_ema(closes, 50)[-1]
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
    spot, prev, c5 = fetch_candles_cached(sym, "5m", "5d")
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


@st.cache_data(ttl=12, show_spinner=False)
def scan_all_constituent_stocks():
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(analyze_single_stock_silent, s) for s in ALL_BACKEND_STOCKS]
        for f in concurrent.futures.as_completed(futs):
            sym, sig = f.result()
            results[sym] = sig
    return results


# ==========================================
# SESSION UI PREFERENCES ONLY
# ==========================================
if "beep" not in st.session_state:
    st.session_state.beep = None
if "log_filter" not in st.session_state:
    st.session_state.log_filter = "ALL"

# Load Refresh-Proof Persistent Vault
vault, today_str = load_daily_vault()

# ==========================================
# COMPACT CLEAN HEADER
# ==========================================
mkt_open, mkt_text = is_indian_market_open()

c1, c2, c3 = st.columns([3.8, 1.5, 0.9])
with c1:
    badge_col = "#34d399" if mkt_open else "#fbbf24"
    st.markdown(
        f"#### <span class='live-dot'></span>QuantPulse Pro <span style='font-size:11px; color:{badge_col}; background:rgba(16,185,129,0.12); padding:2px 8px; border-radius:10px; border:1px solid {badge_col};'>NSE/BSE: {mkt_text}</span>",
        unsafe_allow_html=True,
    )
with c2:
    min_tf_match = st.selectbox("TF Match", [2, 3, 4], index=1, format_func=lambda x: f"Min {x}/5 TF + Stocks Sync", label_visibility="collapsed")
with c3:
    audio_on = st.toggle("🔔 Sound", value=True)


# ==========================================
# CORE SCANNER: SYNCHRONIZED 3-INDEX ENGINE
# ==========================================
def process_asset(asset, live_spots, stock_signals, sync_ts, vault):
    aid = asset["id"]
    c_spot, c_prev, c1m = fetch_candles_cached(asset["yf"], "1m", "1d")

    if aid in live_spots:
        spot, prev, feed_src, tick_t = live_spots[aid]
        if prev <= 0:
            prev = c_prev
    else:
        spot, prev, feed_src, tick_t = c_spot, c_prev, "AUTO LIVE", sync_ts

    tfs = {}
    for tf_label, yf_int, yf_rng in TIMEFRAMES:
        c_tf = [dict(x) for x in c1m] if tf_label == "1m" else [dict(x) for x in fetch_candles_cached(asset["yf"], yf_int, yf_rng)[2]]
        if c_tf:
            if spot > 0:
                c_tf[-1]["c"] = spot
                c_tf[-1]["h"] = max(c_tf[-1]["h"], spot)
                c_tf[-1]["l"] = min(c_tf[-1]["l"], spot)
            an = analyze_tf(c_tf)
            if an:
                tfs[tf_label] = an

    if spot <= 0 or not tfs:
        return {"error": f"{asset['name']}: Connecting live feed..."}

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

    changed = False
    tr = vault["active_trades"].get(aid)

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
            "uid": f"{aid}_{int(time.time() * 1000)}",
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
        with vault["lock"]:
            vault["active_trades"][aid] = tr
            vault["daily_ledger"].insert(0, tr)
        changed = True

    # Real-Time Check for Target 1, Target 2, or Stop-Loss Hit
    if tr and tr["status"] in ("ACTIVE", "T1_HIT"):
        now_hit_t = get_ist_now().strftime("%I:%M:%S %p")
        if (tr["dir"] == "BUY" and spot >= tr["t2"]) or (tr["dir"] == "SELL" and spot <= tr["t2"]):
            with vault["lock"]:
                if tr["t1_hit_price"] is None:
                    tr["t1_hit_price"] = spot
                    tr["t1_hit_time"] = now_hit_t
                tr["status"] = "T2_HIT"
                tr["exit_price"] = spot
                tr["close_time"] = now_hit_t
            st.session_state.beep = "win"
            changed = True
        elif ((tr["dir"] == "BUY" and spot >= tr["t1"]) or (tr["dir"] == "SELL" and spot <= tr["t1"])) and tr["status"] == "ACTIVE":
            with vault["lock"]:
                tr["status"] = "T1_HIT"
                tr["t1_hit_price"] = spot
                tr["t1_hit_time"] = now_hit_t
                tr["exit_price"] = spot
                tr["sl"] = tr["entry"]
            st.session_state.beep = "win"
            changed = True
        elif (tr["dir"] == "BUY" and spot <= tr["sl"]) or (tr["dir"] == "SELL" and spot >= tr["sl"]):
            with vault["lock"]:
                if tr["status"] == "T1_HIT":
                    tr["close_time"] = now_hit_t
                else:
                    tr["status"] = "SL_HIT"
                    tr["exit_price"] = spot
                    tr["close_time"] = now_hit_t
                    st.session_state.beep = "loss"
            changed = True

    if changed:
        save_daily_vault(vault)

    return {"spot": spot, "prev": prev, "tfs": tfs, "trade": tr, "breadth": breadth_tag, "src": feed_src, "tick_t": tick_t}


def render_slim_strip(asset, res):
    if "error" in res:
        return f"<div class='qp-strip qp-wait'><span style='color:#fbbf24; font-size:12px;'>{res['error']}</span></div>"

    spot, prev, tr, breadth, tick_t = res["spot"], res["prev"], res["trade"], res["breadth"], res["tick_t"]
    chg = spot - prev
    chg_pct = (chg / prev * 100) if prev else 0
    chg_col = "#34d399" if chg >= 0 else "#fb7185"

    strip_cls = "qp-strip "
    badge_txt = f"WAIT · {tick_t}"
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
            badge_txt = f"LIVE · {tr['tfs_used']} · {tick_t}"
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
        t1_note = f" <span style='color:#a7f3d0;'>[✓ ₹{tr['t1_hit_price']:,.2f}]</span>" if tr["t1_hit_price"] else ""
        t2_note = f" <span style='color:#6ee7b7;'>[✓ ₹{tr['exit_price']:,.2f}]</span>" if tr["status"] == "T2_HIT" else ""
        sl_note = f" <span style='color:#fecaca;'>[✕ ₹{tr['exit_price']:,.2f}]</span>" if tr["status"] == "SL_HIT" else ""

        trade_html = (
            f"<div style='display:flex; align-items:center; gap:10px; flex-wrap:wrap;'>"
            f"<span style='font-weight:900; font-size:13.5px; color:#ffffff;'>{tr['title']}</span>"
            f"<span class='qp-mono' style='font-size:12px; color:#e2e8f0;'>"
            f"<b>ENTRY:</b> ₹{tr['entry']:,.2f} &nbsp;|&nbsp; "
            f"<span style='color:#34d399;'><b>T1:</b> ₹{tr['t1']:,.2f}{t1_note}</span> &nbsp;|&nbsp; "
            f"<span style='color:#10b981;'><b>T2:</b> ₹{tr['t2']:,.2f}{t2_note}</span> &nbsp;|&nbsp; "
            f"<span style='color:#fb7185;'><b>SL:</b> ₹{tr['sl']:,.2f}{sl_note}</span>"
            f"</span></div>"
        )
    else:
        trade_html = f"<span style='color:#94a3b8; font-size:12px;'>Scanning multi-timeframe & constituent stock alignment...</span>"

    return (
        f"<div class='{strip_cls}'>"
        f"<div style='display:flex; align-items:center; gap:9px; flex-wrap:wrap;'>"
        f"<span style='font-weight:900; font-size:14px; color:#f8fafc; min-width:95px;'>{asset['name']}</span>"
        f"<span class='qp-mono' style='font-weight:800; font-size:14px; color:#ffffff;'>₹{spot:,.2f}</span>"
        f"<span class='qp-mono' style='font-size:11.5px; font-weight:700; color:{chg_col};'>({chg:+.2f} / {chg_pct:+.2f}%)</span>"
        f"<div>{tf_pills}</div>{breadth_html}"
        f"</div>"
        f"{trade_html}"
        f"<span style='background:{badge_bg}; color:#fff; font-size:10.5px; font-weight:800; padding:3px 9px; border-radius:5px; white-space:nowrap;'>{badge_txt}</span>"
        f"</div>"
    )


# ==========================================
# 1.5-SECOND ZERO-LAG LIVE FRAGMENT
# ==========================================
@st.fragment(run_every=1.5)
def render_live_scanner():
    vault, today_str = load_daily_vault()
    live_spots, sync_ts = get_synchronized_spots()
    stock_signals = scan_all_constituent_stocks()

    # Synchronized Top Live Bar for all 3 Indices
    idx_cards = ""
    for a in FNO_ASSETS:
        if a["id"] in live_spots:
            sp, pr, src_b, _ = live_spots[a["id"]]
            df = sp - pr
            pct = (df / pr * 100) if pr else 0
            col = "#34d399" if df >= 0 else "#fb7185"
            idx_cards += (
                f"<div class='qp-idx-box'>"
                f"<span style='font-weight:800; font-size:12px; color:#cbd5e1;'>{a['name']}</span>"
                f"<span class='qp-mono' style='font-weight:900; font-size:13.5px; color:#fff;'>₹{sp:,.2f}</span>"
                f"<span class='qp-mono' style='font-size:11px; font-weight:700; color:{col};'>{df:+.2f} ({pct:+.2f}%)</span>"
                f"</div>"
            )

    st.markdown(
        f"<div class='qp-topbar'>"
        f"<div style='display:flex; gap:8px; flex-wrap:wrap;'>{idx_cards}</div>"
        f"<div class='qp-mono' style='font-size:11.5px; color:#94a3b8;'>"
        f"<span style='color:#10b981; font-weight:800;'>● 3-INDEX SYNC LIVE</span> &nbsp;|&nbsp; Time: <b style='color:#f8fafc;'>{sync_ts} IST</b> &nbsp;|&nbsp; <span style='color:#38bdf8;'>🔒 24H Saved ({today_str})</span>"
        f"</div></div>",
        unsafe_allow_html=True,
    )

    strips_html = ""
    for a in FNO_ASSETS:
        res = process_asset(a, live_spots, stock_signals, sync_ts, vault)
        strips_html += render_slim_strip(a, res)
    st.markdown(strips_html, unsafe_allow_html=True)

    # Read from Refresh-Proof Persistent Ledger
    ledger = list(vault["daily_ledger"])
    win_items = [x for x in ledger if x["status"] in ("T1_HIT", "T2_HIT")]
    loss_items = [x for x in ledger if x["status"] == "SL_HIT"]
    active_items = [x for x in ledger if x["status"] == "ACTIVE"]

    # Interactive Touch Filter Buttons
    cur_f = st.session_state.log_filter
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if st.button(f"📋 TODAY'S SETUPS: {len(ledger)}", type="primary" if cur_f == "ALL" else "secondary", use_container_width=True):
            st.session_state.log_filter = "ALL"
    with b2:
        if st.button(f"🟢 TARGETS HIT ✓: {len(win_items)}", type="primary" if cur_f == "WIN" else "secondary", use_container_width=True):
            st.session_state.log_filter = "WIN"
    with b3:
        if st.button(f"🔴 STOP-LOSS HIT ✕: {len(loss_items)}", type="primary" if cur_f == "LOSS" else "secondary", use_container_width=True):
            st.session_state.log_filter = "LOSS"
    with b4:
        if st.button(f"🔵 LIVE RUNNING: {len(active_items)}", type="primary" if cur_f == "ACTIVE" else "secondary", use_container_width=True):
            st.session_state.log_filter = "ACTIVE"

    if cur_f == "WIN":
        filtered_list = win_items
        sec_title = f"🟢 TARGETS HIT RECORD TODAY ({today_str}) — {len(win_items)} TRADES"
    elif cur_f == "LOSS":
        filtered_list = loss_items
        sec_title = f"🔴 STOP-LOSS HIT RECORD TODAY ({today_str}) — {len(loss_items)} TRADES"
    elif cur_f == "ACTIVE":
        filtered_list = active_items
        sec_title = f"🔵 LIVE RUNNING TRADES — {len(active_items)} TRADES"
    else:
        filtered_list = ledger
        sec_title = f"📋 ALL TODAY'S TRADES & HIT LOG ({today_str}) — SAVED TILL 12:00 AM IST"

    st.markdown(f"<div style='font-size:12px; font-weight:800; color:#cbd5e1; margin:10px 0 6px 2px;'>{sec_title}</div>", unsafe_allow_html=True)

    if filtered_list:
        log_html = ""
        for item in filtered_list:
            is_win = item["status"] in ("T1_HIT", "T2_HIT")
            is_loss = item["status"] == "SL_HIT"
            st_col = "#10b981" if is_win else ("#ef4444" if is_loss else "#38bdf8")
            badge_txt = (
                f"{item['status']} ✓ @ ₹{item['exit_price']:,.2f} ({item['close_time']})" if is_win else
                (f"SL HIT ✕ @ ₹{item['exit_price']:,.2f} ({item['close_time']})" if is_loss else "ACTIVE · Running Live...")
            )

            log_html += (
                f"<div class='qp-log-card' style='border-left: 5px solid {st_col};'>"
                f"<div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;'>"
                f"<span style='font-size:13px; font-weight:900; color:#ffffff;'>{item['title']}</span>"
                f"<span style='background:{st_col}22; color:{st_col}; border:1px solid {st_col}; padding:2px 8px; border-radius:5px; font-size:11px; font-weight:800;'>{badge_txt}</span>"
                f"</div>"
                f"<div class='qp-log-grid qp-mono'>"
                f"<div><span style='color:#64748b;'>ENTRY TIME:</span> <b style='color:#e2e8f0;'>{item['time']}</b></div>"
                f"<div><span style='color:#64748b;'>ENTRY PRICE:</span> <b style='color:#ffffff;'>₹{item['entry']:,.2f}</b></div>"
                f"<div><span style='color:#64748b;'>TARGET 1:</span> <b style='color:#34d399;'>₹{item['t1']:,.2f}</b></div>"
                f"<div><span style='color:#64748b;'>TARGET 2:</span> <b style='color:#10b981;'>₹{item['t2']:,.2f}</b></div>"
                f"<div><span style='color:#64748b;'>STOP-LOSS:</span> <b style='color:#fb7185;'>₹{item['sl']:,.2f}</b></div>"
                f"<div><span style='color:#64748b;'>HIT TIME:</span> <b style='color:{st_col};'>{item['close_time'] or 'Running...'}</b></div>"
                f"</div></div>"
            )
        st.markdown(log_html, unsafe_allow_html=True)
    else:
        st.markdown(
            "<div style='background:#0b1120; border:1px dashed #334155; border-radius:8px; padding:14px; text-align:center; color:#64748b; font-size:12px;'>"
            "Is category mein abhi tak koi trade record nahi hai."
            "</div>",
            unsafe_allow_html=True,
        )

    if audio_on and st.session_state.beep:
        freq = 880 if st.session_state.beep == "win" else 320
        st.session_state.beep = None
        components.html(
            f"""<script>
            try {{
                const ctx = new (window.AudioContext || window.webkitAudioContext)();
                const osc = ctx.createOscillator();
                osc.type = 'sine'; osc.frequency.setValueAtTime({freq}, ctx.currentTime);
                osc.connect(ctx.destination); osc.start(); osc.stop(ctx.currentTime + 0.25);
            }} catch(e) {{}}
            </script>""",
            height=0,
        )


render_live_scanner()
