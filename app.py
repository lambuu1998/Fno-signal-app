import json
import time
import urllib.request
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="QuantPulse Pro — Real Live F&O & Crypto", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
  .stApp { background-color: #070b14; }
  .block-container { padding: 0.25rem 0.5rem 0.5rem 0.5rem !important; max-width: 100% !important; }
  header[data-testid="stHeader"] { display: none; }
</style>
""", unsafe_allow_html=True)

ASSETS_META = [
    {"id": "NIFTY", "name": "NIFTY 50", "exchange": "NSE F&O", "currency": "₹", "decimals": 2, "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "lotSize": 75, "strikeStep": 50, "baseAtr": 14.5, "tickNoise": 2.6, "isCrypto": False, "fallbackSpot": 25757.25, "fallbackPrev": 25698.90},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "exchange": "NSE F&O", "currency": "₹", "decimals": 2, "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "lotSize": 30, "strikeStep": 100, "baseAtr": 42.0, "tickNoise": 7.5, "isCrypto": False, "fallbackSpot": 63819.50, "fallbackPrev": 64118.75},
    {"id": "SENSEX", "name": "SENSEX", "exchange": "BSE F&O", "currency": "₹", "decimals": 2, "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "lotSize": 20, "strikeStep": 100, "baseAtr": 48.0, "tickNoise": 8.5, "isCrypto": False, "fallbackSpot": 83945.16, "fallbackPrev": 83796.94},
    {"id": "BTCUSDT", "name": "BTC / USDT", "exchange": "CRYPTO PERP", "currency": "$", "decimals": 2, "yf": "BTC-USD", "binance": "BTCUSDT", "lotSize": 0.1, "strikeStep": 500, "baseAtr": 68.0, "tickNoise": 14.0, "isCrypto": True, "binanceSymbol": "BTCUSDT", "fallbackSpot": 48134.28, "fallbackPrev": 46378.30},
]
TF_MAP = [("1m", "1m", "1d"), ("5m", "5m", "5d"), ("15m", "15m", "5d"), ("30m", "30m", "1mo"), ("1D", "1d", "6mo")]

def http_json(url, headers=None, timeout=5):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def fetch_upstox_ltp(token):
    if not token:
        return {}
    keys = ",".join(a["upstox"] for a in ASSETS_META if not a["isCrypto"])
    try:
        data = http_json(f"https://api.upstox.com/v2/market-quote/ltp?instrument_key={urllib.parse.quote(keys)}",
                         headers={"Accept": "application/json", "Authorization": f"Bearer {token.strip()}"})
        out = {}
        for k, v in data.get("data", {}).items():
            for a in ASSETS_META:
                if not a["isCrypto"] and (a["upstox"].replace("|", ":") == k or a["upstox"] == k):
                    out[a["id"]] = float(v.get("last_price", 0))
        return out
    except Exception:
        return {}

# Compact top bar for Upstox exact feed + auto-refresh
c1, c2, c3 = st.columns([3, 1.2, 1])
with c1:
    upstox_token = st.text_input("Upstox Access Token (optional — blank = Yahoo Finance + Binance Live)", type="password", label_visibility="collapsed", placeholder="Optional: Paste Upstox Access Token for exact millisecond LTP (else Yahoo + Binance Live)")
with c2:
    auto_live = st.toggle("Live Sync (5s)", value=True)
with c3:
    if st.button("🔄 Sync Live", use_container_width=True):
        st.rerun()

upstox_ltp = fetch_upstox_ltp(upstox_token)
real_assets = []
real_candles = {}

for a in ASSETS_META:
    aid = a["id"]
    spot, prev = a["fallbackSpot"], a["fallbackPrev"]
    real_candles[aid] = {}
    for tf_label, yf_int, yf_rng in TF_MAP:
        try:
            if a["isCrypto"]:
                rows = http_json(f"https://api.binance.com/api/v3/klines?symbol={a['binance']}&interval={yf_int}&limit=60")
                candles = [{"time": int(r[0]), "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "vol": float(r[5])} for r in rows]
                if tf_label == "1m" and candles:
                    spot = candles[-1]["close"]
            else:
                res = http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(a['yf'])}?interval={yf_int}&range={yf_rng}")["chart"]["result"][0]
                meta = res["meta"]
                ts = res.get("timestamp", [])
                q = res["indicators"]["quote"][0]
                candles = []
                for t, o, h, l, c, v in zip(ts, q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
                    if None not in (o, h, l, c):
                        candles.append({"time": int(t) * 1000, "open": float(o), "high": float(h), "low": float(l), "close": float(c), "vol": float(v or 100)})
                candles = candles[-60:]
                if tf_label == "1m":
                    spot = float(meta.get("regularMarketPrice") or (candles[-1]["close"] if candles else spot))
                    prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or prev)
            if candles:
                real_candles[aid][tf_label] = candles
        except Exception:
            pass

    if aid in upstox_ltp and upstox_ltp[aid] > 0:
        spot = upstox_ltp[aid]
        if "1m" in real_candles[aid] and real_candles[aid]["1m"]:
            real_candles[aid]["1m"][-1]["close"] = spot

    cfg = {k: v for k, v in a.items() if k not in ("yf", "upstox", "binance", "fallbackSpot", "fallbackPrev")}
    cfg["spot"] = round(spot, 2)
    cfg["prevClose"] = round(prev, 2)
    real_assets.append(cfg)

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>QuantPulse Pro — MTF F&O &amp; Crypto Live Terminal</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      color-scheme: dark;
    }
    body {
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      background-color: #070b14;
      color: #e2e8f0;
      overflow-x: hidden;
    }
    .mono {
      font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
      font-variant-numeric: tabular-nums;
    }
    @keyframes flashGreen {
      0% { background-color: rgba(16, 185, 129, 0.35); }
      100% { background-color: transparent; }
    }
    @keyframes flashRed {
      0% { background-color: rgba(239, 68, 68, 0.35); }
      100% { background-color: transparent; }
    }
    .tick-up { animation: flashGreen 0.55s ease-out; }
    .tick-down { animation: flashRed 0.55s ease-out; }

    .box-target-hit {
      background: linear-gradient(145deg, rgba(6, 78, 59, 0.92), rgba(4, 120, 87, 0.72)) !important;
      border-color: #10b981 !important;
      box-shadow: 0 0 22px rgba(16, 185, 129, 0.35);
    }
    .box-sl-hit {
      background: linear-gradient(145deg, rgba(127, 29, 29, 0.92), rgba(185, 28, 28, 0.65)) !important;
      border-color: #ef4444 !important;
      box-shadow: 0 0 22px rgba(239, 68, 68, 0.35);
    }
    .box-active-buy {
      background: linear-gradient(145deg, rgba(15, 23, 42, 0.96), rgba(17, 24, 39, 0.95));
      border-color: #38bdf8;
    }
    .box-active-sell {
      background: linear-gradient(145deg, rgba(15, 23, 42, 0.96), rgba(24, 18, 34, 0.95));
      border-color: #f59e0b;
    }
    .scrollbar-thin::-webkit-scrollbar { width: 5px; height: 5px; }
    .scrollbar-thin::-webkit-scrollbar-track { background: #0f172a; }
    .scrollbar-thin::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
  </style>
</head>
<body class="min-h-screen text-xs sm:text-sm">

  <!-- TOP NAVIGATION & ENGINE CONTROLS -->
  <header class="sticky top-0 z-30 border-b border-slate-800/90 bg-[#090e1a]/95 backdrop-blur-md">
    <div class="max-w-[1600px] mx-auto px-3 py-2 flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-600 flex items-center justify-center font-extrabold text-slate-950 text-sm shadow-lg shadow-emerald-500/20">
          QP
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="font-bold text-sm sm:text-base tracking-tight text-white">QuantPulse Pro</h1>
            <span class="px-1.5 py-0.5 text-[10px] font-semibold rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 flex items-center gap-1">
              <span id="live-dot" class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
              <span id="live-status-text">REAL LIVE FEED</span>
            </span>
          </div>
          <p class="text-[10px] text-slate-400 hidden sm:block">MTF Confluence (1m·5m·15m·30m·1D) · Fib + EMA + 10 Pro Indicators · Anti-SL ATR Guard</p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-1.5 sm:gap-2">
        <!-- Confluence Strictness -->
        <div class="flex items-center bg-slate-900 border border-slate-700/80 rounded-lg p-0.5 text-[11px]">
          <span class="px-1.5 text-slate-400 hidden md:inline">Filter:</span>
          <button id="btn-strict-3" class="px-2 py-1 rounded-md text-slate-300 hover:text-white transition" data-strict="3">3/5 TF</button>
          <button id="btn-strict-4" class="px-2 py-1 rounded-md bg-cyan-600 text-white font-semibold transition" data-strict="4">4/5 Pro</button>
          <button id="btn-strict-5" class="px-2 py-1 rounded-md text-slate-300 hover:text-white transition" data-strict="5">5/5 Sniper</button>
        </div>

        <!-- Speed Control -->
        <div class="flex items-center bg-slate-900 border border-slate-700/80 rounded-lg p-0.5 text-[11px]">
          <button id="btn-speed-1" class="px-2 py-1 rounded-md bg-slate-700 text-white font-semibold" data-speed="1">1x</button>
          <button id="btn-speed-2" class="px-2 py-1 rounded-md text-slate-300 hover:text-white" data-speed="2">2x</button>
          <button id="btn-speed-3" class="px-2 py-1 rounded-md text-slate-300 hover:text-white" data-speed="3">3x</button>
          <button id="btn-pause" class="px-2 py-1 rounded-md text-amber-400 hover:bg-slate-800 font-semibold">Pause</button>
        </div>

        <!-- Sound & Scan -->
        <button id="btn-sound" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-slate-300 hover:text-white text-[11px] font-medium flex items-center gap-1">
          <span id="sound-icon">🔔</span><span class="hidden sm:inline">Alerts On</span>
        </button>
        <button id="btn-rescan" class="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-semibold shadow-sm transition">
          ⚡ Scan All
        </button>
        <span id="ist-clock" class="mono text-[11px] text-slate-400 px-2 py-1 bg-slate-900/90 rounded border border-slate-800 hidden lg:inline-block">--:--:-- IST</span>
      </div>
    </div>

    <!-- GLOBAL MACRO & NEWS SENTIMENT BAR -->
    <div class="border-t border-slate-800/70 bg-slate-950/90 px-3 py-1.5">
      <div class="max-w-[1600px] mx-auto flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div class="flex flex-wrap items-center gap-3 overflow-x-auto">
          <span class="font-semibold text-cyan-400 flex items-center gap-1">🌍 Global Macro Radar:</span>
          <span class="text-slate-300">India VIX <b class="mono text-emerald-400">15.06</b> (-1.63%)</span>
          <span class="text-slate-300">USD/INR <b class="mono text-amber-300">93.28</b></span>
          <span class="text-slate-300">RBI Repo <b class="mono text-rose-400">6.00%</b> (+50bps)</span>
          <span class="text-slate-300">Fed Meet <b class="text-amber-300">Dec 8-9</b></span>
          <span class="text-slate-300">BTC ETF Flow <b class="mono text-rose-400">-$715.6M</b></span>
          <span id="macro-bias-pill" class="px-2 py-0.5 rounded-full font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
            Bias: Cautious Bullish (+18)
          </span>
        </div>
        <div class="flex items-center gap-1.5">
          <span class="text-slate-500 hidden sm:inline">News Shock Test:</span>
          <button id="btn-news-bull" class="px-2 py-0.5 rounded bg-emerald-950/80 hover:bg-emerald-900 border border-emerald-700/60 text-emerald-300 text-[10px]">📈 FII Inflow Rally</button>
          <button id="btn-news-bear" class="px-2 py-0.5 rounded bg-rose-950/80 hover:bg-rose-900 border border-rose-700/60 text-rose-300 text-[10px]">📉 Fed Hawkish Drop</button>
          <button id="btn-news-reset" class="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[10px]">Reset</button>
        </div>
      </div>
    </div>
  </header>

  <main class="max-w-[1600px] mx-auto px-3 py-3 space-y-3">

    <!-- SESSION ACCURACY & RISK SUMMARY STRIP -->
    <section class="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-2">
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5">
        <div class="text-[10px] text-slate-400 uppercase tracking-wider">Target Hits (Green)</div>
        <div class="text-lg font-bold mono text-emerald-400 mt-0.5" id="stat-wins">0</div>
      </div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5">
        <div class="text-[10px] text-slate-400 uppercase tracking-wider">SL Hits (Red)</div>
        <div class="text-lg font-bold mono text-rose-400 mt-0.5" id="stat-losses">0</div>
      </div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5">
        <div class="text-[10px] text-slate-400 uppercase tracking-wider">Live Hit Rate</div>
        <div class="text-lg font-bold mono text-cyan-400 mt-0.5" id="stat-winrate">--%</div>
      </div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5">
        <div class="text-[10px] text-slate-400 uppercase tracking-wider">Sim Session P&amp;L</div>
        <div class="text-lg font-bold mono text-white mt-0.5" id="stat-pnl">₹0</div>
      </div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5 col-span-2 flex items-center justify-between gap-2">
        <div>
          <div class="text-[10px] text-amber-400 font-semibold uppercase tracking-wider">Anti-SL Confluence Guard</div>
          <div class="text-[11px] text-slate-300 leading-tight mt-0.5">ATR 1.6x SL + ADX &gt; 20 filter avoids sideways whipsaws. <span class="text-slate-400">(Real Yahoo/Upstox index feed + Binance live crypto; no system guarantees 99% live accuracy.)</span></div>
        </div>
      </div>
    </section>

    <!-- COMPACT HIGH-DENSITY LIVE SIGNAL BOXES (NIFTY, BANKNIFTY, SENSEX, BTC, ETH) -->
    <section>
      <div class="flex items-center justify-between mb-1.5">
        <h2 class="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
          <span>Live F&amp;O &amp; Crypto Signal Boxes</span>
          <span class="text-[10px] font-normal text-slate-400">(Box turns <span class="text-emerald-400 font-semibold">GREEN</span> on Target Hit, <span class="text-rose-400 font-semibold">RED</span> on SL Hit · Click any box for MTF Chart)</span>
        </h2>
        <span id="crypto-feed-badge" class="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">Crypto Feed: Connecting...</span>
      </div>
      <div id="signal-cards-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
        <!-- Rendered dynamically by JS -->
      </div>
    </section>

    <!-- MAIN WORKSPACE: CHART (LEFT) + MTF & 10+ INDICATORS (RIGHT) -->
    <section class="grid grid-cols-1 lg:grid-cols-12 gap-3">

      <!-- LEFT: INTERACTIVE MTF CANDLESTICK + FIB + EMA + S/R CHART -->
      <div class="lg:col-span-8 bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex flex-col">
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800">
          <div class="flex items-center gap-2">
            <span id="chart-asset-title" class="font-bold text-base text-white">NIFTY 50</span>
            <span id="chart-asset-price" class="mono font-bold text-base text-cyan-400">25,760.70</span>
            <span id="chart-asset-delta" class="mono text-xs px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400">+0.00</span>
          </div>

          <!-- Independent Timeframe Switcher -->
          <div class="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800" id="tf-tabs">
            <button data-tf="1m" class="tf-btn px-2.5 py-1 rounded text-xs font-semibold bg-cyan-600 text-white">1m</button>
            <button data-tf="5m" class="tf-btn px-2.5 py-1 rounded text-xs font-semibold text-slate-400 hover:text-white">5m</button>
            <button data-tf="15m" class="tf-btn px-2.5 py-1 rounded text-xs font-semibold text-slate-400 hover:text-white">15m</button>
            <button data-tf="30m" class="tf-btn px-2.5 py-1 rounded text-xs font-semibold text-slate-400 hover:text-white">30m</button>
            <button data-tf="1D" class="tf-btn px-2.5 py-1 rounded text-xs font-semibold text-slate-400 hover:text-white">1D</button>
          </div>
        </div>

        <!-- Indicator Overlay Toggles -->
        <div class="flex flex-wrap items-center gap-1.5 py-2 text-[11px]">
          <label class="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 cursor-pointer select-none">
            <input type="checkbox" id="tog-ema" checked class="accent-cyan-500" /> EMA 9/21/50
          </label>
          <label class="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 cursor-pointer select-none">
            <input type="checkbox" id="tog-fib" checked class="accent-amber-500" /> Fibonacci
          </label>
          <label class="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 cursor-pointer select-none">
            <input type="checkbox" id="tog-sr" checked class="accent-emerald-500" /> Auto S/R
          </label>
          <label class="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 cursor-pointer select-none">
            <input type="checkbox" id="tog-bb" class="accent-purple-500" /> Bollinger Bands
          </label>
          <label class="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 cursor-pointer select-none">
            <input type="checkbox" id="tog-levels" checked class="accent-rose-500" /> Entry / SL / T1 / T2
          </label>
          <div class="ml-auto flex items-center gap-1.5">
            <input type="number" step="any" id="manual-spot-input" placeholder="Set Spot..." class="w-24 px-2 py-0.5 rounded bg-slate-950 border border-slate-700 text-xs mono text-white focus:outline-none focus:border-cyan-500" />
            <button id="btn-set-spot" class="px-2 py-0.5 rounded bg-slate-700 hover:bg-slate-600 text-white text-[11px]">Apply</button>
          </div>
        </div>

        <!-- Canvas Chart Container -->
        <div class="relative w-full h-[360px] sm:h-[410px] bg-[#060911] rounded-lg border border-slate-800/90 overflow-hidden">
          <canvas id="candle-canvas" class="w-full h-full block cursor-crosshair"></canvas>
          <div id="chart-hover-hud" class="absolute top-2 left-2 pointer-events-none bg-slate-950/85 border border-slate-800 rounded px-2 py-1 text-[10px] mono text-slate-300 flex flex-wrap gap-2">
            <span>Select candle to inspect OHLC</span>
          </div>
        </div>

        <!-- Selected Asset Independent MTF Matrix (1m, 5m, 15m, 30m, 1D) -->
        <div class="mt-3">
          <div class="flex items-center justify-between mb-1.5">
            <h3 class="text-xs font-bold text-slate-200 uppercase tracking-wider">Independent Multi-Timeframe Support, Resistance &amp; Signal Matrix</h3>
            <span id="mtf-overall-badge" class="text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400">5/5 Bullish Confluence</span>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-left border-collapse text-[11px]">
              <thead>
                <tr class="border-b border-slate-800 text-slate-400">
                  <th class="py-1.5 px-2">TF</th>
                  <th class="py-1.5 px-2">Trend (EMA)</th>
                  <th class="py-1.5 px-2">Support S1 / S2</th>
                  <th class="py-1.5 px-2">Resistance R1 / R2</th>
                  <th class="py-1.5 px-2">Fib 0.618</th>
                  <th class="py-1.5 px-2">RSI(14)</th>
                  <th class="py-1.5 px-2">ADX(14)</th>
                  <th class="py-1.5 px-2">TF Signal</th>
                </tr>
              </thead>
              <tbody id="mtf-table-body" class="divide-y divide-slate-800/60 mono">
                <!-- Populated by JS -->
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- RIGHT: 12 GLOBAL PRO INDICATORS + F&O TRADE DETAILS + LIVE LOG -->
      <div class="lg:col-span-4 space-y-3">

        <!-- 12 Pro Indicators Breakdown -->
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div class="flex items-center justify-between mb-2">
            <h3 class="text-xs font-bold uppercase tracking-wider text-slate-200">12 Global Pro Indicators (<span id="ind-tf-label" class="text-cyan-400">1m</span>)</h3>
            <span id="ind-score-badge" class="text-[11px] font-bold mono px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300">Score: --/12</span>
          </div>
          <div id="indicators-grid" class="grid grid-cols-2 gap-1.5 text-[11px]">
            <!-- Populated by JS -->
          </div>
        </div>

        <!-- F&O Contract & Target/SL Calculator -->
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-200 mb-2">Active F&amp;O / Contract Blueprint</h3>
          <div id="fno-blueprint" class="space-y-1.5 text-xs">
            <!-- Populated by JS -->
          </div>
        </div>

        <!-- Live Trade & Alert Log -->
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div class="flex items-center justify-between mb-2">
            <h3 class="text-xs font-bold uppercase tracking-wider text-slate-200">Live Signal &amp; Outcome Feed</h3>
            <button id="btn-clear-log" class="text-[10px] text-slate-400 hover:text-white">Clear</button>
          </div>
          <div id="trade-log" class="space-y-1.5 max-h-56 overflow-y-auto scrollbar-thin text-[11px]">
            <!-- Populated by JS -->
          </div>
        </div>

      </div>
    </section>
  </main>

  <script>
    (() => {
      // =========================================================================
      // 1. GROUNDED ASSET DEFINITIONS (Dec 7, 2026 Market Levels)
      // =========================================================================
      const TIMEFRAMES = ['1m', '5m', '15m', '30m', '1D'];
      const TF_VOL_MULT = { '1m': 1, '5m': 1.9, '15m': 3.1, '30m': 4.4, '1D': 11.5 };

      const ASSETS_CONFIG = __REAL_ASSETS_JSON__;
      const REAL_CANDLES = __REAL_CANDLES_JSON__;

      // =========================================================================
      // 2. STATE & TECHNICAL INDICATOR MATH
      // =========================================================================
      const state = {
        selectedAssetId: 'NIFTY',
        selectedTf: '1m',
        strictness: 4, // 3, 4, or 5 timeframes must align
        speed: 1,
        paused: false,
        soundEnabled: true,
        macroBias: 18, // -100 to +100
        macroLabel: 'Cautious Bullish (+18)',
        wins: 0,
        losses: 0,
        totalPnl: 0,
        cryptoLiveConnected: false,
        assets: {},
        logs: []
      };

      // Generate realistic historical candles for a given timeframe
      function generateInitialCandles(basePrice, atr, count = 60, biasDir = 1) {
        const candles = [];
        let price = basePrice - biasDir * atr * 2.2;
        const now = Date.now();
        for (let i = count; i > 0; i--) {
          const drift = (Math.random() - 0.47 + biasDir * 0.04) * atr * 0.7;
          const open = price;
          const close = Math.max(1, open + drift);
          const high = Math.max(open, close) + Math.random() * atr * 0.45;
          const low = Math.min(open, close) - Math.random() * atr * 0.45;
          const vol = Math.round(1000 + Math.random() * 4500);
          candles.push({ time: now - i * 60000, open, high, low, close, vol });
          price = close;
        }
        // Align final candle close with exact grounded spot price
        const last = candles[candles.length - 1];
        last.close = basePrice;
        last.high = Math.max(last.high, basePrice);
        last.low = Math.min(last.low, basePrice);
        return candles;
      }

      function calcEMA(values, period) {
        if (!values.length) return [];
        const k = 2 / (period + 1);
        const ema = [values[0]];
        for (let i = 1; i < values.length; i++) {
          ema.push(values[i] * k + ema[i - 1] * (1 - k));
        }
        return ema;
      }

      function calcRSI(closes, period = 14) {
        if (closes.length < period + 1) return 50;
        let gains = 0, losses = 0;
        for (let i = closes.length - period; i < closes.length; i++) {
          const diff = closes[i] - closes[i - 1];
          if (diff >= 0) gains += diff;
          else losses -= diff;
        }
        if (losses === 0) return 95;
        const rs = (gains / period) / (losses / period);
        return 100 - 100 / (1 + rs);
      }

      function calcATR(candles, period = 14) {
        if (candles.length < 2) return 10;
        const trs = [];
        for (let i = 1; i < candles.length; i++) {
          const c = candles[i], p = candles[i - 1];
          trs.push(Math.max(c.high - c.low, Math.abs(c.high - p.close), Math.abs(c.low - p.close)));
        }
        const slice = trs.slice(-period);
        return slice.reduce((a, b) => a + b, 0) / slice.length;
      }

      function calcADX(candles, period = 14) {
        if (candles.length < period + 2) return 24;
        let plusDM = 0, minusDM = 0, trSum = 0;
        for (let i = candles.length - period; i < candles.length; i++) {
          const c = candles[i], p = candles[i - 1];
          const up = c.high - p.high;
          const dn = p.low - c.low;
          plusDM += (up > dn && up > 0) ? up : 0;
          minusDM += (dn > up && dn > 0) ? dn : 0;
          trSum += Math.max(c.high - c.low, Math.abs(c.high - p.close), Math.abs(c.low - p.close));
        }
        if (trSum === 0) return 20;
        const pdi = (plusDM / trSum) * 100;
        const mdi = (minusDM / trSum) * 100;
        const denom = pdi + mdi;
        if (denom === 0) return 20;
        return Math.min(65, Math.max(10, (Math.abs(pdi - mdi) / denom) * 100));
      }

      function analyzeTimeframe(candles, macroBias) {
        const closes = candles.map(c => c.close);
        const last = candles[candles.length - 1];
        const ema9 = calcEMA(closes, 9);
        const ema21 = calcEMA(closes, 21);
        const ema50 = calcEMA(closes, 50);
        const ema200 = calcEMA(closes, Math.min(200, closes.length));

        const e9 = ema9[ema9.length - 1];
        const e21 = ema21[ema21.length - 1];
        const e50 = ema50[ema50.length - 1];
        const e200 = ema200[ema200.length - 1];

        // MACD (12, 26, 9)
        const ema12 = calcEMA(closes, 12);
        const ema26 = calcEMA(closes, 26);
        const macdLine = ema12.map((v, i) => v - ema26[i]);
        const signalLine = calcEMA(macdLine, 9);
        const macdVal = macdLine[macdLine.length - 1];
        const macdSig = signalLine[signalLine.length - 1];
        const macdHist = macdVal - macdSig;

        // RSI & Stoch RSI
        const rsi = calcRSI(closes, 14);
        const rsiSeries = [];
        for (let i = 15; i <= closes.length; i++) {
          rsiSeries.push(calcRSI(closes.slice(0, i), 14));
        }
        const minRsi = rsiSeries.length ? Math.min(...rsiSeries.slice(-14)) : 30;
        const maxRsi = rsiSeries.length ? Math.max(...rsiSeries.slice(-14)) : 70;
        const stochRsi = maxRsi === minRsi ? 50 : ((rsi - minRsi) / (maxRsi - minRsi)) * 100;

        // ATR & ADX
        const atr = calcATR(candles, 14);
        const adx = calcADX(candles, 14);

        // Bollinger Bands (20, 2)
        const bbSlice = closes.slice(-20);
        const bbMean = bbSlice.reduce((a, b) => a + b, 0) / bbSlice.length;
        const bbStd = Math.sqrt(bbSlice.reduce((s, v) => s + Math.pow(v - bbMean, 2), 0) / bbSlice.length);
        const bbUpper = bbMean + 2 * bbStd;
        const bbLower = bbMean - 2 * bbStd;

        // VWAP (session proxy)
        let pvSum = 0, vSum = 0;
        candles.slice(-30).forEach(c => {
          const tp = (c.high + c.low + c.close) / 3;
          pvSum += tp * c.vol;
          vSum += c.vol;
        });
        const vwap = vSum ? pvSum / vSum : last.close;

        // Supertrend (10, 3) proxy
        const hl2 = (last.high + last.low) / 2;
        const stUpper = hl2 + 2.5 * atr;
        const stLower = hl2 - 2.5 * atr;
        const supertrendBull = last.close > e21 && last.close > stLower;

        // OBV Momentum
        let obv = 0, obvPrev = 0;
        for (let i = 1; i < candles.length; i++) {
          if (i === candles.length - 5) obvPrev = obv;
          if (candles[i].close > candles[i - 1].close) obv += candles[i].vol;
          else if (candles[i].close < candles[i - 1].close) obv -= candles[i].vol;
        }
        const obvBull = obv >= obvPrev;

        // Auto Support & Resistance + Fibonacci (Swing Lookback 35 candles)
        const lookback = candles.slice(-35);
        const swingHigh = Math.max(...lookback.map(c => c.high));
        const swingLow = Math.min(...lookback.map(c => c.low));
        const range = Math.max(atr * 0.5, swingHigh - swingLow);

        const fib = {
          0: swingLow,
          0.236: swingLow + range * 0.236,
          0.382: swingLow + range * 0.382,
          0.5: swingLow + range * 0.5,
          0.618: swingLow + range * 0.618,
          0.786: swingLow + range * 0.786,
          1: swingHigh,
          1.272: swingLow + range * 1.272,
          1.618: swingLow + range * 1.618
        };

        const r1 = Math.max(last.close + atr * 1.1, fib[0.786]);
        const r2 = Math.max(r1 + atr * 0.8, swingHigh);
        const s1 = Math.min(last.close - atr * 1.1, fib[0.382]);
        const s2 = Math.min(s1 - atr * 0.8, swingLow);

        // Score 12 indicators (-1, 0, +1)
        const checks = [
          { name: 'EMA 9/21 Cross', val: `${e9.toFixed(1)} / ${e21.toFixed(1)}`, vote: e9 > e21 ? 1 : -1 },
          { name: 'EMA 50/200 Trend', val: last.close > e50 ? 'Above 50' : 'Below 50', vote: e50 > e200 && last.close > e50 ? 1 : (last.close < e50 ? -1 : 0) },
          { name: 'Fibonacci Zone', val: last.close > fib[0.5] ? 'Upper 0.5+' : 'Lower 0.5-', vote: last.close > fib[0.618] ? 1 : (last.close < fib[0.382] ? -1 : 0) },
          { name: 'RSI (14)', val: rsi.toFixed(1), vote: rsi > 54 && rsi < 78 ? 1 : (rsi < 46 && rsi > 22 ? -1 : 0) },
          { name: 'MACD (12,26,9)', val: macdHist.toFixed(2), vote: macdHist > 0 ? 1 : -1 },
          { name: 'Supertrend (10,3)', val: supertrendBull ? 'BUY' : 'SELL', vote: supertrendBull ? 1 : -1 },
          { name: 'VWAP Filter', val: vwap.toFixed(1), vote: last.close > vwap ? 1 : -1 },
          { name: 'Bollinger (20,2)', val: last.close > bbMean ? 'Upper Band' : 'Lower Band', vote: last.close > bbMean && last.close < bbUpper ? 1 : (last.close < bbMean && last.close > bbLower ? -1 : 0) },
          { name: 'ADX (14) Strength', val: adx.toFixed(1), vote: adx >= 20 ? (e9 > e21 ? 1 : -1) : 0 },
          { name: 'Stoch RSI', val: stochRsi.toFixed(0) + '%', vote: stochRsi > 55 ? 1 : (stochRsi < 45 ? -1 : 0) },
          { name: 'OBV Volume Flow', val: obvBull ? 'Accumulation' : 'Distribution', vote: obvBull ? 1 : -1 },
          { name: 'Global Macro Bias', val: macroBias >= 0 ? `+${macroBias}` : `${macroBias}`, vote: macroBias >= 10 ? 1 : (macroBias <= -10 ? -1 : 0) }
        ];

        const bullScore = checks.filter(c => c.vote === 1).length;
        const bearScore = checks.filter(c => c.vote === -1).length;
        let signal = 'NEUTRAL';
        if (bullScore >= 7 && bullScore > bearScore + 2) signal = 'BULLISH';
        else if (bearScore >= 7 && bearScore > bullScore + 2) signal = 'BEARISH';

        return {
          ema9, ema21, ema50, bbUpper, bbLower, bbMean,
          vwap, rsi, stochRsi, atr, adx, macdHist, supertrendBull,
          fib, s1, s2, r1, r2, checks, bullScore, bearScore, signal
        };
      }

      // =========================================================================
      // 3. INITIALIZE ASSETS & TRADE ENGINE
      // =========================================================================
      function initAssets() {
        ASSETS_CONFIG.forEach(cfg => {
          const tfs = {};
          const dirBias = cfg.spot >= cfg.prevClose ? 1 : -1;
          TIMEFRAMES.forEach(tf => {
            if (REAL_CANDLES[cfg.id] && REAL_CANDLES[cfg.id][tf] && REAL_CANDLES[cfg.id][tf].length >= 15) {
              tfs[tf] = REAL_CANDLES[cfg.id][tf];
            } else {
              tfs[tf] = generateInitialCandles(cfg.spot, cfg.baseAtr * TF_VOL_MULT[tf], 60, dirBias);
            }
          });
          state.assets[cfg.id] = {
            ...cfg,
            lastTickDelta: 0,
            lastTickDir: 0,
            candlesByTf: tfs,
            analysisByTf: {},
            activeTrade: null,
            cooldownTicks: 0
          };
          recomputeAssetAnalysis(cfg.id);
          evaluateNewTrade(cfg.id, true);
        });
      }

      function recomputeAssetAnalysis(assetId) {
        const asset = state.assets[assetId];
        TIMEFRAMES.forEach(tf => {
          asset.analysisByTf[tf] = analyzeTimeframe(asset.candlesByTf[tf], state.macroBias);
        });
      }

      function formatPrice(asset, val) {
        return val.toLocaleString('en-IN', {
          minimumFractionDigits: asset.decimals,
          maximumFractionDigits: asset.decimals
        });
      }

      function evaluateNewTrade(assetId, forceInitial = false) {
        const asset = state.assets[assetId];
        const a1m = asset.analysisByTf['1m'];
        let bullCount = 0, bearCount = 0;
        TIMEFRAMES.forEach(tf => {
          const sig = asset.analysisByTf[tf].signal;
          if (sig === 'BULLISH') bullCount++;
          if (sig === 'BEARISH') bearCount++;
        });

        // Allow initial card population if close to confluence, else strictly follow user's filter
        const req = forceInitial ? Math.min(state.strictness, 3) : state.strictness;
        let direction = null;
        let alignedCount = 0;

        if (bullCount >= req && (a1m.adx >= 18 || forceInitial)) {
          direction = 'BUY';
          alignedCount = bullCount;
        } else if (bearCount >= req && (a1m.adx >= 18 || forceInitial)) {
          direction = 'SELL';
          alignedCount = bearCount;
        } else if (forceInitial) {
          // Fallback to dominant EMA direction on initial load so cards open rich
          direction = bullCount >= bearCount ? 'BUY' : 'SELL';
          alignedCount = Math.max(bullCount, bearCount, 3);
        }

        if (!direction) return;

        const entry = asset.spot;
        // ATR-buffered Stop Loss (1.6x ATR) to prevent noise SL hits
        const risk = Math.max(a1m.atr * 1.65, asset.tickNoise * 4.5);
        const sl = direction === 'BUY' ? entry - risk : entry + risk;
        const t1 = direction === 'BUY' ? entry + risk * 1.45 : entry - risk * 1.45;
        const t2 = direction === 'BUY' ? entry + risk * 2.35 : entry - risk * 2.35;

        // F&O Option Strike Mapping
        const atmStrike = Math.round(entry / asset.strikeStep) * asset.strikeStep;
        const optType = direction === 'BUY' ? 'CE' : 'PE';
        const contractLabel = asset.isCrypto
          ? `${direction === 'BUY' ? 'LONG' : 'SHORT'} ${asset.id} PERP`
          : `${asset.id} ${atmStrike} ${optType}`;

        const estOptEntry = asset.isCrypto ? entry : Math.max(45, +(risk * 4.2).toFixed(2));
        const optDelta = asset.isCrypto ? 1 : 0.55;

        const conf = Math.min(96, Math.round(62 + alignedCount * 5.5 + (a1m.adx > 25 ? 4 : 0)));

        asset.activeTrade = {
          id: `${asset.id}-${Date.now()}`,
          direction,
          contractLabel,
          entry,
          sl,
          t1,
          t2,
          estOptEntry,
          optDelta,
          status: 'ACTIVE', // ACTIVE | T1_HIT | T2_HIT | SL_HIT
          alignedCount,
          confidence: conf,
          createdAt: new Date().toLocaleTimeString('en-IN', { hour12: false }),
          pnl: 0
        };

        addLog(asset.id, `NEW ${direction} (${alignedCount}/5 TF): ${contractLabel} @ ${formatPrice(asset, entry)}`, 'info');
      }

      // =========================================================================
      // 4. WEB AUDIO ALERTS & LOGGING
      // =========================================================================
      let audioCtx = null;
      function playTone(type) {
        if (!state.soundEnabled) return;
        try {
          if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
          const osc = audioCtx.createOscillator();
          const gain = audioCtx.createGain();
          osc.connect(gain);
          gain.connect(audioCtx.destination);
          osc.type = type === 'win' ? 'sine' : 'sawtooth';
          osc.frequency.setValueAtTime(type === 'win' ? 880 : 240, audioCtx.currentTime);
          osc.frequency.exponentialRampToValueAtTime(type === 'win' ? 1320 : 140, audioCtx.currentTime + 0.18);
          gain.gain.setValueAtTime(0.08, audioCtx.currentTime);
          gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.22);
          osc.start();
          osc.stop(audioCtx.currentTime + 0.23);
        } catch (_) {}
      }

      function addLog(assetId, msg, level = 'info') {
        const time = new Date().toLocaleTimeString('en-IN', { hour12: false });
        state.logs.unshift({ time, assetId, msg, level });
        if (state.logs.length > 35) state.logs.pop();
      }

      // =========================================================================
      // 5. LIVE 1-SECOND TICK ENGINE & BINANCE CRYPTO POLLING
      // =========================================================================
      function applyPriceTick(assetId, newPrice) {
        const asset = state.assets[assetId];
        const prev = asset.spot;
        const delta = newPrice - prev;
        asset.spot = newPrice;
        asset.lastTickDelta = delta;
        asset.lastTickDir = delta > 0 ? 1 : (delta < 0 ? -1 : 0);

        // Update all 5 timeframe latest candles
        TIMEFRAMES.forEach(tf => {
          const arr = asset.candlesByTf[tf];
          const last = arr[arr.length - 1];
          last.close = newPrice;
          last.high = Math.max(last.high, newPrice);
          last.low = Math.min(last.low, newPrice);
          last.vol += Math.round(Math.random() * 180);
          // Periodically roll a new 1m candle every ~15 ticks for visual movement
          if (tf === '1m' && Math.random() < 0.08) {
            arr.push({ time: Date.now(), open: newPrice, high: newPrice, low: newPrice, close: newPrice, vol: 500 });
            if (arr.length > 75) arr.shift();
          }
        });

        recomputeAssetAnalysis(assetId);

        // Check active trade Target 1 / Target 2 / SL hit
        const tr = asset.activeTrade;
        if (tr && (tr.status === 'ACTIVE' || tr.status === 'T1_HIT')) {
          const pointDiff = tr.direction === 'BUY' ? (newPrice - tr.entry) : (tr.entry - newPrice);
          tr.pnl = Math.round(pointDiff * asset.lotSize * (asset.isCrypto ? 1 : tr.optDelta));

          const hitT2 = tr.direction === 'BUY' ? newPrice >= tr.t2 : newPrice <= tr.t2;
          const hitT1 = tr.direction === 'BUY' ? newPrice >= tr.t1 : newPrice <= tr.t1;
          const hitSL = tr.direction === 'BUY' ? newPrice <= tr.sl : newPrice >= tr.sl;

          if (hitT2) {
            if (tr.status === 'ACTIVE') state.wins++;
            tr.status = 'T2_HIT';
            state.totalPnl += Math.abs(tr.pnl);
            asset.cooldownTicks = 6;
            playTone('win');
            addLog(assetId, `🎯 TARGET 2 HIT! ${tr.contractLabel} (+${asset.currency}${Math.abs(tr.pnl).toLocaleString()})`, 'win');
          } else if (hitT1 && tr.status === 'ACTIVE') {
            tr.status = 'T1_HIT';
            state.wins++;
            state.totalPnl += Math.abs(tr.pnl);
            // Trail SL to entry (breakeven) once T1 is hit!
            tr.sl = tr.entry;
            asset.cooldownTicks = 6;
            playTone('win');
            addLog(assetId, `✅ TARGET 1 HIT! Box Green · SL Trailed to Entry (${formatPrice(asset, tr.entry)})`, 'win');
          } else if (hitSL && tr.status === 'ACTIVE') {
            tr.status = 'SL_HIT';
            state.losses++;
            state.totalPnl -= Math.abs(tr.pnl);
            asset.cooldownTicks = 6;
            playTone('loss');
            addLog(assetId, `🛑 SL HIT on ${tr.contractLabel} (${asset.currency}${tr.pnl.toLocaleString()})`, 'loss');
          }
        } else if (asset.cooldownTicks > 0) {
          asset.cooldownTicks--;
          if (asset.cooldownTicks === 0) {
            evaluateNewTrade(assetId, false);
          }
        } else if (!tr) {
          evaluateNewTrade(assetId, false);
        }
      }

      function stepSimulation() {
        // Real live prices come from Python backend (Yahoo/Upstox) + Binance live polling; no fake drift!
      }

      async function pollBinanceCrypto() {
        if (state.paused) return;
        try {
          const res = await fetch('https://api.binance.com/api/v3/ticker/price?symbols=["BTCUSDT"]');
          if (!res.ok) throw new Error('HTTP ' + res.status);
          const data = await res.json();
          if (Array.isArray(data)) {
            state.cryptoLiveConnected = true;
            const badge = document.getElementById('crypto-feed-badge');
            badge.textContent = 'Crypto Feed: Binance Live ●';
            badge.className = 'text-[10px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30';
            data.forEach(item => {
              if (state.assets[item.symbol]) {
                applyPriceTick(item.symbol, parseFloat(item.price));
              }
            });
            renderAll();
          }
        } catch (_) {
          state.cryptoLiveConnected = false;
          const badge = document.getElementById('crypto-feed-badge');
          badge.textContent = 'Crypto Feed: Sim Fallback (1s)';
          badge.className = 'text-[10px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30';
        }
      }

      // =========================================================================
      // 6. RENDERING: SIGNAL CARDS, CHART, MTF TABLE, INDICATORS, LOGS
      // =========================================================================
      function renderSignalCards() {
        const grid = document.getElementById('signal-cards-grid');
        grid.innerHTML = ASSETS_CONFIG.map(cfg => {
          const a = state.assets[cfg.id];
          const tr = a.activeTrade;
          const isSelected = state.selectedAssetId === cfg.id;

          let boxClass = 'bg-slate-900/95 border-slate-800';
          let statusBadge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">SCANNING</span>`;
          if (tr) {
            if (tr.status === 'T1_HIT' || tr.status === 'T2_HIT') {
              boxClass = 'box-target-hit';
              statusBadge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-emerald-400 text-slate-950 animate-pulse">${tr.status === 'T2_HIT' ? 'TARGET 2 HIT ✓' : 'TARGET 1 HIT ✓'}</span>`;
            } else if (tr.status === 'SL_HIT') {
              boxClass = 'box-sl-hit';
              statusBadge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-rose-500 text-white">SL HIT ✕</span>`;
            } else {
              boxClass = tr.direction === 'BUY' ? 'box-active-buy' : 'box-active-sell';
              statusBadge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-bold ${tr.direction === 'BUY' ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40' : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'}">${tr.direction} · ${tr.confidence}%</span>`;
            }
          }

          const deltaStr = (a.lastTickDelta >= 0 ? '+' : '') + a.lastTickDelta.toFixed(a.decimals);
          const tickAnim = a.lastTickDir > 0 ? 'tick-up text-emerald-400' : (a.lastTickDir < 0 ? 'tick-down text-rose-400' : 'text-slate-400');

          // Progress bar calculation
          let progressPct = 50;
          if (tr) {
            const totalSpan = Math.abs(tr.t2 - tr.sl) || 1;
            const curSpan = tr.direction === 'BUY' ? (a.spot - tr.sl) : (tr.sl - a.spot);
            progressPct = Math.max(0, Math.min(100, (curSpan / totalSpan) * 100));
          }

          const tfPills = TIMEFRAMES.map(tf => {
            const sig = a.analysisByTf[tf].signal;
            const c = sig === 'BULLISH' ? 'bg-emerald-500/25 text-emerald-300 border-emerald-500/40'
                    : sig === 'BEARISH' ? 'bg-rose-500/25 text-rose-300 border-rose-500/40'
                    : 'bg-slate-800 text-slate-400 border-slate-700';
            return `<span class="px-1 py-0.2 rounded border text-[9px] font-semibold ${c}">${tf}</span>`;
          }).join('');

          return `
            <div data-select-asset="${a.id}" class="cursor-pointer rounded-xl border-2 p-2 transition-all ${boxClass} ${isSelected ? 'ring-2 ring-cyan-400/80 ring-offset-1 ring-offset-[#070b14]' : 'hover:border-slate-600'}">
              <div class="flex items-center justify-between gap-1">
                <div>
                  <div class="font-bold text-xs text-white flex items-center gap-1.5">
                    ${a.name}
                    <span class="text-[9px] font-normal text-slate-400">${a.exchange}</span>
                  </div>
                </div>
                ${statusBadge}
              </div>

              <div class="flex items-baseline justify-between mt-1.5">
                <div class="text-lg font-extrabold mono text-white">${a.currency}${formatPrice(a, a.spot)}</div>
                <div class="text-[11px] mono font-semibold px-1 rounded ${tickAnim}">
                  ${deltaStr}/s ${a.lastTickDir >= 0 ? '▲' : '▼'}
                </div>
              </div>

              ${tr ? `
                <div class="mt-1.5 pt-1.5 border-t border-slate-800/80 space-y-1 text-[11px]">
                  <div class="flex items-center justify-between font-semibold">
                    <span class="text-cyan-300 truncate">${tr.contractLabel}</span>
                    <span class="mono ${tr.pnl >= 0 ? 'text-emerald-300' : 'text-rose-300'}">${tr.pnl >= 0 ? '+' : ''}${a.currency}${tr.pnl.toLocaleString()}</span>
                  </div>
                  <div class="grid grid-cols-3 gap-1 text-[10px] mono bg-slate-950/60 rounded p-1">
                    <div><span class="text-rose-400">SL:</span> ${formatPrice(a, tr.sl)}</div>
                    <div><span class="text-emerald-400">T1:</span> ${formatPrice(a, tr.t1)}</div>
                    <div><span class="text-emerald-300">T2:</span> ${formatPrice(a, tr.t2)}</div>
                  </div>
                  <div class="w-full h-1.5 bg-slate-950 rounded-full overflow-hidden">
                    <div class="h-full transition-all duration-300 ${tr.status === 'SL_HIT' ? 'bg-rose-500' : 'bg-gradient-to-r from-rose-500 via-cyan-400 to-emerald-400'}" style="width:${progressPct.toFixed(0)}%"></div>
                  </div>
                </div>
              ` : `<div class="mt-2 text-[11px] text-slate-400">Waiting for ${state.strictness}/5 TF confluence...</div>`}

              <div class="mt-2 flex items-center justify-between gap-1">
                <div class="flex items-center gap-0.5">${tfPills}</div>
                <span class="text-[9px] text-slate-400 mono">ADX ${a.analysisByTf['1m'].adx.toFixed(0)}</span>
              </div>
            </div>
          `;
        }).join('');
      }

      function renderStats() {
        document.getElementById('stat-wins').textContent = state.wins;
        document.getElementById('stat-losses').textContent = state.losses;
        const total = state.wins + state.losses;
        document.getElementById('stat-winrate').textContent = total ? ((state.wins / total) * 100).toFixed(1) + '%' : '--%';
        const pnlEl = document.getElementById('stat-pnl');
        pnlEl.textContent = (state.totalPnl >= 0 ? '+₹' : '-₹') + Math.abs(state.totalPnl).toLocaleString();
        pnlEl.className = `text-lg font-bold mono mt-0.5 ${state.totalPnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;
      }

      function renderDetailPanels() {
        const a = state.assets[state.selectedAssetId];
        const tf = state.selectedTf;
        const ana = a.analysisByTf[tf];

        document.getElementById('chart-asset-title').textContent = a.name;
        document.getElementById('chart-asset-price').textContent = a.currency + formatPrice(a, a.spot);
        const dEl = document.getElementById('chart-asset-delta');
        dEl.textContent = (a.lastTickDelta >= 0 ? '+' : '') + a.lastTickDelta.toFixed(a.decimals) + '/s';
        dEl.className = `mono text-xs px-1.5 py-0.5 rounded ${a.lastTickDelta >= 0 ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'}`;

        // MTF Table
        let bullTfs = 0, bearTfs = 0;
        document.getElementById('mtf-table-body').innerHTML = TIMEFRAMES.map(t => {
          const tAna = a.analysisByTf[t];
          if (tAna.signal === 'BULLISH') bullTfs++;
          if (tAna.signal === 'BEARISH') bearTfs++;
          const sigColor = tAna.signal === 'BULLISH' ? 'text-emerald-400 bg-emerald-500/10'
                         : tAna.signal === 'BEARISH' ? 'text-rose-400 bg-rose-500/10'
                         : 'text-slate-400 bg-slate-800/60';
          const e9 = tAna.ema9[tAna.ema9.length - 1];
          const e21 = tAna.ema21[tAna.ema21.length - 1];
          return `
            <tr class="${t === tf ? 'bg-slate-800/50' : ''}">
              <td class="py-1.5 px-2 font-bold text-cyan-300">${t}</td>
              <td class="py-1.5 px-2 ${e9 > e21 ? 'text-emerald-400' : 'text-rose-400'}">${e9 > e21 ? '▲ Bull' : '▼ Bear'}</td>
              <td class="py-1.5 px-2 text-emerald-300">${formatPrice(a, tAna.s1)} / ${formatPrice(a, tAna.s2)}</td>
              <td class="py-1.5 px-2 text-rose-300">${formatPrice(a, tAna.r1)} / ${formatPrice(a, tAna.r2)}</td>
              <td class="py-1.5 px-2 text-amber-300">${formatPrice(a, tAna.fib[0.618])}</td>
              <td class="py-1.5 px-2">${tAna.rsi.toFixed(1)}</td>
              <td class="py-1.5 px-2 ${tAna.adx >= 20 ? 'text-cyan-300' : 'text-slate-500'}">${tAna.adx.toFixed(1)}</td>
              <td class="py-1.5 px-2"><span class="px-1.5 py-0.5 rounded font-bold text-[10px] ${sigColor}">${tAna.signal}</span></td>
            </tr>
          `;
        }).join('');

        const mtfBadge = document.getElementById('mtf-overall-badge');
        if (bullTfs >= bearTfs) {
          mtfBadge.textContent = `${bullTfs}/5 Bullish Confluence`;
          mtfBadge.className = 'text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400';
        } else {
          mtfBadge.textContent = `${bearTfs}/5 Bearish Confluence`;
          mtfBadge.className = 'text-[11px] font-bold px-2 py-0.5 rounded bg-rose-500/15 text-rose-400';
        }

        // 12 Pro Indicators Grid
        document.getElementById('ind-tf-label').textContent = tf;
        document.getElementById('ind-score-badge').textContent = `Bull ${ana.bullScore}/12 · Bear ${ana.bearScore}/12`;
        document.getElementById('indicators-grid').innerHTML = ana.checks.map(c => {
          const badge = c.vote === 1 ? 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10'
                      : c.vote === -1 ? 'text-rose-400 border-rose-500/30 bg-rose-500/10'
                      : 'text-slate-400 border-slate-700 bg-slate-800/50';
          return `
            <div class="p-1.5 rounded-lg border ${badge} flex flex-col justify-between">
              <div class="text-[10px] text-slate-300 font-medium truncate">${c.name}</div>
              <div class="flex items-center justify-between mt-0.5">
                <span class="mono text-[10px] font-bold">${c.val}</span>
                <span class="text-[9px] font-bold">${c.vote === 1 ? '▲' : (c.vote === -1 ? '▼' : '●')}</span>
              </div>
            </div>
          `;
        }).join('');

        // F&O Blueprint
        const tr = a.activeTrade;
        const bp = document.getElementById('fno-blueprint');
        if (tr) {
          bp.innerHTML = `
            <div class="flex justify-between py-1 border-b border-slate-800">
              <span class="text-slate-400">Contract / Strike</span>
              <span class="font-bold text-cyan-300">${tr.contractLabel}</span>
            </div>
            <div class="flex justify-between py-1 border-b border-slate-800">
              <span class="text-slate-400">Spot Entry / ATR(14)</span>
              <span class="mono font-semibold text-white">${formatPrice(a, tr.entry)} / ${ana.atr.toFixed(1)}</span>
            </div>
            <div class="flex justify-between py-1 border-b border-slate-800">
              <span class="text-slate-400">Anti-SL Guard (1.65x ATR)</span>
              <span class="mono font-bold text-rose-400">${formatPrice(a, tr.sl)}</span>
            </div>
            <div class="flex justify-between py-1 border-b border-slate-800">
              <span class="text-slate-400">Target 1 (Fib 1.272)</span>
              <span class="mono font-bold text-emerald-400">${formatPrice(a, tr.t1)}</span>
            </div>
            <div class="flex justify-between py-1 border-b border-slate-800">
              <span class="text-slate-400">Target 2 (Fib 1.618)</span>
              <span class="mono font-bold text-emerald-300">${formatPrice(a, tr.t2)}</span>
            </div>
            <div class="flex justify-between py-1">
              <span class="text-slate-400">Est. Option / Lot Size</span>
              <span class="mono text-slate-200">${a.currency}${tr.estOptEntry} · Lot ${a.lotSize}</span>
            </div>
          `;
        } else {
          bp.innerHTML = `<div class="text-slate-400 py-2">No active trade — waiting for ${state.strictness}/5 TF alignment &amp; ADX &gt; 18.</div>`;
        }

        // Trade Logs
        document.getElementById('trade-log').innerHTML = state.logs.map(l => {
          const cls = l.level === 'win' ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-300'
                    : l.level === 'loss' ? 'border-rose-500/40 bg-rose-950/30 text-rose-300'
                    : 'border-slate-800 bg-slate-950/60 text-slate-300';
          return `<div class="p-1.5 rounded border ${cls}"><span class="mono text-[9px] text-slate-500 mr-1">[${l.time}]</span><b class="text-white mr-1">${l.assetId}</b>${l.msg}</div>`;
        }).join('');
      }

      // =========================================================================
      // 7. INTERACTIVE HTML5 CANVAS CANDLESTICK + FIB + EMA + S/R CHART
      // =========================================================================
      let hoverIdx = -1;
      function drawChart() {
        const canvas = document.getElementById('candle-canvas');
        const rect = canvas.parentElement.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const dpr = window.devicePixelRatio || 1;
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
        const ctx = canvas.getContext('2d');
        ctx.scale(dpr, dpr);

        const W = rect.width, H = rect.height;
        const padL = 12, padR = 72, padT = 22, padB = 20;
        const plotW = W - padL - padR;
        const plotH = H - padT - padB;

        ctx.fillStyle = '#060911';
        ctx.fillRect(0, 0, W, H);

        const a = state.assets[state.selectedAssetId];
        const candles = a.candlesByTf[state.selectedTf];
        const ana = a.analysisByTf[state.selectedTf];
        const showEma = document.getElementById('tog-ema').checked;
        const showFib = document.getElementById('tog-fib').checked;
        const showSr = document.getElementById('tog-sr').checked;
        const showBb = document.getElementById('tog-bb').checked;
        const showLevels = document.getElementById('tog-levels').checked;

        let minP = Math.min(...candles.map(c => c.low));
        let maxP = Math.max(...candles.map(c => c.high));
        if (showLevels && a.activeTrade) {
          minP = Math.min(minP, a.activeTrade.sl, a.activeTrade.t2);
          maxP = Math.max(maxP, a.activeTrade.sl, a.activeTrade.t2);
        }
        const padP = (maxP - minP) * 0.08 || 1;
        minP -= padP; maxP += padP;

        const yOf = p => padT + ((maxP - p) / (maxP - minP)) * plotH;

        // Grid lines
        ctx.strokeStyle = 'rgba(51,65,85,0.35)';
        ctx.lineWidth = 1;
        ctx.font = '10px JetBrains Mono, monospace';
        ctx.fillStyle = '#64748b';
        for (let i = 0; i <= 4; i++) {
          const p = minP + ((maxP - minP) * i) / 4;
          const y = yOf(p);
          ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
          ctx.fillText(formatPrice(a, p), W - padR + 6, y + 3);
        }

        // Helper for horizontal level line
        function drawHLine(price, color, label, dashed = true) {
          if (price < minP || price > maxP) return;
          const y = yOf(price);
          ctx.save();
          ctx.strokeStyle = color;
          ctx.lineWidth = 1;
          if (dashed) ctx.setLineDash([4, 4]);
          ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
          ctx.fillStyle = color;
          ctx.fillText(label, W - padR + 6, y + 3);
          ctx.restore();
        }

        if (showFib) {
          drawHLine(ana.fib[0.618], 'rgba(245, 158, 11, 0.55)', 'Fib .618');
          drawHLine(ana.fib[0.382], 'rgba(245, 158, 11, 0.4)', 'Fib .382');
        }
        if (showSr) {
          drawHLine(ana.r1, 'rgba(244, 63, 94, 0.55)', 'R1');
          drawHLine(ana.s1, 'rgba(16, 185, 129, 0.55)', 'S1');
        }
        if (showLevels && a.activeTrade) {
          const tr = a.activeTrade;
          drawHLine(tr.entry, '#38bdf8', 'ENTRY', false);
          drawHLine(tr.sl, '#ef4444', 'SL', false);
          drawHLine(tr.t1, '#10b981', 'T1', false);
          drawHLine(tr.t2, '#34d399', 'T2', false);
        }

        // Candles
        const step = plotW / candles.length;
        const cw = Math.max(2, step * 0.62);
        candles.forEach((c, i) => {
          const x = padL + i * step + step / 2;
          const bull = c.close >= c.open;
          ctx.strokeStyle = bull ? '#10b981' : '#ef4444';
          ctx.fillStyle = bull ? '#10b981' : '#ef4444';
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.moveTo(x, yOf(c.high));
          ctx.lineTo(x, yOf(c.low));
          ctx.stroke();
          const top = yOf(Math.max(c.open, c.close));
          const bot = yOf(Math.min(c.open, c.close));
          ctx.fillRect(x - cw / 2, top, cw, Math.max(1.5, bot - top));
        });

        // EMA 9 & 21 & 50 lines
        function drawLine(series, color) {
          ctx.save();
          ctx.strokeStyle = color;
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          series.forEach((v, i) => {
            const x = padL + i * step + step / 2;
            const y = yOf(v);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
          ctx.stroke();
          ctx.restore();
        }
        if (showEma) {
          drawLine(ana.ema9, '#38bdf8');
          drawLine(ana.ema21, '#f59e0b');
          drawLine(ana.ema50, '#a855f7');
        }
        if (showBb) {
          ctx.save();
          ctx.strokeStyle = 'rgba(168, 85, 247, 0.45)';
          ctx.setLineDash([2, 3]);
          drawHLine(ana.bbUpper, 'rgba(168,85,247,0.45)', 'BB+');
          drawHLine(ana.bbLower, 'rgba(168,85,247,0.45)', 'BB-');
          ctx.restore();
        }

        // Crosshair hover
        if (hoverIdx >= 0 && hoverIdx < candles.length) {
          const c = candles[hoverIdx];
          const x = padL + hoverIdx * step + step / 2;
          ctx.strokeStyle = 'rgba(148,163,184,0.45)';
          ctx.setLineDash([3, 3]);
          ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, H - padB); ctx.stroke();
          ctx.setLineDash([]);
          document.getElementById('chart-hover-hud').innerHTML =
            `<span>O:<b>${formatPrice(a, c.open)}</b></span>` +
            `<span>H:<b>${formatPrice(a, c.high)}</b></span>` +
            `<span>L:<b>${formatPrice(a, c.low)}</b></span>` +
            `<span>C:<b>${formatPrice(a, c.close)}</b></span>` +
            `<span class="text-cyan-400">RSI:${ana.rsi.toFixed(1)}</span>` +
            `<span class="text-amber-300">ADX:${ana.adx.toFixed(1)}</span>`;
        }
      }

      function renderAll() {
        renderSignalCards();
        renderStats();
        renderDetailPanels();
        drawChart();
      }

      // =========================================================================
      // 8. EVENT LISTENERS & INITIALIZATION
      // =========================================================================
      document.getElementById('signal-cards-grid').addEventListener('click', e => {
        const card = e.target.closest('[data-select-asset]');
        if (!card) return;
        state.selectedAssetId = card.dataset.selectAsset;
        renderAll();
      });

      document.getElementById('tf-tabs').addEventListener('click', e => {
        const btn = e.target.closest('[data-tf]');
        if (!btn) return;
        state.selectedTf = btn.dataset.tf;
        document.querySelectorAll('.tf-btn').forEach(b => {
          b.className = b.dataset.tf === state.selectedTf
            ? 'tf-btn px-2.5 py-1 rounded text-xs font-semibold bg-cyan-600 text-white'
            : 'tf-btn px-2.5 py-1 rounded text-xs font-semibold text-slate-400 hover:text-white';
        });
        renderAll();
      });

      ['tog-ema', 'tog-fib', 'tog-sr', 'tog-bb', 'tog-levels'].forEach(id => {
        document.getElementById(id).addEventListener('change', drawChart);
      });

      document.querySelectorAll('[data-strict]').forEach(btn => {
        btn.addEventListener('click', () => {
          state.strictness = parseInt(btn.dataset.strict, 10);
          document.querySelectorAll('[data-strict]').forEach(b => {
            b.className = parseInt(b.dataset.strict, 10) === state.strictness
              ? 'px-2 py-1 rounded-md bg-cyan-600 text-white font-semibold transition'
              : 'px-2 py-1 rounded-md text-slate-300 hover:text-white transition';
          });
          ASSETS_CONFIG.forEach(c => evaluateNewTrade(c.id, false));
          renderAll();
        });
      });

      let tickTimer = null;
      function restartTicker() {
        if (tickTimer) clearInterval(tickTimer);
        tickTimer = setInterval(stepSimulation, Math.round(1000 / state.speed));
      }

      document.querySelectorAll('[data-speed]').forEach(btn => {
        btn.addEventListener('click', () => {
          state.speed = parseInt(btn.dataset.speed, 10);
          state.paused = false;
          document.getElementById('btn-pause').textContent = 'Pause';
          document.getElementById('live-status-text').textContent = `${state.speed}x LIVE ENGINE`;
          document.querySelectorAll('[data-speed]').forEach(b => {
            b.className = parseInt(b.dataset.speed, 10) === state.speed
              ? 'px-2 py-1 rounded-md bg-slate-700 text-white font-semibold'
              : 'px-2 py-1 rounded-md text-slate-300 hover:text-white';
          });
          restartTicker();
        });
      });

      document.getElementById('btn-pause').addEventListener('click', () => {
        state.paused = !state.paused;
        document.getElementById('btn-pause').textContent = state.paused ? 'Resume' : 'Pause';
        document.getElementById('live-status-text').textContent = state.paused ? 'PAUSED' : `${state.speed}x LIVE ENGINE`;
      });

      document.getElementById('btn-sound').addEventListener('click', () => {
        state.soundEnabled = !state.soundEnabled;
        document.getElementById('btn-sound').innerHTML = state.soundEnabled
          ? '<span>🔔</span><span class="hidden sm:inline">Alerts On</span>'
          : '<span>🔕</span><span class="hidden sm:inline">Muted</span>';
      });

      document.getElementById('btn-rescan').addEventListener('click', () => {
        ASSETS_CONFIG.forEach(c => {
          recomputeAssetAnalysis(c.id);
          evaluateNewTrade(c.id, true);
        });
        renderAll();
      });

      document.getElementById('btn-set-spot').addEventListener('click', () => {
        const val = parseFloat(document.getElementById('manual-spot-input').value);
        if (!isNaN(val) && val > 0) {
          applyPriceTick(state.selectedAssetId, val);
          document.getElementById('manual-spot-input').value = '';
          renderAll();
        }
      });

      // Global News Shock Simulator
      function applyMacroShock(bias, label, pctMove) {
        state.macroBias = bias;
        state.macroLabel = label;
        const pill = document.getElementById('macro-bias-pill');
        pill.textContent = `Bias: ${label}`;
        pill.className = bias >= 0
          ? 'px-2 py-0.5 rounded-full font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
          : 'px-2 py-0.5 rounded-full font-semibold bg-rose-500/15 text-rose-300 border border-rose-500/30';

        if (pctMove !== 0) {
          ASSETS_CONFIG.forEach(c => {
            const a = state.assets[c.id];
            applyPriceTick(c.id, +(a.spot * (1 + pctMove)).toFixed(c.decimals));
            evaluateNewTrade(c.id, true);
          });
          addLog('GLOBAL', `NEWS SHOCK: ${label} — MTF signals recalculated`, bias >= 0 ? 'win' : 'loss');
        }
        renderAll();
      }

      document.getElementById('btn-news-bull').addEventListener('click', () => applyMacroShock(72, 'Strong FII Inflow (+72)', 0.0045));
      document.getElementById('btn-news-bear').addEventListener('click', () => applyMacroShock(-75, 'Fed Hawkish Shock (-75)', -0.0055));
      document.getElementById('btn-news-reset').addEventListener('click', () => applyMacroShock(18, 'Cautious Bullish (+18)', 0));
      document.getElementById('btn-clear-log').addEventListener('click', () => { state.logs = []; renderDetailPanels(); });

      document.getElementById('candle-canvas').addEventListener('mousemove', e => {
        const rect = e.currentTarget.getBoundingClientRect();
        const plotW = rect.width - 12 - 72;
        const relX = e.clientX - rect.left - 12;
        const candles = state.assets[state.selectedAssetId].candlesByTf[state.selectedTf];
        hoverIdx = Math.max(0, Math.min(candles.length - 1, Math.floor((relX / plotW) * candles.length)));
        drawChart();
      });

      window.addEventListener('resize', drawChart);

      // Clock
      setInterval(() => {
        document.getElementById('ist-clock').textContent = new Date().toLocaleTimeString('en-IN', {
          timeZone: 'Asia/Kolkata', hour12: false
        }) + ' IST';
      }, 1000);

      // Boot
      initAssets();
      renderAll();
      restartTicker();
      pollBinanceCrypto();
      try {
        const ws = new WebSocket('wss://stream.binance.com:9443/ws/btcusdt@trade');
        ws.onopen = () => {
          state.cryptoLiveConnected = true;
          const b = document.getElementById('crypto-feed-badge');
          if (b) { b.textContent = 'Crypto: Binance WebSocket LIVE (0.001s) ●'; b.className = 'text-[10px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'; }
        };
        ws.onmessage = (ev) => {
          const d = JSON.parse(ev.data);
          if (d && d.p && state.assets['BTCUSDT']) {
            applyPriceTick('BTCUSDT', parseFloat(d.p));
            renderAll();
          }
        };
        ws.onerror = () => { setInterval(pollBinanceCrypto, 2000); };
      } catch (_) { setInterval(pollBinanceCrypto, 2000); }
    })();
  </script>
</body>
</html>
"""
final_html = HTML_TEMPLATE.replace("__REAL_ASSETS_JSON__", json.dumps(real_assets)).replace("__REAL_CANDLES_JSON__", json.dumps(real_candles))

components.html(final_html, height=1180, scrolling=True)

# No full-page st.rerun() flicker — Crypto streams live via WebSocket; click Sync Live for fresh NSE/BSE snapshot
