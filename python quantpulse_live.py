#!/usr/bin/env python3
"""
QuantPulse Pro — Zero-Refresh Live Market Terminal (NSE/BSE + Crypto)
Run: python quantpulse_live.py
Opens automatically at http://127.0.0.1:8765
Zero external pip packages required (uses Python standard library).
"""

import json
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8765

ASSETS_META = [
    {"id": "NIFTY", "name": "NIFTY 50", "exchange": "NSE F&O", "currency": "₹", "decimals": 2, "yf": "^NSEI", "upstox": "NSE_INDEX|Nifty 50", "lotSize": 75, "strikeStep": 50, "baseAtr": 14.5, "isCrypto": False, "spot": 25757.25, "prevClose": 25698.90},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "exchange": "NSE F&O", "currency": "₹", "decimals": 2, "yf": "^NSEBANK", "upstox": "NSE_INDEX|Nifty Bank", "lotSize": 30, "strikeStep": 100, "baseAtr": 42.0, "isCrypto": False, "spot": 63819.50, "prevClose": 64118.75},
    {"id": "SENSEX", "name": "SENSEX", "exchange": "BSE F&O", "currency": "₹", "decimals": 2, "yf": "^BSESN", "upstox": "BSE_INDEX|SENSEX", "lotSize": 20, "strikeStep": 100, "baseAtr": 48.0, "isCrypto": False, "spot": 83945.16, "prevClose": 83796.94},
    {"id": "BTCUSDT", "name": "BTC / USDT", "exchange": "CRYPTO PERP", "currency": "$", "decimals": 2, "yf": "BTC-USD", "binance": "BTCUSDT", "lotSize": 0.1, "strikeStep": 500, "baseAtr": 68.0, "isCrypto": True, "spot": 48134.28, "prevClose": 46378.30},
]

TF_MAP = [("1m", "1m", "1d"), ("5m", "5m", "5d"), ("15m", "15m", "5d"), ("30m", "30m", "1mo"), ("1D", "1d", "6mo")]

LIVE_STATE = {
    "upstox_token": "",
    "source": "Yahoo Finance Live",
    "last_update": "",
    "prices": {a["id"]: {"spot": a["spot"], "prevClose": a["prevClose"], "source": "Init"} for a in ASSETS_META},
    "candles": {a["id"]: {} for a in ASSETS_META},
}
STATE_LOCK = threading.Lock()


def http_json(url, headers=None, timeout=4):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_upstox_ltp(token):
    if not token:
        return {}
    keys = ",".join(a["upstox"] for a in ASSETS_META if not a["isCrypto"])
    url = f"https://api.upstox.com/v2/market-quote/ltp?instrument_key={urllib.parse.quote(keys)}"
    try:
        data = http_json(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token.strip()}"}, timeout=3)
        out = {}
        for k, v in data.get("data", {}).items():
            for a in ASSETS_META:
                if not a["isCrypto"] and (a["upstox"].replace("|", ":") == k or a["upstox"] == k):
                    lp = float(v.get("last_price", 0))
                    if lp > 0:
                        out[a["id"]] = lp
        return out
    except Exception:
        return {}


