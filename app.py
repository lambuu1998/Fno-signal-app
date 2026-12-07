import json
import math
import time
import urllib.parse
import urllib.request
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="QuantPulse Pro — Auto Live F&O & Crypto", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
  .stApp { background-color: #060913; color: #e2e8f0; }
  .block-container { padding: 0.6rem 1rem 1.5rem 1rem !important; max-width: 1550px !important; }
  header[data-testid="stHeader"] { display: none; }
  .qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
  .qp-card {
    border-radius: 12px; padding: 11px 13px; border: 2px solid #1e293b;
    background: linear-gradient(145deg, #0f172a, #111827); margin-bottom: 6px;
  }
  .qp-buy { border-color: #38bdf8; }
  .qp-sell { border-color: #f59e0b; background: linear-gradient(145deg, #0f172a, #1e1526); }
  .qp-green {
    border-color: #10b981 !important;
    background: linear-gradient(145deg, rgba(6,78,59,0.95), rgba(4,120,87,0.75)) !important;
    box-shadow: 0 0 22px rgba(16,185,129,0.38);
  }
  .qp-red {
    border-color: #ef4444 !important;
    background: linear-gradient(145deg, rgba(127,29,29,0.95), rgba(185,28,28,0.68)) !important;
    box-shadow: 0 0 22px rgba(239,68,68,0.38);
  }
  .qp-pill { display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-right: 3px; }
  .qp-bull { background: rgba(16,185,129,0.22); color: #34d399; border: 1px solid rgba(16,185,129,0.4); }
  .qp-bear { background: rgba(244,63,94,0.22); color: #fb7185; border: 1px solid rgba(244,63,94,0.4); }
  .qp-neut { background: rgba(51,65,85,0.5); color: #94a3b8; border: 1px solid #334155; }
  .qp-stat { background: #0f172a; border: 1px solid #1e293b; border-radius: 10px; padding: 8px 12px; }
</style>
""", unsafe_allow_html=True)

ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "ex": "NSE F&O", "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "cur": "₹", "lot": 75, "step": 50, "crypto": False},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "ex": "NSE F&O", "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "cur": "₹", "lot": 30, "step": 100, "crypto": False},
    {"id": "SENSEX", "name": "SENSEX", "ex": "BSE F&O", "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "cur": "₹", "lot": 20, "step": 100, "crypto": False},
    {"id": "BTCUSDT", "name": "BTC / USDT", "ex": "CRYPTO PERP", "yf": "BTC-USD", "binance": "BTCUSDT", "cur": "$", "lot": 0.1, "step": 500, "crypto": True},
]
TIMEFRAMES = [("1m", "1m", "1d"), ("5m", "5m", "5d"), ("15m", "15m", "5d"), ("30m", "30m", "1mo"), ("1D", "1d", "6mo")]


def http_json(url, headers=None, timeout=4):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_upstox_ltp(token):
    if not token:
        return {}
    keys = ",".join(a["upstox"] for a in ASSETS if not a["crypto"])
    try:
        data = http_json(
            f"https://api.upstox.com/v2/market-quote/ltp?instrument_key={urllib.parse.quote(keys)}",
            headers={"Accept": "application/json", "Authorization": f"Bearer {token.strip()}"},
            timeout=3,
        )
        out = {}
        for k, v in data.get("data", {}).items():
            for a in ASSETS:
                if not a["crypto"] and (a["upstox"].replace("|", ":") == k or a["upstox"] == k):
                    lp = float(v.get("last_price", 0))
                    if lp > 0:
                        out[a["id"]] = lp
        return out
    except Exception:
        return {}


@st.cache_data(ttl=25, show_spinner=False)
def fetch_higher_tf_candles(symbol, interval, rng, is_crypto):
    try:
        if is_crypto:
            rows = http_json(f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit=60")
            return [{"o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "v": float(r[5])} for r in rows]
        res = http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval={interval}&range={rng}")["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        out = []
        for o, h, l, c, v in zip(q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
            if None not in (o, h, l, c):
                out.append({"o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 100)})
        return out[-60:]
    except Exception:
        return []


def fetch_1m_live(asset):
    try:
        if asset["crypto"]:
            rows = http_json(f"https://api.binance.com/api/v3/klines?symbol={asset['binance']}&interval=1m&limit=60")
            candles = [{"o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "v": float(r[5])} for r in rows]
            t24 = http_json(f"https://api.binance.com/api/v3/ticker/24hr?symbol={asset['binance']}")
            return float(t24["lastPrice"]), float(t24["prevClosePrice"]), candles, "Binance Live"
        res = http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(asset['yf'])}?interval=1m&range=1d")["chart"]["result"][0]
        meta = res["meta"]
        q = res["indicators"]["quote"][0]
        candles = []
        for o, h, l, c, v in zip(q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
            if None not in (o, h, l, c):
                candles.append({"o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 100)})
        candles = candles[-60:]
        spot = float(meta.get("regularMarketPrice") or (candles[-1]["c"] if candles else 0))
        prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or spot)
        return spot, prev, candles, "Yahoo Live"
    except Exception:
        return 0.0, 0.0, [], "Offline"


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
        return 12.0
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


def analyze_tf(candles, macro_bias):
    if len(candles) < 15:
        return None
    closes = [c["c"] for c in candles]
    last = candles[-1]
    e9, e21, e50, e200 = calc_ema(closes, 9)[-1], calc_ema(closes, 21)[-1], calc_ema(closes, 50)[-1], calc_ema(closes, min(200, len(closes)))[-1]
    e12, e26 = calc_ema(closes, 12), calc_ema(closes, 26)
    macd_line = [a - b for a, b in zip(e12, e26)]
    macd_hist = macd_line[-1] - calc_ema(macd_line, 9)[-1]
    rsi, atr, adx = calc_rsi(closes, 14), calc_atr(candles, 14), calc_adx(candles, 14)
    bb_sl = closes[-20:]
    bb_mean = sum(bb_sl) / len(bb_sl)
    bb_std = math.sqrt(sum((x - bb_mean) ** 2 for x in bb_sl) / len(bb_sl))
    pv = sum(((c["h"] + c["l"] + c["c"]) / 3) * c["v"] for c in candles[-30:])
    vv = sum(c["v"] for c in candles[-30:])
    vwap = pv / vv if vv > 0 else last["c"]
    st_bull = last["c"] > e21 and last["c"] > ((last["h"] + last["l"]) / 2 - 2.5 * atr)
    obv, obv_p = 0.0, 0.0
    for i in range(1, len(candles)):
        if i == len(candles) - 5:
            obv_p = obv
        obv += candles[i]["v"] if candles[i]["c"] >= candles[i - 1]["c"] else -candles[i]["v"]

    lb = candles[-35:]
    sh, sl = max(c["h"] for c in lb), min(c["l"] for c in lb)
    rng = max(atr * 0.5, sh - sl)
    fib382, fib50, fib618, fib786 = sl + rng * 0.382, sl + rng * 0.5, sl + rng * 0.618, sl + rng * 0.786
    r1, r2 = max(last["c"] + atr * 1.1, fib786), max(last["c"] + atr * 1.8, sh)
    s1, s2 = min(last["c"] - atr * 1.1, fib382), min(last["c"] - atr * 1.8, sl)

    votes = [
        ("EMA 9/21", f"{e9:.1f}/{e21:.1f}", 1 if e9 > e21 else -1),
        ("EMA 50/200", "Above" if last["c"] > e50 else "Below", 1 if (e50 > e200 and last["c"] > e50) else (-1 if last["c"] < e50 else 0)),
        ("Fibonacci", "0.5+" if last["c"] > fib50 else "0.5-", 1 if last["c"] > fib618 else (-1 if last["c"] < fib382 else 0)),
        ("RSI (14)", f"{rsi:.1f}", 1 if 54 < rsi < 78 else (-1 if 22 < rsi < 46 else 0)),
        ("MACD", f"{macd_hist:+.2f}", 1 if macd_hist > 0 else -1),
        ("Supertrend", "BUY" if st_bull else "SELL", 1 if st_bull else -1),
        ("VWAP", f"{vwap:.1f}", 1 if last["c"] > vwap else -1),
        ("Bollinger", "Upper" if last["c"] > bb_mean else "Lower", 1 if bb_mean < last["c"] < bb_mean + 2 * bb_std else (-1 if bb_mean - 2 * bb_std < last["c"] < bb_mean else 0)),
        ("ADX (14)", f"{adx:.1f}", (1 if e9 > e21 else -1) if adx >= 20 else 0),
        ("Stoch Bias", "Bull" if rsi > 52 else "Bear", 1 if rsi > 52 else (-1 if rsi < 48 else 0)),
        ("OBV Flow", "Accum" if obv >= obv_p else "Distrib", 1 if obv >= obv_p else -1),
        ("Global Bias", f"{macro_bias:+d}", 1 if macro_bias >= 10 else (-1 if macro_bias <= -10 else 0)),
    ]
    bull = sum(1 for _, _, v in votes if v == 1)
    bear = sum(1 for _, _, v in votes if v == -1)
    sig = "BULLISH" if (bull >= 7 and bull > bear + 1) else ("BEARISH" if (bear >= 7 and bear > bull + 1) else "NEUTRAL")
    return {"e9": e9, "e21": e21, "rsi": rsi, "atr": atr, "adx": adx, "s1": s1, "s2": s2, "r1": r1, "r2": r2, "fib618": fib618, "votes": votes, "bull": bull, "bear": bear, "sig": sig}


if "selected_asset" not in st.session_state:
    st.session_state.selected_asset = "NIFTY"
if "trades" not in st.session_state:
    st.session_state.trades = {}
    st.session_state.wins = 0
    st.session_state.losses = 0
    st.session_state.pnl = 0
    st.session_state.logs = []
    st.session_state.beep_type = None

# Top Control Strip (stays static outside auto-refresh fragment)
h1, h2, h3, h4 = st.columns([2.5, 2.2, 1.2, 1.1])
with h1:
    st.markdown("### ⚡ QuantPulse Pro <span style='font-size:12px; color:#34d399; background:rgba(16,185,129,0.15); padding:2px 8px; border-radius:12px;'>● AUTO LIVE</span>", unsafe_allow_html=True)
with h2:
    upstox_token = st.text_input("Upstox Token", type="password", label_visibility="collapsed", placeholder="Optional: Upstox Token (blank = Yahoo + Binance Live)")
with h3:
    strictness = st.selectbox("Filter", [3, 4, 5], index=1, format_func=lambda x: f"{x}/5 TF Match", label_visibility="collapsed")
with h4:
    audio_on = st.toggle("🔔 Audio", value=True)

macro_bias = 15


def render_live_terminal():
    upstox_ltp = fetch_upstox_ltp(upstox_token)
    results = {}
    st.session_state.beep_type = None

    for a in ASSETS:
        aid = a["id"]
        spot, prev, c1m, src = fetch_1m_live(a)
        if aid in upstox_ltp and upstox_ltp[aid] > 0:
            spot = upstox_ltp[aid]
            src = "Upstox Exact"
            if c1m:
                c1m[-1]["c"] = spot

        tfs = {}
        if c1m:
            a1 = analyze_tf(c1m, macro_bias)
            if a1:
                tfs["1m"] = a1
        for tf_label, yf_int, yf_rng in TIMEFRAMES[1:]:
            sym = a["binance"] if a["crypto"] else a["yf"]
            c_tf = fetch_higher_tf_candles(sym, yf_int, yf_rng, a["crypto"])
            if c_tf:
                an = analyze_tf(c_tf, macro_bias)
                if an:
                    tfs[tf_label] = an

        if spot <= 0 or "1m" not in tfs:
            results[aid] = {"error": "Fetching feed..."}
            continue

        bull_tfs = sum(1 for v in tfs.values() if v["sig"] == "BULLISH")
        bear_tfs = sum(1 for v in tfs.values() if v["sig"] == "BEARISH")
        a1m = tfs["1m"]

        tr = st.session_state.trades.get(aid)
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
                strike = round(spot / a["step"]) * a["step"]
                label = f"{'LONG' if direction == 'BUY' else 'SHORT'} {aid}" if a["crypto"] else f"{aid} {strike} {'CE' if direction == 'BUY' else 'PE'}"
                tr = {"dir": direction, "label": label, "entry": spot, "sl": sl, "t1": t1, "t2": t2, "status": "ACTIVE", "aligned": max(bull_tfs, bear_tfs), "pnl": 0}
                st.session_state.trades[aid] = tr
                st.session_state.logs.insert(0, f"[{time.strftime('%H:%M:%S')}] {aid}: NEW {direction} {label} @ {spot:,.2f}")

        if tr:
            diff = (spot - tr["entry"]) if tr["dir"] == "BUY" else (tr["entry"] - spot)
            tr["pnl"] = round(diff * a["lot"] * (1 if a["crypto"] else 0.55))
            if (tr["dir"] == "BUY" and spot >= tr["t2"]) or (tr["dir"] == "SELL" and spot <= tr["t2"]):
                if tr["status"] == "ACTIVE":
                    st.session_state.wins += 1
                    st.session_state.pnl += abs(tr["pnl"])
                    st.session_state.beep_type = "win"
                tr["status"] = "T2_HIT"
                st.session_state.logs.insert(0, f"[{time.strftime('%H:%M:%S')}] {aid}: 🎯 TARGET 2 HIT!")
            elif ((tr["dir"] == "BUY" and spot >= tr["t1"]) or (tr["dir"] == "SELL" and spot <= tr["t1"])) and tr["status"] == "ACTIVE":
                tr["status"] = "T1_HIT"
                tr["sl"] = tr["entry"]
                st.session_state.wins += 1
                st.session_state.pnl += abs(tr["pnl"])
                st.session_state.beep_type = "win"
                st.session_state.logs.insert(0, f"[{time.strftime('%H:%M:%S')}] {aid}: ✅ TARGET 1 HIT! Box Green")
            elif ((tr["dir"] == "BUY" and spot <= tr["sl"]) or (tr["dir"] == "SELL" and spot >= tr["sl"])) and tr["status"] == "ACTIVE":
                tr["status"] = "SL_HIT"
                st.session_state.losses += 1
                st.session_state.pnl -= abs(tr["pnl"])
                st.session_state.beep_type = "loss"
                st.session_state.logs.insert(0, f"[{time.strftime('%H:%M:%S')}] {aid}: 🛑 SL HIT!")

        results[aid] = {"spot": spot, "prev": prev, "src": src, "tfs": tfs, "trade": tr, "bull": bull_tfs, "bear": bear_tfs}

    st.session_state.logs = st.session_state.logs[:20]

    # Audio Beep on Target / SL Hit
    if audio_on and st.session_state.beep_type:
        freq = 960 if st.session_state.beep_type == "win" else 220
        components.html(f"<script>try{{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.connect(g);g.connect(c.destination);o.frequency.value={freq};g.gain.value=0.08;o.start();o.stop(c.currentTime+0.18);}}catch(_){{}}</script>", height=0)

    # Top Stats Row
    tot = st.session_state.wins + st.session_state.losses
    rate = f"{(st.session_state.wins / tot * 100):.1f}%" if tot else "--%"
    s1, s2, s3, s4 = st.columns(4)
    s1.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>TARGET HITS (GREEN)</div><div class='qp-mono' style='font-size:20px;font-weight:800;color:#34d399;'>{st.session_state.wins}</div></div>", unsafe_allow_html=True)
    s2.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>SL HITS (RED)</div><div class='qp-mono' style='font-size:20px;font-weight:800;color:#fb7185;'>{st.session_state.losses}</div></div>", unsafe_allow_html=True)
    s3.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>LIVE HIT RATE</div><div class='qp-mono' style='font-size:20px;font-weight:800;color:#38bdf8;'>{rate}</div></div>", unsafe_allow_html=True)
    s4.markdown(f"<div class='qp-stat'><div style='font-size:10px;color:#94a3b8;'>SESSION P&amp;L · SYNC {time.strftime('%H:%M:%S')}</div><div class='qp-mono' style='font-size:20px;font-weight:800;color:#fff;'>₹{st.session_state.pnl:+,}</div></div>", unsafe_allow_html=True)

    # 4 Compact Live Cards
    cols = st.columns(4)
    for idx, a in enumerate(ASSETS):
        aid = a["id"]
        res = results[aid]
        with cols[idx]:
            if "error" in res:
                st.warning(f"{a['name']}: {res['error']}")
                continue
            spot, prev, tr = res["spot"], res["prev"], res["trade"]
            chg = spot - prev
            chg_pct = (chg / prev * 100) if prev else 0
            chg_col = "#34d399" if chg >= 0 else "#fb7185"

            cls, badge = "qp-card", "SCAN"
            if tr:
                if tr["status"] in ("T1_HIT", "T2_HIT"):
                    cls += " qp-green"
                    badge = "TARGET 2 HIT ✓" if tr["status"] == "T2_HIT" else "TARGET 1 HIT ✓"
                elif tr["status"] == "SL_HIT":
                    cls += " qp-red"
                    badge = "SL HIT ✕"
                else:
                    cls += " qp-buy" if tr["dir"] == "BUY" else " qp-sell"
                    badge = f"{tr['dir']} · {tr['aligned']}/5 TF"

            pills = "".join(f"<span class='qp-pill {'qp-bull' if res['tfs'].get(tf, {}).get('sig')=='BULLISH' else ('qp-bear' if res['tfs'].get(tf, {}).get('sig')=='BEARISH' else 'qp-neut')}'>{tf}</span>" for tf, _, _ in TIMEFRAMES)
            tr_html = ""
            if tr:
                span = abs(tr["t2"] - tr["sl"]) or 1
                pct = max(0, min(100, ((spot - tr["sl"]) if tr["dir"] == "BUY" else (tr["sl"] - spot)) / span * 100))
                pnl_col = "#34d399" if tr["pnl"] >= 0 else "#fb7185"
                tr_html = (
                    f"<div style='margin-top:8px;padding-top:6px;border-top:1px solid rgba(148,163,184,0.2);font-size:12px;'>"
                    f"<div style='display:flex;justify-content:space-between;font-weight:700;'>"
                    f"<span style='color:#38bdf8;'>{tr['label']}</span>"
                    f"<span class='qp-mono' style='color:{pnl_col};'>{a['cur']}{tr['pnl']:+,}</span></div>"
                    f"<div class='qp-mono' style='display:flex;justify-content:space-between;font-size:10px;margin-top:4px;background:rgba(2,6,23,0.65);padding:4px 6px;border-radius:6px;'>"
                    f"<span><b style='color:#fb7185;'>SL:</b> {tr['sl']:,.2f}</span>"
                    f"<span><b style='color:#34d399;'>T1:</b> {tr['t1']:,.2f}</span>"
                    f"<span><b style='color:#6ee7b7;'>T2:</b> {tr['t2']:,.2f}</span></div>"
                    f"<div style='width:100%;height:5px;background:#020617;border-radius:4px;margin-top:5px;overflow:hidden;'>"
                    f"<div style='width:{pct:.0f}%;height:100%;background:linear-gradient(90deg,#ef4444,#38bdf8,#10b981);'></div>"
                    f"</div></div>"
                )

            card_html = (
                f"<div class='{cls}'>"
                f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                f"<span style='font-weight:700;font-size:13px;color:#fff;'>{a['name']} <span style='font-size:9px;color:#94a3b8;'>{res['src']}</span></span>"
                f"<span style='font-size:10px;font-weight:800;padding:2px 6px;border-radius:4px;background:rgba(2,6,23,0.8);color:#e2e8f0;'>{badge}</span></div>"
                f"<div class='qp-mono' style='font-size:21px;font-weight:800;color:#fff;margin-top:4px;'>{a['cur']}{spot:,.2f}</div>"
                f"<div class='qp-mono' style='font-size:11px;color:{chg_col};'>{chg:+,.2f} ({chg_pct:+.2f}%)</div>"
                f"{tr_html}"
                f"<div style='margin-top:8px;'>{pills}</div></div>"
            )
            st.markdown(card_html, unsafe_allow_html=True)
            is_sel = st.session_state.selected_asset == aid
            btn_label = f"✅ Viewing {a['name']}" if is_sel else f"📊 Inspect {a['name']}"
            if st.button(btn_label, key=f"sel_btn_{aid}", use_container_width=True, type="primary" if is_sel else "secondary"):
                st.session_state.selected_asset = aid
                st.rerun()

    # Focused Trade Plan + Crisp Explanation + Call/Put Setup for Clicked Market
    sel_id = st.session_state.selected_asset
    sel_asset = next(x for x in ASSETS if x["id"] == sel_id)
    sel_res = results.get(sel_id, {})
    if "tfs" in sel_res:
        a1 = sel_res["tfs"]["1m"]
        tr = sel_res["trade"]
        spot = sel_res["spot"]
        atm = round(spot / sel_asset["step"]) * sel_asset["step"]
        ce_label = f"LONG {sel_id}" if sel_asset["crypto"] else f"{sel_id} {atm} CE (Call Buy)"
        pe_label = f"SHORT {sel_id}" if sel_asset["crypto"] else f"{sel_id} {atm} PE (Put Buy)"

        trend_txt = "Bullish (EMA 9 > 21)" if a1["e9"] > a1["e21"] else "Bearish (EMA 9 < 21)"
        adx_txt = f"Strong Trend (ADX {a1['adx']:.1f})" if a1["adx"] >= 20 else f"Sideways/Weak (ADX {a1['adx']:.1f} — Wait)"
        action_txt = f"🟢 {tr['label']}" if (tr and tr["dir"] == "BUY") else (f"🔴 {tr['label']}" if tr else "⏳ Wait for 4/5 TF Alignment")

        plan_html = (
            f"<div style='background:#0f172a;border:1px solid #334155;border-radius:12px;padding:12px 14px;margin:8px 0;'>"
            f"<div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;'>"
            f"<div style='font-size:15px;font-weight:800;color:#fff;'>🎯 {sel_asset['name']} Active Trade Plan: <span style='color:#38bdf8;'>{action_txt}</span></div>"
            f"<div class='qp-mono' style='font-size:12px;color:#94a3b8;'>Spot: <b style='color:#fff;'>{sel_asset['cur']}{spot:,.2f}</b> · Confluence: <b style='color:#34d399;'>{sel_res['bull']}/5 Bull</b> / <b style='color:#fb7185;'>{sel_res['bear']}/5 Bear</b></div>"
            f"</div>"
            f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-top:10px;font-size:12px;'>"
            f"<div style='background:#060913;border:1px solid #1e293b;border-radius:8px;padding:8px;'>"
            f"<div style='color:#38bdf8;font-weight:700;margin-bottom:3px;'>⚡ Why This Trade?</div>"
            f"<div style='color:#cbd5e1;line-height:1.45;'>• <b>Trend:</b> {trend_txt}<br>• <b>Momentum:</b> {adx_txt} · RSI {a1['rsi']:.1f}<br>• <b>Key Zone:</b> S1 {a1['s1']:,.1f} | R1 {a1['r1']:,.1f}</div>"
            f"</div>"
            f"<div style='background:rgba(6,78,59,0.28);border:1px solid #059669;border-radius:8px;padding:8px;'>"
            f"<div style='color:#34d399;font-weight:700;margin-bottom:3px;'>📈 Call / Buy Setup ({ce_label})</div>"
            f"<div class='qp-mono' style='color:#e2e8f0;font-size:11px;line-height:1.45;'>Buy Above: <b>{a1['r1']:,.2f}</b><br>Target: <b>{a1['r2']:,.2f}</b> | SL: <b>{a1['s1']:,.2f}</b></div>"
            f"</div>"
            f"<div style='background:rgba(127,29,29,0.28);border:1px solid #dc2626;border-radius:8px;padding:8px;'>"
            f"<div style='color:#fb7185;font-weight:700;margin-bottom:3px;'>📉 Put / Sell Setup ({pe_label})</div>"
            f"<div class='qp-mono' style='color:#e2e8f0;font-size:11px;line-height:1.45;'>Sell/PE Below: <b>{a1['s1']:,.2f}</b><br>Target: <b>{a1['s2']:,.2f}</b> | SL: <b>{a1['r1']:,.2f}</b></div>"
            f"</div></div></div>"
        )
        st.markdown(plan_html, unsafe_allow_html=True)

        c_left, c_right = st.columns([1.35, 1])
        with c_left:
            rows = []
            for tf_l, _, _ in TIMEFRAMES:
                d = sel_res["tfs"].get(tf_l)
                if d:
                    rows.append({"TF": tf_l, "Trend": "▲ Bull" if d["e9"] > d["e21"] else "▼ Bear", "Support S1/S2": f"{d['s1']:,.1f} / {d['s2']:,.1f}", "Resist R1/R2": f"{d['r1']:,.1f} / {d['r2']:,.1f}", "Fib 0.618": f"{d['fib618']:,.1f}", "RSI": f"{d['rsi']:.1f}", "ADX": f"{d['adx']:.1f}", "Signal": d["sig"]})
            st.dataframe(rows, use_container_width=True, hide_index=True)
        with c_right:
            ind_parts = []
            for n, val, v in a1["votes"]:
                bcol = "#10b981" if v == 1 else ("#ef4444" if v == -1 else "#334155")
                ind_parts.append(f"<div style='padding:4px 8px;border-radius:6px;border:1px solid {bcol};background:rgba(15,23,42,0.8);display:flex;justify-content:space-between;font-size:11px;'><span>{n}</span><b class='qp-mono'>{val}</b></div>")
            st.markdown(f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:5px;'>{''.join(ind_parts)}</div>", unsafe_allow_html=True)
            if st.session_state.logs:
                st.caption(" · ".join(st.session_state.logs[:3]))


if hasattr(st, "fragment"):
    @st.fragment(run_every=3)
    def auto_live_fragment():
        render_live_terminal()
    auto_live_fragment()
else:
    render_live_terminal()
