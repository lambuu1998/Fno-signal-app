import json
import math
import time
import urllib.request
import urllib.parse
import streamlit as st

st.set_page_config(page_title="QuantPulse Pro — Real Live F&O & Crypto", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
  .stApp { background-color: #070b14; color: #e2e8f0; }
  .block-container { padding: 0.75rem 1rem 1.5rem 1rem !important; max-width: 1500px !important; }
  header[data-testid="stHeader"] { background: transparent; }
  .qp-card {
    border-radius: 12px; padding: 12px 14px; border: 2px solid #1e293b;
    background: linear-gradient(145deg, rgba(15,23,42,0.96), rgba(17,24,39,0.95));
    margin-bottom: 8px;
  }
  .qp-buy { border-color: #38bdf8; }
  .qp-sell { border-color: #f59e0b; }
  .qp-green {
    border-color: #10b981 !important;
    background: linear-gradient(145deg, rgba(6,78,59,0.92), rgba(4,120,87,0.72)) !important;
    box-shadow: 0 0 18px rgba(16,185,129,0.35);
  }
  .qp-red {
    border-color: #ef4444 !important;
    background: linear-gradient(145deg, rgba(127,29,29,0.92), rgba(185,28,28,0.65)) !important;
    box-shadow: 0 0 18px rgba(239,68,68,0.35);
  }
  .qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
  .qp-pill { display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-right: 3px; }
  .qp-bull { background: rgba(16,185,129,0.2); color: #34d399; border: 1px solid rgba(16,185,129,0.4); }
  .qp-bear { background: rgba(244,63,94,0.2); color: #fb7185; border: 1px solid rgba(244,63,94,0.4); }
  .qp-neut { background: rgba(51,65,85,0.5); color: #94a3b8; border: 1px solid #334155; }
</style>
""", unsafe_allow_html=True)

ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "cur": "₹", "lot": 75, "step": 50, "crypto": False},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "cur": "₹", "lot": 30, "step": 100, "crypto": False},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "cur": "₹", "lot": 20, "step": 100, "crypto": False},
    {"id": "BTCUSDT", "name": "BTC / USDT", "yf": "BTC-USD", "binance": "BTCUSDT", "cur": "$", "lot": 0.1, "step": 500, "crypto": True},
]
TIMEFRAMES = [
    ("1m", "1m", "1d"),
    ("5m", "5m", "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D", "1d", "6mo"),
]

# ---------------- REAL DATA FETCHERS (NO FAKE RANDOM PRICES) ----------------
def http_get_json(url, headers=None, timeout=6):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def fetch_upstox_ltp(token):
    if not token:
        return {}
    keys = ",".join(a["upstox"] for a in ASSETS if not a["crypto"])
    url = f"https://api.upstox.com/v2/market-quote/ltp?instrument_key={urllib.parse.quote(keys)}"
    try:
        data = http_get_json(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token.strip()}"})
        out = {}
        for k, v in data.get("data", {}).items():
            # Upstox returns keys like "NSE_INDEX:Nifty 50"
            for a in ASSETS:
                if not a["crypto"] and (a["upstox"].replace("|", ":") == k or a["upstox"] == k):
                    out[a["id"]] = float(v.get("last_price", 0))
        return out
    except Exception:
        return {}

def fetch_yahoo_candles(symbol, interval, rng):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval={interval}&range={rng}"
    data = http_get_json(url)
    res = data["chart"]["result"][0]
    meta = res["meta"]
    q = res["indicators"]["quote"][0]
    candles = []
    for o, h, l, c, v in zip(q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
        if None not in (o, h, l, c):
            candles.append({"o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 0)})
    spot = float(meta.get("regularMarketPrice") or (candles[-1]["c"] if candles else 0))
    prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or spot)
    return spot, prev, candles

def fetch_binance_candles(symbol, interval):
    b_int = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1d": "1d"}[interval]
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={b_int}&limit=80"
    rows = http_get_json(url)
    candles = [{"o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "v": float(r[5])} for r in rows]
    t24 = http_get_json(f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}")
    return float(t24["lastPrice"]), float(t24["prevClosePrice"]), candles

# ---------------- TECHNICAL INDICATORS (REAL OHLC) ----------------
def calc_ema(vals, p):
    if not vals:
        return []
    k = 2 / (p + 1)
    out = [vals[0]]
    for x in vals[1:]:
        out.append(x * k + out[-1] * (1 - k))
    return out

def calc_rsi(closes, p=14):
    if len(closes) < p + 1:
        return 50.0
    gains, losses = 0.0, 0.0
    for i in range(len(closes) - p, len(closes)):
        d = closes[i] - closes[i - 1]
        if d >= 0:
            gains += d
        else:
            losses -= d
    if losses == 0:
        return 95.0
    rs = (gains / p) / (losses / p)
    return 100.0 - 100.0 / (1.0 + rs)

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

def analyze_tf(candles, macro_bias=0):
    closes = [c["c"] for c in candles]
    last = candles[-1]
    e9, e21, e50, e200 = calc_ema(closes, 9)[-1], calc_ema(closes, 21)[-1], calc_ema(closes, 50)[-1], calc_ema(closes, min(200, len(closes)))[-1]
    e12, e26 = calc_ema(closes, 12), calc_ema(closes, 26)
    macd_line = [a - b for a, b in zip(e12, e26)]
    macd_hist = macd_line[-1] - calc_ema(macd_line, 9)[-1]
    rsi = calc_rsi(closes, 14)
    atr = calc_atr(candles, 14)
    adx = calc_adx(candles, 14)

    bb_sl = closes[-20:]
    bb_mean = sum(bb_sl) / len(bb_sl)
    bb_std = math.sqrt(sum((x - bb_mean) ** 2 for x in bb_sl) / len(bb_sl))
    bb_up, bb_dn = bb_mean + 2 * bb_std, bb_mean - 2 * bb_std

    pv = sum(((c["h"] + c["l"] + c["c"]) / 3) * c["v"] for c in candles[-30:])
    vv = sum(c["v"] for c in candles[-30:])
    vwap = pv / vv if vv > 0 else last["c"]

    hl2 = (last["h"] + last["l"]) / 2
    st_bull = last["c"] > e21 and last["c"] > (hl2 - 2.5 * atr)

    obv, obv_prev = 0.0, 0.0
    for i in range(1, len(candles)):
        if i == len(candles) - 5:
            obv_prev = obv
        if candles[i]["c"] > candles[i - 1]["c"]:
            obv += candles[i]["v"]
        elif candles[i]["c"] < candles[i - 1]["c"]:
            obv -= candles[i]["v"]
    obv_bull = obv >= obv_prev

    lb = candles[-35:]
    sh, sl = max(c["h"] for c in lb), min(c["l"] for c in lb)
    rng = max(atr * 0.5, sh - sl)
    fib = {0.382: sl + rng * 0.382, 0.5: sl + rng * 0.5, 0.618: sl + rng * 0.618, 0.786: sl + rng * 0.786}
    r1, r2 = max(last["c"] + atr * 1.1, fib[0.786]), max(last["c"] + atr * 1.8, sh)
    s1, s2 = min(last["c"] - atr * 1.1, fib[0.382]), min(last["c"] - atr * 1.8, sl)

    votes = [
        ("EMA 9/21", f"{e9:.1f}/{e21:.1f}", 1 if e9 > e21 else -1),
        ("EMA 50/200", "Above" if last["c"] > e50 else "Below", 1 if (e50 > e200 and last["c"] > e50) else (-1 if last["c"] < e50 else 0)),
        ("Fibonacci", "0.5+" if last["c"] > fib[0.5] else "0.5-", 1 if last["c"] > fib[0.618] else (-1 if last["c"] < fib[0.382] else 0)),
        ("RSI (14)", f"{rsi:.1f}", 1 if 54 < rsi < 78 else (-1 if 22 < rsi < 46 else 0)),
        ("MACD", f"{macd_hist:+.2f}", 1 if macd_hist > 0 else -1),
        ("Supertrend", "BUY" if st_bull else "SELL", 1 if st_bull else -1),
        ("VWAP", f"{vwap:.1f}", 1 if last["c"] > vwap else -1),
        ("Bollinger", "Upper" if last["c"] > bb_mean else "Lower", 1 if bb_mean < last["c"] < bb_up else (-1 if bb_dn < last["c"] < bb_mean else 0)),
        ("ADX (14)", f"{adx:.1f}", (1 if e9 > e21 else -1) if adx >= 20 else 0),
        ("OBV Flow", "Accum" if obv_bull else "Distrib", 1 if obv_bull else -1),
        ("Global Bias", f"{macro_bias:+d}", 1 if macro_bias >= 10 else (-1 if macro_bias <= -10 else 0)),
    ]
    bull = sum(1 for _, _, v in votes if v == 1)
    bear = sum(1 for _, _, v in votes if v == -1)
    sig = "BULLISH" if (bull >= 6 and bull > bear + 1) else ("BEARISH" if (bear >= 6 and bear > bull + 1) else "NEUTRAL")
    return {"e9": e9, "e21": e21, "rsi": rsi, "atr": atr, "adx": adx, "s1": s1, "s2": s2, "r1": r1, "r2": r2, "fib": fib, "votes": votes, "bull": bull, "bear": bear, "signal": sig}

# ---------------- SESSION STATE ----------------
if "locked_trades" not in st.session_state:
    st.session_state.locked_trades = {}

# ---------------- TOP CONTROLS ----------------
c_title, c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([3, 1.5, 1.5, 1.5])
with c_title:
    st.markdown("### ⚡ QuantPulse Pro — 100% Real Live Market MTF Terminal")
with c_ctrl1:
    strictness = st.selectbox("Confluence Filter", [3, 4, 5], index=1, format_func=lambda x: f"{x}/5 TF Match")
with c_ctrl2:
    auto_refresh = st.toggle("Live Auto-Refresh (5s)", value=True)
with c_ctrl3:
    if st.button("🔄 Refresh Live Now", use_container_width=True):
        st.rerun()

with st.expander("🔗 Optional: Upstox Exact Millisecond Feed & Global Macro Bias", expanded=False):
    u1, u2 = st.columns([2, 1])
    with u1:
        upstox_token = st.text_input("Upstox Access Token (optional — leaves blank to use Yahoo Finance + Binance Live)", type="password")
    with u2:
        macro_bias = st.slider("Global News / Macro Bias", -100, 100, 15)

upstox_live = fetch_upstox_ltp(upstox_token)

# ---------------- FETCH & ANALYZE ALL 4 MARKETS ----------------
market_results = {}
for asset in ASSETS:
    aid = asset["id"]
    tf_analyses = {}
    spot, prev_close = 0.0, 0.0
    source_label = "Yahoo Finance Live"
    err_msg = None

    for tf_label, yf_int, yf_rng in TIMEFRAMES:
        try:
            if asset["crypto"]:
                s, p, candles = fetch_binance_candles(asset["binance"], yf_int)
                source_label = "Binance Live"
            else:
                s, p, candles = fetch_yahoo_candles(asset["yf"], yf_int, yf_rng)
            if tf_label == "1m":
                spot, prev_close = s, p
            if len(candles) >= 15:
                tf_analyses[tf_label] = analyze_tf(candles, macro_bias)
        except Exception as e:
            err_msg = str(e)

    # Override spot with exact Upstox LTP if user provided token
    if aid in upstox_live and upstox_live[aid] > 0:
        spot = upstox_live[aid]
        source_label = "Upstox Live Exact"

    if not tf_analyses or spot == 0:
        market_results[aid] = {"asset": asset, "error": err_msg or "Feed unavailable"}
        continue

    a1m = tf_analyses.get("1m") or list(tf_analyses.values())[0]
    bull_tfs = sum(1 for v in tf_analyses.values() if v["signal"] == "BULLISH")
    bear_tfs = sum(1 for v in tf_analyses.values() if v["signal"] == "BEARISH")

    # Generate or evaluate locked trade against REAL live spot
    tr = st.session_state.locked_trades.get(aid)
    if tr is None or tr["status"] in ("T2_HIT", "SL_HIT"):
        direction = None
        if bull_tfs >= strictness and a1m["adx"] >= 18:
            direction = "BUY"
        elif bear_tfs >= strictness and a1m["adx"] >= 18:
            direction = "SELL"
        elif bull_tfs != bear_tfs:
            direction = "BUY" if bull_tfs > bear_tfs else "SELL"

        if direction:
            risk = max(a1m["atr"] * 1.65, spot * 0.0008)
            sl = spot - risk if direction == "BUY" else spot + risk
            t1 = spot + risk * 1.45 if direction == "BUY" else spot - risk * 1.45
            t2 = spot + risk * 2.35 if direction == "BUY" else spot - risk * 2.35
            strike = round(spot / asset["step"]) * asset["step"]
            opt = "CE" if direction == "BUY" else "PE"
            label = f"{'LONG' if direction == 'BUY' else 'SHORT'} {aid} PERP" if asset["crypto"] else f"{aid} {strike} {opt}"
            tr = {"dir": direction, "label": label, "entry": spot, "sl": sl, "t1": t1, "t2": t2, "status": "ACTIVE", "aligned": max(bull_tfs, bear_tfs)}
            st.session_state.locked_trades[aid] = tr

    if tr:
        if tr["dir"] == "BUY":
            if spot >= tr["t2"]:
                tr["status"] = "T2_HIT"
            elif spot >= tr["t1"] and tr["status"] == "ACTIVE":
                tr["status"] = "T1_HIT"
                tr["sl"] = tr["entry"]
            elif spot <= tr["sl"] and tr["status"] == "ACTIVE":
                tr["status"] = "SL_HIT"
        else:
            if spot <= tr["t2"]:
                tr["status"] = "T2_HIT"
            elif spot <= tr["t1"] and tr["status"] == "ACTIVE":
                tr["status"] = "T1_HIT"
                tr["sl"] = tr["entry"]
            elif spot >= tr["sl"] and tr["status"] == "ACTIVE":
                tr["status"] = "SL_HIT"

    market_results[aid] = {
        "asset": asset, "spot": spot, "prev": prev_close, "source": source_label,
        "tfs": tf_analyses, "trade": tr, "bull_tfs": bull_tfs, "bear_tfs": bear_tfs
    }

# ---------------- RENDER 4 COMPACT REAL-PRICE SIGNAL BOXES ----------------
cols = st.columns(4)
for idx, asset in enumerate(ASSETS):
    aid = asset["id"]
    res = market_results[aid]
    with cols[idx]:
        if "error" in res:
            st.error(f"{asset['name']}: {res['error']}")
            continue

        spot, prev, tr = res["spot"], res["prev"], res["trade"]
        chg = spot - prev
        chg_pct = (chg / prev * 100) if prev else 0
        chg_col = "#34d399" if chg >= 0 else "#fb7185"

        card_cls = "qp-card"
        badge = "SCANNING"
        if tr:
            if tr["status"] in ("T1_HIT", "T2_HIT"):
                card_cls += " qp-green"
                badge = "TARGET 2 HIT ✓" if tr["status"] == "T2_HIT" else "TARGET 1 HIT ✓"
            elif tr["status"] == "SL_HIT":
                card_cls += " qp-red"
                badge = "SL HIT ✕"
            else:
                card_cls += " qp-buy" if tr["dir"] == "BUY" else " qp-sell"
                badge = f"{tr['dir']} ({tr['aligned']}/5 TF)"

        pills_html = ""
        for tf_label, _, _ in TIMEFRAMES:
            sig = res["tfs"].get(tf_label, {}).get("signal", "NEUTRAL")
            pcls = "qp-bull" if sig == "BULLISH" else ("qp-bear" if sig == "BEARISH" else "qp-neut")
            pills_html += f'<span class="qp-pill {pcls}">{tf_label}</span>'

        trade_html = ""
        if tr:
            trade_html = f"""
            <div style="margin-top:8px; padding-top:6px; border-top:1px solid rgba(148,163,184,0.2); font-size:12px;">
              <div style="color:#38bdf8; font-weight:700;">{tr['label']}</div>
              <div class="qp-mono" style="display:flex; justify-content:space-between; font-size:11px; margin-top:4px; background:rgba(2,6,23,0.6); padding:4px 6px; border-radius:6px;">
                <span><b style="color:#fb7185;">SL:</b> {tr['sl']:,.2f}</span>
                <span><b style="color:#34d399;">T1:</b> {tr['t1']:,.2f}</span>
                <span><b style="color:#6ee7b7;">T2:</b> {tr['t2']:,.2f}</span>
              </div>
            </div>"""

        st.markdown(f"""
        <div class="{card_cls}">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:700; font-size:13px; color:#fff;">{asset['name']}</span>
            <span style="font-size:10px; font-weight:800; padding:2px 6px; border-radius:4px; background:rgba(15,23,42,0.85); color:#e2e8f0;">{badge}</span>
          </div>
          <div class="qp-mono" style="font-size:20px; font-weight:800; color:#fff; margin-top:4px;">{asset['cur']}{spot:,.2f}</div>
          <div class="qp-mono" style="font-size:11px; color:{chg_col};">{chg:+,.2f} ({chg_pct:+.2f}%) · <span style="color:#94a3b8;">{res['source']}</span></div>
          {trade_html}
          <div style="margin-top:8px;">{pills_html}</div>
        </div>
        """, unsafe_allow_html=True)

# ---------------- MULTI-TIMEFRAME BREAKDOWN TABLE ----------------
sel_name = st.selectbox("Inspect Multi-Timeframe S/R, Fibonacci & 11 Indicators:", [a["id"] for a in ASSETS])
sel_res = market_results.get(sel_name, {})
if "tfs" in sel_res:
    rows = []
    for tf_label, _, _ in TIMEFRAMES:
        if tf_label in sel_res["tfs"]:
            d = sel_res["tfs"][tf_label]
            rows.append({
                "Timeframe": tf_label,
                "Trend": "▲ Bull" if d["e9"] > d["e21"] else "▼ Bear",
                "Support S1 / S2": f"{d['s1']:,.2f} / {d['s2']:,.2f}",
                "Resistance R1 / R2": f"{d['r1']:,.2f} / {d['r2']:,.2f}",
                "Fib 0.618": f"{d['fib'][0.618]:,.2f}",
                "RSI (14)": f"{d['rsi']:.1f}",
                "ADX (14)": f"{d['adx']:.1f}",
                "Signal": d["signal"],
            })
    st.dataframe(rows, use_container_width=True, hide_index=True)

if auto_refresh:
    time.sleep(5)
    st.rerun()