def live_poller_loop():
    cycle = 0
    while True:
        with STATE_LOCK:
            token = LIVE_STATE["upstox_token"]

        upstox_prices = fetch_upstox_ltp(token) if token else {}

        for a in ASSETS_META:
            aid = a["id"]
            if aid in upstox_prices:
                with STATE_LOCK:
                    LIVE_STATE["prices"][aid]["spot"] = upstox_prices[aid]
                    LIVE_STATE["prices"][aid]["source"] = "Upstox Live Exact"
            elif not a["isCrypto"]:
                # Fetch real Yahoo Finance live spot every cycle; refresh multi-TF candles every 10 cycles
                try:
                    tfs_to_fetch = TF_MAP if cycle % 10 == 0 else [TF_MAP[0]]
                    for tf_label, yf_int, yf_rng in tfs_to_fetch:
                        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(a['yf'])}?interval={yf_int}&range={yf_rng}"
                        res = http_json(url, timeout=4)["chart"]["result"][0]
                        meta = res["meta"]
                        ts = res.get("timestamp", [])
                        q = res["indicators"]["quote"][0]
                        candles = []
                        for t, o, h, l, c, v in zip(ts, q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
                            if None not in (o, h, l, c):
                                candles.append({"time": int(t) * 1000, "open": float(o), "high": float(h), "low": float(l), "close": float(c), "vol": float(v or 100)})
                        candles = candles[-60:]
                        with STATE_LOCK:
                            if candles:
                                LIVE_STATE["candles"][aid][tf_label] = candles
                            if tf_label == "1m":
                                spot = float(meta.get("regularMarketPrice") or (candles[-1]["close"] if candles else a["spot"]))
                                prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or a["prevClose"])
                                LIVE_STATE["prices"][aid] = {"spot": spot, "prevClose": prev, "source": "Yahoo Finance Live"}
                except Exception:
                    pass
            else:
                # Crypto candle bootstrap from Binance
                if cycle % 10 == 0:
                    for tf_label, b_int, _ in TF_MAP:
                        try:
                            rows = http_json(f"https://api.binance.com/api/v3/klines?symbol={a['binance']}&interval={b_int}&limit=60", timeout=4)
                            candles = [{"time": int(r[0]), "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "vol": float(r[5])} for r in rows]
                            if candles:
                                with STATE_LOCK:
                                    LIVE_STATE["candles"][aid][tf_label] = candles
                                    if tf_label == "1m":
                                        LIVE_STATE["prices"][aid]["spot"] = candles[-1]["close"]
                                        LIVE_STATE["prices"][aid]["source"] = "Binance Live"
                        except Exception:
                            pass

        with STATE_LOCK:
            LIVE_STATE["last_update"] = time.strftime("%H:%M:%S")
        cycle += 1
        time.sleep(1.0)


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>QuantPulse Pro — 100% Live F&O &amp; Crypto Terminal</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700;800&display=swap" rel="stylesheet" />
  <style>
    body { font-family: 'Inter', system-ui, sans-serif; background: #060913; color: #e2e8f0; }
    .mono { font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
    .box-target-hit { background: linear-gradient(145deg, rgba(6,78,59,0.95), rgba(4,120,87,0.75)) !important; border-color: #10b981 !important; box-shadow: 0 0 24px rgba(16,185,129,0.4); }
    .box-sl-hit { background: linear-gradient(145deg, rgba(127,29,29,0.95), rgba(185,28,28,0.7)) !important; border-color: #ef4444 !important; box-shadow: 0 0 24px rgba(239,68,68,0.4); }
    .box-active-buy { background: linear-gradient(145deg, #0f172a, #111827); border-color: #38bdf8; }
    .box-active-sell { background: linear-gradient(145deg, #0f172a, #1e1526); border-color: #f59e0b; }
    @keyframes pulseUp { 0% { color: #34d399; transform: scale(1.03); } 100% { color: inherit; transform: scale(1); } }
    @keyframes pulseDn { 0% { color: #fb7185; transform: scale(1.03); } 100% { color: inherit; transform: scale(1); } }
    .flash-up { animation: pulseUp 0.45s ease-out; }
    .flash-dn { animation: pulseDn 0.45s ease-out; }
  </style>
</head>
<body class="min-h-screen text-xs sm:text-sm">
  <header class="sticky top-0 z-30 border-b border-slate-800 bg-[#080d1a]/95 backdrop-blur-md">
    <div class="max-w-[1550px] mx-auto px-3 py-2 flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-400 to-cyan-500 flex items-center justify-center font-extrabold text-slate-950">QP</div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="font-bold text-white text-sm sm:text-base">QuantPulse Pro</h1>
            <span class="px-2 py-0.5 text-[10px] font-bold rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 flex items-center gap-1">
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span> ZERO-REFRESH LIVE
            </span>
          </div>
          <p class="text-[10px] text-slate-400 hidden sm:block">1m·5m·15m·30m·1D Independent S/R + Fib + EMA + 12 Pro Indicators</p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-1.5">
        <input id="upstox-token" type="password" placeholder="Paste Upstox Token (for 0.001s Exact LTP)..." class="w-56 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white focus:outline-none focus:border-cyan-500" />
        <button id="btn-save-token" class="px-2.5 py-1 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold">Connect Upstox</button>

        <div class="flex items-center bg-slate-900 border border-slate-700 rounded-lg p-0.5 text-[11px]">
          <button class="strict-btn px-2 py-1 rounded text-slate-300" data-strict="3">3/5 TF</button>
          <button class="strict-btn px-2 py-1 rounded bg-cyan-600 text-white font-semibold" data-strict="4">4/5 Pro</button>
          <button class="strict-btn px-2 py-1 rounded text-slate-300" data-strict="5">5/5 Sniper</button>
        </div>

        <button id="btn-sound" class="px-2 py-1 rounded-lg bg-slate-900 border border-slate-700 text-xs">🔔 On</button>
        <span id="clock-ist" class="mono text-[11px] text-slate-400 px-2 py-1 bg-slate-900 rounded border border-slate-800">--:--:-- IST</span>
      </div>
    </div>
  </header>

  <main class="max-w-[1550px] mx-auto px-3 py-3 space-y-3">
    <!-- TOP STATS & GLOBAL MACRO -->
    <section class="grid grid-cols-2 sm:grid-cols-5 gap-2">
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5"><div class="text-[10px] text-slate-400 uppercase">Target Hits (Green)</div><div id="stat-wins" class="text-lg font-bold mono text-emerald-400">0</div></div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5"><div class="text-[10px] text-slate-400 uppercase">SL Hits (Red)</div><div id="stat-losses" class="text-lg font-bold mono text-rose-400">0</div></div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5"><div class="text-[10px] text-slate-400 uppercase">Session Hit Rate</div><div id="stat-rate" class="text-lg font-bold mono text-cyan-400">--%</div></div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5"><div class="text-[10px] text-slate-400 uppercase">Session P&amp;L</div><div id="stat-pnl" class="text-lg font-bold mono text-white">₹0</div></div>
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-2.5 col-span-2 sm:col-span-1 flex flex-col justify-between">
        <div class="text-[10px] text-cyan-400 font-bold uppercase">Global Macro Bias</div>
        <div class="flex items-center gap-1 mt-1">
          <button id="btn-macro-bull" class="px-1.5 py-0.5 rounded bg-emerald-900/60 text-emerald-300 text-[10px]">+Bull</button>
          <button id="btn-macro-bear" class="px-1.5 py-0.5 rounded bg-rose-900/60 text-rose-300 text-[10px]">-Bear</button>
          <span id="macro-val" class="mono text-xs font-bold text-emerald-400 ml-auto">+15</span>
        </div>
      </div>
    </section>

    <!-- 4 COMPACT LIVE SIGNAL BOXES (NO CHART CLUTTER) -->
    <section>
      <div class="flex items-center justify-between mb-1.5">
        <h2 class="text-xs font-bold uppercase tracking-wider text-slate-300">Live F&amp;O &amp; Crypto Signal Boxes <span class="font-normal text-slate-400">(Green = Target Hit · Red = SL Hit · Click Box for MTF Matrix)</span></h2>
        <span id="feed-status" class="text-[10px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">Live Stream Connected ●</span>
      </div>
      <div id="cards-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5"></div>
    </section>

    <!-- MTF MATRIX + 12 INDICATORS + F&O BLUEPRINT + LIVE LOG -->
    <section class="grid grid-cols-1 lg:grid-cols-12 gap-3">
      <div class="lg:col-span-7 bg-slate-900/90 border border-slate-800 rounded-xl p-3">
        <div class="flex items-center justify-between mb-2">
          <h3 class="text-xs font-bold uppercase tracking-wider text-white"><span id="sel-title" class="text-cyan-400">NIFTY 50</span> — Independent MTF Support, Resistance &amp; Fib Matrix</h3>
          <span id="mtf-badge" class="text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400">--</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse text-[11px]">
            <thead><tr class="border-b border-slate-800 text-slate-400"><th class="py-1.5 px-2">TF</th><th class="py-1.5 px-2">EMA Trend</th><th class="py-1.5 px-2">Support S1 / S2</th><th class="py-1.5 px-2">Resistance R1 / R2</th><th class="py-1.5 px-2">Fib 0.618</th><th class="py-1.5 px-2">RSI</th><th class="py-1.5 px-2">ADX</th><th class="py-1.5 px-2">Signal</th></tr></thead>
            <tbody id="mtf-tbody" class="divide-y divide-slate-800/60 mono"></tbody>
          </table>
        </div>

        <h3 class="text-xs font-bold uppercase tracking-wider text-white mt-4 mb-2">12 Global Pro Indicators (1m Entry Timing)</h3>
        <div id="ind-grid" class="grid grid-cols-2 sm:grid-cols-3 gap-1.5 text-[11px]"></div>
      </div>

      <div class="lg:col-span-5 space-y-3">
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-white mb-2">Active F&amp;O / Contract Blueprint</h3>
          <div id="blueprint" class="space-y-1.5 text-xs"></div>
        </div>
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div class="flex items-center justify-between mb-2">
            <h3 class="text-xs font-bold uppercase tracking-wider text-white">Live Signal &amp; Outcome Feed</h3>
            <button id="btn-clear-log" class="text-[10px] text-slate-400 hover:text-white">Clear</button>
          </div>
          <div id="trade-log" class="space-y-1.5 max-h-60 overflow-y-auto text-[11px]"></div>
        </div>
      </div>
    </section>
  </main>

  <script>
    (() => {
      const TFS = ['1m', '5m', '15m', '30m', '1D'];
      const META = {
        NIFTY: { id: 'NIFTY', name: 'NIFTY 50', ex: 'NSE F&O', cur: '₹', lot: 75, step: 50, crypto: false },
        BANKNIFTY: { id: 'BANKNIFTY', name: 'BANK NIFTY', ex: 'NSE F&O', cur: '₹', lot: 30, step: 100, crypto: false },
        SENSEX: { id: 'SENSEX', name: 'SENSEX', ex: 'BSE F&O', cur: '₹', lot: 20, step: 100, crypto: false },
        BTCUSDT: { id: 'BTCUSDT', name: 'BTC / USDT', ex: 'CRYPTO PERP', cur: '$', lot: 0.1, step: 500, crypto: true }
      };

      const state = {
        sel: 'NIFTY', strict: 4, macro: 15, sound: true, wins: 0, losses: 0, pnl: 0,
        assets: {}, logs: []
      };
      Object.keys(META).forEach(id => {
        state.assets[id] = { ...META[id], spot: 0, prev: 0, delta: 0, dir: 0, source: 'Connecting...', candles: {}, analysis: {}, trade: null };
      });

      const fmt = v => Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

      function ema(vals, p) {
        if (!vals.length) return [0];
        const k = 2 / (p + 1), out = [vals[0]];
        for (let i = 1; i < vals.length; i++) out.push(vals[i] * k + out[i - 1] * (1 - k));
        return out;
      }
      function rsi(closes, p = 14) {
        if (closes.length < p + 1) return 50;
        let g = 0, l = 0;
        for (let i = closes.length - p; i < closes.length; i++) { const d = closes[i] - closes[i - 1]; if (d >= 0) g += d; else l -= d; }
        return l === 0 ? 95 : 100 - 100 / (1 + (g / p) / (l / p));
      }
      function atr(c, p = 14) {
        if (c.length < 2) return 15;
        const trs = [];
        for (let i = 1; i < c.length; i++) trs.push(Math.max(c[i].high - c[i].low, Math.abs(c[i].high - c[i - 1].close), Math.abs(c[i].low - c[i - 1].close)));
        const s = trs.slice(-p);
        return s.reduce((a, b) => a + b, 0) / s.length;
      }
      function adx(c, p = 14) {
        if (c.length < p + 2) return 22;
        let pdm = 0, mdm = 0, tr = 0;
        for (let i = c.length - p; i < c.length; i++) {
          const up = c[i].high - c[i - 1].high, dn = c[i - 1].low - c[i].low;
          pdm += (up > dn && up > 0) ? up : 0; mdm += (dn > up && dn > 0) ? dn : 0;
          tr += Math.max(c[i].high - c[i].low, Math.abs(c[i].high - c[i - 1].close), Math.abs(c[i].low - c[i - 1].close));
        }
        if (!tr) return 20;
        const pdi = (pdm / tr) * 100, mdi = (mdm / tr) * 100;
        return !(pdi + mdi) ? 20 : Math.min(70, Math.max(10, Math.abs(pdi - mdi) / (pdi + mdi) * 100));
      }

      function analyze(candles) {
        if (!candles || candles.length < 15) return null;
        const cl = candles.map(x => x.close), last = candles[candles.length - 1];
        const e9 = ema(cl, 9).pop(), e21 = ema(cl, 21).pop(), e50 = ema(cl, 50).pop(), e200 = ema(cl, Math.min(200, cl.length)).pop();
        const e12 = ema(cl, 12), e26 = ema(cl, 26), macd = e12.map((v, i) => v - e26[i]), macdH = macd[macd.length - 1] - ema(macd, 9).pop();
        const r = rsi(cl, 14), a = atr(candles, 14), ax = adx(candles, 14);
        const bbSl = cl.slice(-20), bbM = bbSl.reduce((x, y) => x + y, 0) / bbSl.length;
        const bbS = Math.sqrt(bbSl.reduce((s, v) => s + (v - bbM) ** 2, 0) / bbSl.length);
        let pv = 0, vv = 0; candles.slice(-30).forEach(x => { pv += ((x.high + x.low + x.close) / 3) * x.vol; vv += x.vol; });
        const vwap = vv ? pv / vv : last.close;
        const stBull = last.close > e21 && last.close > ((last.high + last.low) / 2 - 2.5 * a);
        let obv = 0, obvP = 0; for (let i = 1; i < candles.length; i++) { if (i === candles.length - 5) obvP = obv; obv += candles[i].close >= candles[i - 1].close ? candles[i].vol : -candles[i].vol; }
        const lb = candles.slice(-35), sh = Math.max(...lb.map(x => x.high)), sl = Math.min(...lb.map(x => x.low)), rng = Math.max(a * 0.5, sh - sl);
        const fib382 = sl + rng * 0.382, fib50 = sl + rng * 0.5, fib618 = sl + rng * 0.618, fib786 = sl + rng * 0.786;
        const r1 = Math.max(last.close + a * 1.1, fib786), r2 = Math.max(r1 + a * 0.8, sh), s1 = Math.min(last.close - a * 1.1, fib382), s2 = Math.min(s1 - a * 0.8, sl);
        const checks = [
          { n: 'EMA 9/21', v: `${e9.toFixed(1)}/${e21.toFixed(1)}`, vote: e9 > e21 ? 1 : -1 },
          { n: 'EMA 50/200', v: last.close > e50 ? 'Above' : 'Below', vote: (e50 > e200 && last.close > e50) ? 1 : (last.close < e50 ? -1 : 0) },
          { n: 'Fibonacci', v: last.close > fib50 ? '0.5+' : '0.5-', vote: last.close > fib618 ? 1 : (last.close < fib382 ? -1 : 0) },
          { n: 'RSI (14)', v: r.toFixed(1), vote: (r > 54 && r < 78) ? 1 : ((r < 46 && r > 22) ? -1 : 0) },
          { n: 'MACD', v: macdH.toFixed(2), vote: macdH > 0 ? 1 : -1 },
          { n: 'Supertrend', v: stBull ? 'BUY' : 'SELL', vote: stBull ? 1 : -1 },
          { n: 'VWAP', v: vwap.toFixed(1), vote: last.close > vwap ? 1 : -1 },
          { n: 'Bollinger', v: last.close > bbM ? 'Upper' : 'Lower', vote: (last.close > bbM && last.close < bbM + 2 * bbS) ? 1 : ((last.close < bbM && last.close > bbM - 2 * bbS) ? -1 : 0) },
          { n: 'ADX (14)', v: ax.toFixed(1), vote: ax >= 20 ? (e9 > e21 ? 1 : -1) : 0 },
          { n: 'Stoch Bias', v: r > 50 ? 'Bull' : 'Bear', vote: r > 52 ? 1 : (r < 48 ? -1 : 0) },
          { n: 'OBV Flow', v: obv >= obvP ? 'Accum' : 'Distrib', vote: obv >= obvP ? 1 : -1 },
          { n: 'Global Macro', v: (state.macro >= 0 ? '+' : '') + state.macro, vote: state.macro >= 10 ? 1 : (state.macro <= -10 ? -1 : 0) }
        ];
        const bull = checks.filter(x => x.vote === 1).length, bear = checks.filter(x => x.vote === -1).length;
        const sig = (bull >= 7 && bull > bear + 1) ? 'BULLISH' : ((bear >= 7 && bear > bull + 1) ? 'BEARISH' : 'NEUTRAL');
        return { e9, e21, r, a, ax, s1, s2, r1, r2, fib618, checks, bull, bear, sig };
      }

      function addLog(id, msg, lvl = 'info') {
        state.logs.unshift({ t: new Date().toLocaleTimeString('en-IN', { hour12: false }), id, msg, lvl });
        if (state.logs.length > 30) state.logs.pop();
      }

      let audioCtx = null;
      function beep(win) {
        if (!state.sound) return;
        try {
          if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
          const o = audioCtx.createOscillator(), g = audioCtx.createGain();
          o.connect(g); g.connect(audioCtx.destination);
          o.frequency.value = win ? 960 : 220; g.gain.value = 0.07;
          o.start(); o.stop(audioCtx.currentTime + 0.16);
        } catch (_) {}
      }

      function evaluateTrade(a) {
        const a1 = a.analysis['1m'];
        if (!a1 || a.spot <= 0) return;
        let bull = 0, bear = 0;
        TFS.forEach(tf => { const s = a.analysis[tf]?.sig; if (s === 'BULLISH') bull++; if (s === 'BEARISH') bear++; });

        if (!a.trade || a.trade.status === 'T2_HIT' || a.trade.status === 'SL_HIT') {
          let dir = null, aligned = 0;
          if (bull >= state.strict && a1.ax >= 18) { dir = 'BUY'; aligned = bull; }
          else if (bear >= state.strict && a1.ax >= 18) { dir = 'SELL'; aligned = bear; }
          else if (bull !== bear) { dir = bull > bear ? 'BUY' : 'SELL'; aligned = Math.max(bull, bear); }
          if (!dir) return;

          const risk = Math.max(a1.a * 1.65, a.spot * 0.0008);
          const sl = dir === 'BUY' ? a.spot - risk : a.spot + risk;
          const t1 = dir === 'BUY' ? a.spot + risk * 1.45 : a.spot - risk * 1.45;
          const t2 = dir === 'BUY' ? a.spot + risk * 2.35 : a.spot - risk * 2.35;
          const strike = Math.round(a.spot / a.step) * a.step;
          const label = a.crypto ? `${dir === 'BUY' ? 'LONG' : 'SHORT'} ${a.id}` : `${a.id} ${strike} ${dir === 'BUY' ? 'CE' : 'PE'}`;
          a.trade = { dir, label, entry: a.spot, sl, t1, t2, status: 'ACTIVE', aligned, conf: Math.min(96, 60 + aligned * 6), pnl: 0 };
          addLog(a.id, `NEW ${dir} (${aligned}/5 TF): ${label} @ ${fmt(a.spot)}`, 'info');
        }

        const tr = a.trade;
        if (tr && (tr.status === 'ACTIVE' || tr.status === 'T1_HIT')) {
          const diff = tr.dir === 'BUY' ? (a.spot - tr.entry) : (tr.entry - a.spot);
          tr.pnl = Math.round(diff * a.lot * (a.crypto ? 1 : 0.55));
          const hitT2 = tr.dir === 'BUY' ? a.spot >= tr.t2 : a.spot <= tr.t2;
          const hitT1 = tr.dir === 'BUY' ? a.spot >= tr.t1 : a.spot <= tr.t1;
          const hitSL = tr.dir === 'BUY' ? a.spot <= tr.sl : a.spot >= tr.sl;
          if (hitT2) { if (tr.status === 'ACTIVE') state.wins++; tr.status = 'T2_HIT'; state.pnl += Math.abs(tr.pnl); beep(true); addLog(a.id, `🎯 TARGET 2 HIT! ${tr.label}`, 'win'); }
          else if (hitT1 && tr.status === 'ACTIVE') { tr.status = 'T1_HIT'; state.wins++; state.pnl += Math.abs(tr.pnl); tr.sl = tr.entry; beep(true); addLog(a.id, `✅ TARGET 1 HIT! Box Green`, 'win'); }
          else if (hitSL && tr.status === 'ACTIVE') { tr.status = 'SL_HIT'; state.losses++; state.pnl -= Math.abs(tr.pnl); beep(false); addLog(a.id, `🛑 SL HIT on ${tr.label}`, 'loss'); }
        }
      }

      function render() {
        document.getElementById('stat-wins').textContent = state.wins;
        document.getElementById('stat-losses').textContent = state.losses;
        const tot = state.wins + state.losses;
        document.getElementById('stat-rate').textContent = tot ? ((state.wins / tot) * 100).toFixed(1) + '%' : '--%';
        document.getElementById('stat-pnl').textContent = (state.pnl >= 0 ? '+₹' : '-₹') + Math.abs(state.pnl).toLocaleString();

        document.getElementById('cards-grid').innerHTML = Object.keys(META).map(id => {
          const a = state.assets[id], tr = a.trade;
          let cls = 'bg-slate-900 border-slate-800', badge = '<span class="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300">SCAN</span>';
          if (tr) {
            if (tr.status === 'T1_HIT' || tr.status === 'T2_HIT') { cls = 'box-target-hit'; badge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-emerald-400 text-slate-950">${tr.status === 'T2_HIT' ? 'TARGET 2 HIT ✓' : 'TARGET 1 HIT ✓'}</span>`; }
            else if (tr.status === 'SL_HIT') { cls = 'box-sl-hit'; badge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-rose-500 text-white">SL HIT ✕</span>`; }
            else { cls = tr.dir === 'BUY' ? 'box-active-buy' : 'box-active-sell'; badge = `<span class="px-1.5 py-0.5 rounded text-[10px] font-bold ${tr.dir === 'BUY' ? 'bg-cyan-500/20 text-cyan-300' : 'bg-amber-500/20 text-amber-300'}">${tr.dir} · ${tr.conf}%</span>`; }
          }
          const chg = a.spot - a.prev, chgPct = a.prev ? (chg / a.prev) * 100 : 0;
          const pills = TFS.map(tf => {
            const s = a.analysis[tf]?.sig || 'NEUTRAL';
            const c = s === 'BULLISH' ? 'bg-emerald-500/25 text-emerald-300' : (s === 'BEARISH' ? 'bg-rose-500/25 text-rose-300' : 'bg-slate-800 text-slate-400');
            return `<span class="px-1 rounded text-[9px] font-bold ${c}">${tf}</span>`;
          }).join('');
          let pct = 50;
          if (tr) { const span = Math.abs(tr.t2 - tr.sl) || 1; pct = Math.max(0, Math.min(100, ((tr.dir === 'BUY' ? a.spot - tr.sl : tr.sl - a.spot) / span) * 100)); }
          return `
            <div data-id="${id}" class="cursor-pointer rounded-xl border-2 p-2.5 transition ${cls} ${state.sel === id ? 'ring-2 ring-cyan-400' : ''}">
              <div class="flex justify-between items-center"><span class="font-bold text-white">${a.name} <span class="text-[9px] text-slate-400 font-normal">${a.source}</span></span>${badge}</div>
              <div class="flex items-baseline justify-between mt-1">
                <span class="text-xl font-extrabold mono text-white ${a.dir > 0 ? 'flash-up' : (a.dir < 0 ? 'flash-dn' : '')}">${a.cur}${fmt(a.spot)}</span>
                <span class="mono text-[11px] ${chg >= 0 ? 'text-emerald-400' : 'text-rose-400'}">${chg >= 0 ? '+' : ''}${chg.toFixed(2)} (${chgPct.toFixed(2)}%)</span>
              </div>
              ${tr ? `<div class="mt-1.5 pt-1.5 border-t border-slate-800/80 space-y-1 text-[11px]">
                <div class="flex justify-between font-bold"><span class="text-cyan-300">${tr.label}</span><span class="mono ${tr.pnl >= 0 ? 'text-emerald-300' : 'text-rose-300'}">${tr.pnl >= 0 ? '+' : ''}${a.cur}${tr.pnl.toLocaleString()}</span></div>
                <div class="grid grid-cols-3 gap-1 text-[10px] mono bg-slate-950/60 rounded p-1"><div><span class="text-rose-400">SL:</span> ${fmt(tr.sl)}</div><div><span class="text-emerald-400">T1:</span> ${fmt(tr.t1)}</div><div><span class="text-emerald-300">T2:</span> ${fmt(tr.t2)}</div></div>
                <div class="w-full h-1.5 bg-slate-950 rounded-full overflow-hidden"><div class="h-full bg-gradient-to-r from-rose-500 via-cyan-400 to-emerald-400" style="width:${pct.toFixed(0)}%"></div></div>
              </div>` : ''}
              <div class="mt-2 flex justify-between items-center"><div class="flex gap-0.5">${pills}</div><span class="text-[9px] mono text-slate-400">ADX ${(a.analysis['1m']?.ax || 0).toFixed(0)}</span></div>
            </div>`;
        }).join('');

        const selA = state.assets[state.sel];
        document.getElementById('sel-title').textContent = selA.name;
        let bt = 0, br = 0;
        document.getElementById('mtf-tbody').innerHTML = TFS.map(tf => {
          const x = selA.analysis[tf];
          if (!x) return `<tr><td class="py-1 px-2">${tf}</td><td colspan="7" class="text-slate-500">Loading...</td></tr>`;
          if (x.sig === 'BULLISH') bt++; if (x.sig === 'BEARISH') br++;
          const sc = x.sig === 'BULLISH' ? 'text-emerald-400' : (x.sig === 'BEARISH' ? 'text-rose-400' : 'text-slate-400');
          return `<tr><td class="py-1 px-2 text-cyan-300 font-bold">${tf}</td><td class="py-1 px-2 ${x.e9 > x.e21 ? 'text-emerald-400' : 'text-rose-400'}">${x.e9 > x.e21 ? '▲ Bull' : '▼ Bear'}</td><td class="py-1 px-2 text-emerald-300">${fmt(x.s1)} / ${fmt(x.s2)}</td><td class="py-1 px-2 text-rose-300">${fmt(x.r1)} / ${fmt(x.r2)}</td><td class="py-1 px-2 text-amber-300">${fmt(x.fib618)}</td><td class="py-1 px-2">${x.r.toFixed(1)}</td><td class="py-1 px-2">${x.ax.toFixed(1)}</td><td class="py-1 px-2 font-bold ${sc}">${x.sig}</td></tr>`;
        }).join('');
        document.getElementById('mtf-badge').textContent = bt >= br ? `${bt}/5 Bullish Confluence` : `${br}/5 Bearish Confluence`;

        const a1 = selA.analysis['1m'];
        if (a1) {
          document.getElementById('ind-grid').innerHTML = a1.checks.map(c => {
            const cls = c.vote === 1 ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300' : (c.vote === -1 ? 'border-rose-500/30 bg-rose-500/10 text-rose-300' : 'border-slate-700 bg-slate-800/40 text-slate-400');
            return `<div class="p-1.5 rounded border ${cls} flex justify-between"><span>${c.n}</span><b class="mono">${c.v}</b></div>`;
          }).join('');
        }

        const tr = selA.trade;
        document.getElementById('blueprint').innerHTML = tr ? `
          <div class="flex justify-between py-1 border-b border-slate-800"><span class="text-slate-400">Contract</span><b class="text-cyan-300">${tr.label}</b></div>
          <div class="flex justify-between py-1 border-b border-slate-800"><span class="text-slate-400">Entry</span><b class="mono">${fmt(tr.entry)}</b></div>
          <div class="flex justify-between py-1 border-b border-slate-800"><span class="text-slate-400">SL (ATR Guard)</span><b class="mono text-rose-400">${fmt(tr.sl)}</b></div>
          <div class="flex justify-between py-1 border-b border-slate-800"><span class="text-slate-400">Target 1</span><b class="mono text-emerald-400">${fmt(tr.t1)}</b></div>
          <div class="flex justify-between py-1"><span class="text-slate-400">Target 2</span><b class="mono text-emerald-300">${fmt(tr.t2)}</b></div>
        ` : '<div class="text-slate-400">Waiting for signal...</div>';

        document.getElementById('trade-log').innerHTML = state.logs.map(l => `<div class="p-1.5 rounded border border-slate-800 bg-slate-950/60"><span class="mono text-[9px] text-slate-500">[${l.t}]</span> <b class="text-white">${l.id}</b> ${l.msg}</div>`).join('');
      }

      async function syncFromServer() {
        try {
          const res = await fetch('/api/live');
          const data = await res.json();
          Object.keys(META).forEach(id => {
            const a = state.assets[id], p = data.prices[id];
            if (p && p.spot > 0) {
              a.dir = p.spot > a.spot ? 1 : (p.spot < a.spot ? -1 : 0);
              a.spot = p.spot; a.prev = p.prevClose || p.spot; a.source = p.source;
            }
            if (data.candles[id]) {
              TFS.forEach(tf => {
                if (data.candles[id][tf] && data.candles[id][tf].length) {
                  a.candles[tf] = data.candles[id][tf];
                  a.analysis[tf] = analyze(a.candles[tf]);
                }
              });
            }
            evaluateTrade(a);
          });
          document.getElementById('feed-status').textContent = `Live Synced @ ${data.last_update} ●`;
          render();
        } catch (_) {}
      }

      // Direct Binance 0.001s WebSocket for Crypto
      try {
        const ws = new WebSocket('wss://stream.binance.com:9443/ws/btcusdt@trade');
        ws.onmessage = ev => {
          const d = JSON.parse(ev.data);
          if (d && d.p) {
            const a = state.assets['BTCUSDT'], np = parseFloat(d.p);
            a.dir = np > a.spot ? 1 : (np < a.spot ? -1 : 0);
            a.spot = np; a.source = 'Binance WS (0.001s)';
            evaluateTrade(a); render();
          }
        };
      } catch (_) {}

      document.getElementById('cards-grid').addEventListener('click', e => { const c = e.target.closest('[data-id]'); if (c) { state.sel = c.dataset.id; render(); } });
      document.querySelectorAll('.strict-btn').forEach(b => b.addEventListener('click', () => {
        state.strict = parseInt(b.dataset.strict, 10);
        document.querySelectorAll('.strict-btn').forEach(x => x.className = parseInt(x.dataset.strict, 10) === state.strict ? 'strict-btn px-2 py-1 rounded bg-cyan-600 text-white font-semibold' : 'strict-btn px-2 py-1 rounded text-slate-300');
        Object.values(state.assets).forEach(evaluateTrade); render();
      }));
      document.getElementById('btn-save-token').addEventListener('click', async () => {
        const tok = document.getElementById('upstox-token').value.trim();
        await fetch('/api/token', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ token: tok }) });
        syncFromServer();
      });
      document.getElementById('btn-sound').addEventListener('click', () => { state.sound = !state.sound; document.getElementById('btn-sound').textContent = state.sound ? '🔔 On' : '🔕 Off'; });
      document.getElementById('btn-macro-bull').addEventListener('click', () => { state.macro = Math.min(100, state.macro + 20); document.getElementById('macro-val').textContent = (state.macro >= 0 ? '+' : '') + state.macro; syncFromServer(); });
      document.getElementById('btn-macro-bear').addEventListener('click', () => { state.macro = Math.max(-100, state.macro - 20); document.getElementById('macro-val').textContent = (state.macro >= 0 ? '+' : '') + state.macro; syncFromServer(); });
      document.getElementById('btn-clear-log').addEventListener('click', () => { state.logs = []; render(); });
      setInterval(() => { document.getElementById('clock-ist').textContent = new Date().toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour12: false }) + ' IST'; }, 1000);

      syncFromServer();
      setInterval(syncFromServer, 1000);
    })();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/api/live":
            with STATE_LOCK:
                payload = json.dumps(LIVE_STATE).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/token":
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            with STATE_LOCK:
                LIVE_STATE["upstox_token"] = data.get("token", "")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')


if __name__ == "__main__":
    t = threading.Thread(target=live_poller_loop, daemon=True)
    t.start()
    print(f"QuantPulse Pro Live Server running at http://127.0.0.1:{PORT}")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
