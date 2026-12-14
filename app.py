import os
import json
import time
import base64
import threading
import concurrent.futures
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="QuantPulse Pro — Pure Heikin-Ashi & S/R Engine",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# ULTRA-CLEAN ZERO-BLINK LIVE UI CSS
# ==========================================
st.markdown("""
<style>
  .stApp { background-color: #060913; color: #e2e8f0; }
  .block-container { padding: 0.55rem 0.9rem 1.5rem 0.9rem !important; max-width: 1580px !important; }
  header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }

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

  .qp-topbar {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; background: #0b1120; border: 1px solid #1e293b;
    border-radius: 8px; padding: 8px 14px; margin-bottom: 10px;
  }
  .qp-idx-box {
    display: flex; align-items: center; gap: 8px;
    background: #0f172a; border: 1px solid #1e293b; border-radius: 6px; padding: 5px 11px;
  }

  .qp-strip {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 8px; border-radius: 8px; padding: 10px 14px; margin-bottom: 8px;
    border: 1.5px solid #1e293b; background: linear-gradient(90deg, #0f172a, #111827);
  }
  .qp-buy { border-color: #38bdf8; border-left: 5px solid #38bdf8; }
  .qp-sell { border-color: #f59e0b; border-left: 5px solid #f59e0b; background: linear-gradient(90deg, #0f172a, #1c1322); }
  .qp-wait { border-color: #334155; border-left: 5px solid #475569; }

  .qp-green {
    border: 2px solid #10b981 !important;
    border-left: 6px solid #34d399 !important;
    background: linear-gradient(90deg, rgba(6, 78, 59, 0.96), rgba(4, 120, 87, 0.88)) !important;
    box-shadow: 0 0 14px rgba(16, 185, 129, 0.25) !important;
  }
  .qp-red {
    border: 2px solid #ef4444 !important;
    border-left: 6px solid #f87171 !important;
    background: linear-gradient(90deg, rgba(127, 29, 29, 0.96), rgba(185, 28, 28, 0.86)) !important;
    box-shadow: 0 0 14px rgba(239, 68, 68, 0.25) !important;
  }

  .qp-pill {
    display: inline-block; padding: 2px 7px; border-radius: 4px;
    font-size: 10px; font-weight: 800; margin-right: 3px;
  }
  .qp-bull { background: rgba(16,185,129,0.25); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.55); }
  .qp-bear { background: rgba(244,63,94,0.25); color: #fda4af; border: 1px solid rgba(244,63,94,0.55); }
  .qp-neut { background: rgba(15,23,42,0.65); color: #cbd5e1; border: 1px solid #475569; }

  div.stButton > button {
    width: 100% !important;
    background-color: #0f172a !important;
    color: #f8fafc !important;
    border: 1.5px solid #1e293b !important;
    border-radius: 8px !important;
    padding: 8px 6px !important;
    font-weight: 800 !important;
    font-size: 12px !important;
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

  .qp-log-card {
    background: #0b1120;
    border: 1.5px solid #1e293b;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
  }
  .qp-log-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(135px, 1fr));
    gap: 8px;
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px solid rgba(255, 255, 255, 0.16);
    font-size: 12px;
  }
  .qp-tf-tag {
    display: inline-block;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.35);
    color: #38bdf8;
    font-weight: 900;
    font-size: 11px;
    padding: 1px 7px;
    border-radius: 4px;
    margin-right: 6px;
  }
  .qp-type-tag {
    display: inline-block;
    background: rgba(56, 189, 248, 0.18);
    border: 1px solid rgba(56, 189, 248, 0.45);
    color: #7dd3fc;
    font-weight: 800;
    font-size: 10px;
    padding: 1px 6px;
    border-radius: 4px;
    margin-right: 6px;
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
# INDICES + TOP 50 NSE STOCKS
# ==========================================
NIFTY_50_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "BHARTIARTL.NS", "TCS.NS", "ICICIBANK.NS",
    "SBIN.NS", "INFY.NS", "BAJFINANCE.NS", "HINDUNILVR.NS", "ITC.NS",
    "LT.NS", "HCLTECH.NS", "SUNPHARMA.NS", "M&M.NS", "MARUTI.NS",
    "KOTAKBANK.NS", "AXISBANK.NS", "ULTRACEMCO.NS", "NTPC.NS", "TITAN.NS",
    "BAJAJFINSV.NS", "ONGC.NS", "ADANIPORTS.NS", "BEL.NS", "ADANIENT.NS",
    "POWERGRID.NS", "TATAMOTORS.NS", "COALINDIA.NS", "WIPRO.NS", "JSWSTEEL.NS",
    "NESTLEIND.NS", "BAJAJ-AUTO.NS", "ASIANPAINT.NS", "TATASTEEL.NS", "TRENT.NS",
    "GRASIM.NS", "JIOFIN.NS", "TECHM.NS", "SBILIFE.NS", "HDFCLIFE.NS",
    "EICHERMOT.NS", "HINDALCO.NS", "DIVISLAB.NS", "BPCL.NS", "BRITANNIA.NS",
    "CIPLA.NS", "SHRIRAMFIN.NS", "APOLLOHOSP.NS", "DRREDDY.NS", "HEROMOTOCO.NS"
]

FNO_ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "groww": "nifty", "step": 50},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "groww": "nifty-bank", "step": 100},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "groww": "sp-bse-sensex", "step": 100},
]

# All requested timeframes: 1m, 5m, 15m, 30m, 1h, 1D
TIMEFRAMES = [
    ("1m",  "1m",  "1d"),
    ("5m",  "5m",  "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1h",  "60m", "1mo"),
    ("1D",  "1d",  "6mo"),
]


def get_ist_now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def get_week_key():
    now = get_ist_now()
    year, week, _ = now.isocalendar()
    return f"{year}-W{week:02d}"


def is_indian_market_open():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False, "NSE/BSE Weekend Closed"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "NSE / BSE LIVE"
    elif mins < 555:
        return False, "NSE Pre-Open (9:15 AM)"
    return False, "Market Closed (3:30 PM)"


# ==========================================
# 7-DAY (1 WEEK) PERSISTENT STORAGE ENGINE
# ==========================================
@st.cache_resource
def get_global_vault():
    return {
        "lock": threading.Lock(),
        "week_key": "",
        "active_tf_trades": {},
        "weekly_ledger": [],
        "last_spots": {},
        "last_save_hash": "",
        "latest_alert": None,
    }


def _vault_filepath(week_key):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/ha_weekly_v1_{week_key}.json"


def cleanup_old_vaults():
    """Keep last 2 weeks of files so current 7-day cycle never clears early."""
    try:
        if not os.path.exists(".qp_vault"):
            return
        files = sorted(os.listdir(".qp_vault"))
        if len(files) > 3:
            for old_f in files[:-3]:
                os.remove(os.path.join(".qp_vault", old_f))
    except Exception:
        pass


def merge_vault_records(vault, external_data):
    if not external_data or not isinstance(external_data, dict):
        return False
    changed = False
    ext_ledger = external_data.get("weekly_ledger", [])
    ext_active = external_data.get("active_tf_trades", {})

    existing_map = {item["uid"]: item for item in vault["weekly_ledger"] if "uid" in item}
    status_rank = {"LIVE": 1, "T1 HIT": 2, "T2 HIT": 3, "SL HIT": 4}

    for item in ext_ledger:
        uid = item.get("uid")
        if not uid:
            continue
        if uid not in existing_map:
            vault["weekly_ledger"].append(item)
            existing_map[uid] = item
            changed = True
        else:
            cur = existing_map[uid]
            if status_rank.get(item.get("status"), 0) > status_rank.get(cur.get("status"), 0):
                cur.update(item)
                changed = True

    for tkey, tr in ext_active.items():
        uid = tr.get("uid")
        if tkey not in vault["active_tf_trades"]:
            vault["active_tf_trades"][tkey] = existing_map.get(uid, tr)
            changed = True
        elif uid in existing_map:
            vault["active_tf_trades"][tkey] = existing_map[uid]

    vault["weekly_ledger"].sort(key=lambda x: x.get("sort_ts", 0), reverse=True)
    return changed


def load_weekly_vault():
    vault = get_global_vault()
    week_key = get_week_key()

    with vault["lock"]:
        if vault["week_key"] != week_key:
            vault["week_key"] = week_key
            vault["active_tf_trades"] = {}
            vault["weekly_ledger"] = []
            vault["last_spots"] = {}
            cleanup_old_vaults()

            fpath = _vault_filepath(week_key)
            if os.path.exists(fpath):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        merge_vault_records(vault, json.load(f))
                except Exception:
                    pass

        qp_b64 = st.query_params.get("w_sync", "")
        if qp_b64:
            try:
                decoded = json.loads(base64.urlsafe_b64decode(qp_b64.encode("utf-8")).decode("utf-8"))
                if decoded.get("week_key") == week_key:
                    merge_vault_records(vault, decoded)
            except Exception:
                pass

    return vault, week_key


def save_weekly_vault(vault):
    week_key = vault["week_key"]
    if not week_key:
        return
    fpath = _vault_filepath(week_key)
    tmp_path = f"{fpath}.tmp"
    with vault["lock"]:
        payload = {
            "week_key": week_key,
            "active_tf_trades": vault["active_tf_trades"],
            "weekly_ledger": vault["weekly_ledger"][:400],
        }
        sig = json.dumps(payload, sort_keys=True)
        if sig == vault.get("last_save_hash"):
            return
        vault["last_save_hash"] = sig

        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(sig)
            os.replace(tmp_path, fpath)
        except Exception:
            pass


def render_browser_vault_and_notifier(vault, week_key):
    with vault["lock"]:
        payload = {
            "week_key": week_key,
            "active_tf_trades": vault["active_tf_trades"],
            "weekly_ledger": vault["weekly_ledger"][:250],
        }
        alert_obj = vault.get("latest_alert")

    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    server_count = len(payload["weekly_ledger"])
    alert_id = alert_obj["id"] if alert_obj else ""
    alert_title = alert_obj["title"].replace('"', "'") if alert_obj else ""
    alert_body = alert_obj["body"].replace('"', "'") if alert_obj else ""

    components.html(f"""
    <script>
      (function() {{
        const KEY = "qp_ha_weekly_{week_key}";
        const serverB64 = "{encoded}";
        const serverCount = {server_count};
        const savedB64 = localStorage.getItem(KEY);

        if (serverCount > 0) {{
          if (!savedB64) {{
            localStorage.setItem(KEY, serverB64);
          }} else {{
            try {{
              const sObj = JSON.parse(atob(serverB64.replace(/-/g, '+').replace(/_/g, '/')));
              const lObj = JSON.parse(atob(savedB64.replace(/-/g, '+').replace(/_/g, '/')));
              if ((sObj.weekly_ledger || []).length >= (lObj.weekly_ledger || []).length) {{
                localStorage.setItem(KEY, serverB64);
              }} else if (!window.parent.location.search.includes("w_sync=")) {{
                const url = new URL(window.parent.location.href);
                url.searchParams.set("w_sync", savedB64);
                window.parent.history.replaceState(null, "", url.toString());
                window.parent.location.reload();
              }}
            }} catch(e) {{
              localStorage.setItem(KEY, serverB64);
            }}
          }}
        }} else if (savedB64 && !window.parent.location.search.includes("w_sync=")) {{
          const url = new URL(window.parent.location.href);
          url.searchParams.set("w_sync", savedB64);
          window.parent.history.replaceState(null, "", url.toString());
          window.parent.location.reload();
        }}

        try {{
          if ("Notification" in window && Notification.permission === "default") {{
            Notification.requestPermission();
          }}
        }} catch(e) {{}}

        const alertId = "{alert_id}";
        if (alertId && localStorage.getItem("qp_ha_last_alert") !== alertId) {{
          localStorage.setItem("qp_ha_last_alert", alertId);
          try {{
            if ("Notification" in window && Notification.permission === "granted") {{
              new Notification("{alert_title}", {{ body: "{alert_body}", requireInteraction: true }});
            }}
          }} catch(e) {{}}
          try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            osc.type = "triangle";
            osc.frequency.setValueAtTime(880, ctx.currentTime);
            osc.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.22);
          }} catch(e) {{}}
        }}
      }})();
    </script>
    """, height=0, width=0)


# ==========================================
# LIVE DATA FETCHERS (ZERO-DELAY OHLC)
# ==========================================
def http_json(url, headers=None, timeout=2.5):
    default_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
        "Accept": "application/json,text/plain,*/*",
        "Cache-Control": "no-cache",
    }
    if headers:
        default_headers.update(headers)
    req = urllib.request.Request(url, headers=default_headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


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


def fetch_bse_sensex_ltp():
    try:
        data = http_json(
            f"https://api.bseindia.com/BseIndiaAPI/api/GetSensexData/w?_={int(time.time() * 1000)}",
            headers={"Referer": "https://www.bseindia.com/"},
            timeout=2.0,
        )
        if isinstance(data, list) and len(data) > 0:
            row = data[0]
            ltp = float(str(row.get("ltp", "0")).replace(",", ""))
            prev = float(str(row.get("prevclose", ltp)).replace(",", ""))
            if ltp > 0:
                return ltp, prev
        return 0.0, 0.0
    except Exception:
        return 0.0, 0.0


def fetch_yahoo_candles(symbol, interval, range_str):
    try:
        encoded = urllib.parse.quote(symbol)
        ts = int(time.time() * 1000)
        url = f"https://query2.finance.yahoo.com/v8/finance/chart/{encoded}?interval={interval}&range={range_str}&_={ts}"
        data = http_json(url, timeout=2.5)
        res = data["chart"]["result"][0]
        meta = res.get("meta", {})
        quote = res["indicators"]["quote"][0]
        timestamps = res.get("timestamp", [])

        rows = []
        for i in range(len(timestamps)):
            o = quote["open"][i]
            h = quote["high"][i]
            l = quote["low"][i]
            c = quote["close"][i]
            if o is not None and h is not None and l is not None and c is not None:
                rows.append({"ts": timestamps[i], "open": float(o), "high": float(h), "low": float(l), "close": float(c)})
        if len(rows) < 10:
            return None, 0.0, 0.0
        df = pd.DataFrame(rows)
        ltp = float(meta.get("regularMarketPrice") or df["close"].iloc[-1])
        prev = float(meta.get("chartPreviousClose") or df["close"].iloc[-2])
        return df, ltp, prev
    except Exception:
        return None, 0.0, 0.0


# ==========================================
# PURE HEIKIN-ASHI + SUPPORT/RESISTANCE ENGINE
# (ZERO INDICATORS)
# ==========================================
def compute_heikin_ashi(df):
    """Pure Heikin-Ashi candle transformation."""
    ha_close = (df["open"] + df["high"] + df["low"] + df["close"]) / 4.0
    ha_open = [0.0] * len(df)
    ha_open[0] = (df["open"].iloc[0] + df["close"].iloc[0]) / 2.0
    for i in range(1, len(df)):
        ha_open[i] = (ha_open[i - 1] + ha_close.iloc[i - 1]) / 2.0

    ha_df = pd.DataFrame({
        "ts": df["ts"],
        "ha_open": ha_open,
        "ha_close": ha_close,
        "real_high": df["high"],
        "real_low": df["low"],
        "real_close": df["close"],
    })
    ha_df["ha_high"] = ha_df[["real_high", "ha_open", "ha_close"]].max(axis=1)
    ha_df["ha_low"] = ha_df[["real_low", "ha_open", "ha_close"]].min(axis=1)
    ha_df["color"] = ["GREEN" if c >= o else "RED" for c, o in zip(ha_df["ha_close"], ha_df["ha_open"])]
    return ha_df


def find_pure_sr_levels(df, current_price):
    """
    Pure Price-Action Support & Resistance using Swing Highs & Swing Lows
    (Zero mathematical indicators).
    """
    highs = df["high"].tolist()
    lows = df["low"].tolist()
    n = len(df)
    resistances = []
    supports = []

    for i in range(2, n - 2):
        # Swing High = Pure Resistance
        if highs[i] >= highs[i - 1] and highs[i] >= highs[i - 2] and highs[i] >= highs[i + 1] and highs[i] >= highs[i + 2]:
            if highs[i] > current_price:
                resistances.append(highs[i])
        # Swing Low = Pure Support
        if lows[i] <= lows[i - 1] and lows[i] <= lows[i - 2] and lows[i] <= lows[i + 1] and lows[i] <= lows[i + 2]:
            if lows[i] < current_price:
                supports.append(lows[i])

    # Fallback to structural range extremes if price is near all-time/session high or low
    period_high = max(highs[:-1])
    period_low = min(lows[:-1])

    near_res = min(resistances) if resistances else max(period_high, current_price * 1.004)
    far_res = sorted(list(set(resistances)))[1] if len(set(resistances)) > 1 else near_res + (near_res - current_price) * 0.85

    near_sup = max(supports) if supports else min(period_low, current_price * 0.996)
    far_sup = sorted(list(set(supports)), reverse=True)[1] if len(set(supports)) > 1 else near_sup - (current_price - near_sup) * 0.85

    return round(near_sup, 2), round(far_sup, 2), round(near_res, 2), round(far_res, 2)


def evaluate_ha_strategy(df, tf_label, step=None):
    """
    USER'S EXACT HEIKIN-ASHI + SUPPORT/RESISTANCE METHOD:
    1. Detect a streak of 2 or more consecutive same-color HA candles (e.g. >=2 GREEN or >=2 RED).
    2. Next, an opposite-color HA pullback/indecision candle forms -> Lock its exact High & Low.
    3. Wait for a subsequent candle to BREAK AND FINISH (CLOSE) beyond that opposite candle's High (BUY) or Low (SELL).
    4. Pro HA Best-Practice Filter: Confirm strong HA body close (no opposite rejection wick on breakout candle)
       and check Support/Resistance room so targets reach next structural S/R level cleanly.
    """
    if df is None or len(df) < 12:
        return None

    ha = compute_heikin_ashi(df)
    # Use completed candles for confirmation (iloc[-2] is the latest finished candle, iloc[-1] is currently forming)
    finished = ha.iloc[:-1].reset_index(drop=True)
    if len(finished) < 8:
        return None

    breakout_candle = finished.iloc[-1]
    b_color = breakout_candle["color"]
    b_close = float(breakout_candle["ha_close"])
    b_open = float(breakout_candle["ha_open"])
    b_high = float(breakout_candle["ha_high"])
    b_low = float(breakout_candle["ha_low"])
    real_entry = float(breakout_candle["real_close"])

    # Look back up to 5 finished candles to find the opposite-color pause candle preceded by >=2 same-color candles
    matched_setup = None
    for idx in range(len(finished) - 2, max(1, len(finished) - 6), -1):
        opp_candle = finished.iloc[idx]
        opp_color = opp_candle["color"]
        opp_high = float(opp_candle["ha_high"])
        opp_low = float(opp_candle["ha_low"])

        # Count consecutive same-color candles immediately BEFORE opp_candle
        streak_color = finished.iloc[idx - 1]["color"]
        if streak_color == opp_color:
            continue

        streak_count = 0
        for k in range(idx - 1, -1, -1):
            if finished.iloc[k]["color"] == streak_color:
                streak_count += 1
            else:
                break

        if streak_count >= 2:
            # Check if latest finished candle broke AND closed beyond opp_candle's High or Low
            # BUY BREAKOUT: Finished above opp_candle High + HA Green body
            if b_color == "GREEN" and b_close > opp_high and real_entry > opp_high:
                # Pro HA Filter: Strong bullish HA candle (no big lower wick)
                lower_wick = min(b_open, b_close) - b_low
                body = abs(b_close - b_open)
                is_strong_ha = lower_wick <= (body * 0.35)
                if is_strong_ha:
                    matched_setup = {
                        "side": "BUY",
                        "streak_color": streak_color,
                        "streak_count": streak_count,
                        "opp_color": opp_color,
                        "opp_high": round(opp_high, 2),
                        "opp_low": round(opp_low, 2),
                        "setup_ts": int(opp_candle["ts"]),
                    }
                    break

            # SELL BREAKOUT: Finished below opp_candle Low + HA Red body
            elif b_color == "RED" and b_close < opp_low and real_entry < opp_low:
                # Pro HA Filter: Strong bearish HA candle (no big upper wick)
                upper_wick = b_high - max(b_open, b_close)
                body = abs(b_close - b_open)
                is_strong_ha = upper_wick <= (body * 0.35)
                if is_strong_ha:
                    matched_setup = {
                        "side": "SELL",
                        "streak_color": streak_color,
                        "streak_count": streak_count,
                        "opp_color": opp_color,
                        "opp_high": round(opp_high, 2),
                        "opp_low": round(opp_low, 2),
                        "setup_ts": int(opp_candle["ts"]),
                    }
                    break

    near_sup, far_sup, near_res, far_res = find_pure_sr_levels(df.iloc[:-1], real_entry)

    if not matched_setup:
        return {
            "active": False,
            "near_sup": near_sup,
            "near_res": near_res,
            "ha_color": b_color,
        }

    side = matched_setup["side"]
    opp_high = matched_setup["opp_high"]
    opp_low = matched_setup["opp_low"]
    candle_range = max(opp_high - opp_low, real_entry * 0.0012)

    if side == "BUY":
        sl = round(min(opp_low, real_entry - candle_range * 1.15), 2)
        risk = max(real_entry - sl, real_entry * 0.001)
        # Target 1 = Nearest Resistance or 1.5x Risk; Target 2 = Next Resistance or 2.6x Risk
        t1 = round(max(near_res, real_entry + risk * 1.5), 2) if near_res > real_entry else round(real_entry + risk * 1.5, 2)
        t2 = round(max(far_res, t1 + risk * 1.1), 2) if far_res > t1 else round(real_entry + risk * 2.6, 2)
        strike_txt = f"{int(round(real_entry / step) * step)} CE" if step else "CASH / FUT BUY"
        setup_desc = (
            f"{matched_setup['streak_count']} {matched_setup['streak_color']} HA -> "
            f"{matched_setup['opp_color']} Pause (H:{opp_high} / L:{opp_low}) -> "
            f"Break & Close ABOVE {opp_high} | Target till Resistance {t1}"
        )
    else:
        sl = round(max(opp_high, real_entry + candle_range * 1.15), 2)
        risk = max(sl - real_entry, real_entry * 0.001)
        # Target 1 = Nearest Support or 1.5x Risk; Target 2 = Next Support or 2.6x Risk
        t1 = round(min(near_sup, real_entry - risk * 1.5), 2) if near_sup < real_entry else round(real_entry - risk * 1.5, 2)
        t2 = round(min(far_sup, t1 - risk * 1.1), 2) if far_sup < t1 else round(real_entry - risk * 2.6, 2)
        strike_txt = f"{int(round(real_entry / step) * step)} PE" if step else "CASH / FUT SELL"
        setup_desc = (
            f"{matched_setup['streak_count']} {matched_setup['streak_color']} HA -> "
            f"{matched_setup['opp_color']} Pause (H:{opp_high} / L:{opp_low}) -> "
            f"Break & Close BELOW {opp_low} | Target till Support {t1}"
        )

    return {
        "active": True,
        "side": side,
        "entry": round(real_entry, 2),
        "sl": sl,
        "t1": t1,
        "t2": t2,
        "near_sup": near_sup,
        "near_res": near_res,
        "opp_high": opp_high,
        "opp_low": opp_low,
        "strike": strike_txt,
        "desc": setup_desc,
        "setup_ts": matched_setup["setup_ts"],
    }


# ==========================================
# BACKGROUND SCANNER + 1-WEEK LEDGER UPDATER
# ==========================================
def update_trade_lifecycle(vault, asset_id, asset_name, asset_type, tf_label, sig, live_price):
    now_ist = get_ist_now()
    time_str = now_ist.strftime("%d %b, %I:%M:%S %p")
    sort_ts = int(now_ist.timestamp())
    tkey = f"{asset_id}_{tf_label}"

    with vault["lock"]:
        cur = vault["active_tf_trades"].get(tkey)

        # 1. Monitor existing LIVE / T1 HIT trade for Target or SL hit
        if cur and cur["status"] in ("LIVE", "T1 HIT"):
            side = cur["side"]
            if side == "BUY":
                if live_price <= cur["sl"] and cur["status"] == "LIVE":
                    cur["status"] = "SL HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"BUY SL {cur['sl']} hit at {live_price} ({time_str})",
                    }
                elif live_price >= cur["t2"]:
                    cur["status"] = "T2 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t2_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 2 HIT: {asset_name} ({tf_label})",
                        "body": f"BUY T2 {cur['t2']} achieved at {live_price} ({time_str})",
                    }
                elif live_price >= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"BUY T1 {cur['t1']} achieved at {live_price} ({time_str})",
                    }
            else:
                if live_price >= cur["sl"] and cur["status"] == "LIVE":
                    cur["status"] = "SL HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"SELL SL {cur['sl']} hit at {live_price} ({time_str})",
                    }
                elif live_price <= cur["t2"]:
                    cur["status"] = "T2 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t2_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 2 HIT: {asset_name} ({tf_label})",
                        "body": f"SELL T2 {cur['t2']} achieved at {live_price} ({time_str})",
                    }
                elif live_price <= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"SELL T1 {cur['t1']} achieved at {live_price} ({time_str})",
                    }

        # 2. Register new Heikin-Ashi Breakout signal if none active or previous closed
        if sig and sig.get("active"):
            uid = f"{asset_id}_{tf_label}_{sig['side']}_{sig['setup_ts']}"
            already_logged = any(item["uid"] == uid for item in vault["weekly_ledger"])
            can_open = (cur is None) or (cur["status"] in ("T2 HIT", "SL HIT"))

            if can_open and not already_logged:
                new_trade = {
                    "uid": uid,
                    "sort_ts": sort_ts,
                    "asset_id": asset_id,
                    "asset_name": asset_name,
                    "asset_type": asset_type,
                    "tf": tf_label,
                    "side": sig["side"],
                    "strike": sig["strike"],
                    "entry": sig["entry"],
                    "t1": sig["t1"],
                    "t2": sig["t2"],
                    "sl": sig["sl"],
                    "support": sig["near_sup"],
                    "resistance": sig["near_res"],
                    "desc": sig["desc"],
                    "signal_time": time_str,
                    "status": "LIVE",
                    "hit_time": "Active — Monitoring",
                    "hit_price": "-",
                }
                vault["active_tf_trades"][tkey] = new_trade
                vault["weekly_ledger"].insert(0, new_trade)
                vault["latest_alert"] = {
                    "id": f"new_{uid}",
                    "title": f"NEW {sig['side']} SIGNAL: {asset_name} ({tf_label})",
                    "body": f"Entry {sig['entry']} | T1 {sig['t1']} | T2 {sig['t2']} | SL {sig['sl']} ({time_str})",
                }


def run_scanner_cycle(vault, selected_index_id):
    # 1. Fetch instant spots for Indices
    nse_spots = fetch_nse_direct_ltp()
    bse_ltp, bse_prev = fetch_bse_sensex_ltp()

    with vault["lock"]:
        if "NIFTY" in nse_spots:
            vault["last_spots"]["NIFTY"] = nse_spots["NIFTY"]
        if "BANKNIFTY" in nse_spots:
            vault["last_spots"]["BANKNIFTY"] = nse_spots["BANKNIFTY"]
        if bse_ltp > 0:
            vault["last_spots"]["SENSEX"] = (bse_ltp, bse_prev)

    # 2. Scan all 6 Timeframes (1m, 5m, 15m, 30m, 1h, 1D) for the active Index
    active_idx = next(a for a in FNO_ASSETS if a["id"] == selected_index_id)
    idx_tf_results = {}

    def scan_idx_tf(tf_tuple):
        tf_label, yf_int, yf_rng = tf_tuple
        df, ltp, prev = fetch_yahoo_candles(active_idx["yf"], yf_int, yf_rng)
        if df is not None:
            sig = evaluate_ha_strategy(df, tf_label, step=active_idx["step"])
            return tf_label, sig, ltp, prev
        return tf_label, None, 0.0, 0.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for tf_label, sig, ltp, prev in ex.map(scan_idx_tf, TIMEFRAMES):
            idx_tf_results[tf_label] = sig
            if ltp > 0:
                with vault["lock"]:
                    if active_idx["id"] not in vault["last_spots"]:
                        vault["last_spots"][active_idx["id"]] = (ltp, prev)
                live_px = vault["last_spots"].get(active_idx["id"], (ltp, prev))[0]
                update_trade_lifecycle(vault, active_idx["id"], active_idx["name"], "INDEX F&O", tf_label, sig, live_px)

    # 3. Scan Nifty 50 Top Stocks across Intraday & Swing timeframes (5m, 15m, 1h, 1D)
    stock_scan_tfs = [("5m", "5m", "5d"), ("15m", "15m", "5d"), ("1h", "60m", "1mo"), ("1D", "1d", "6mo")]

    def scan_single_stock(sym):
        clean_name = sym.replace(".NS", "")
        hits = []
        for tf_label, yf_int, yf_rng in stock_scan_tfs:
            df, ltp, _ = fetch_yahoo_candles(sym, yf_int, yf_rng)
            if df is not None and ltp > 0:
                sig = evaluate_ha_strategy(df, tf_label, step=None)
                update_trade_lifecycle(vault, clean_name, clean_name, "NSE STOCK", tf_label, sig, ltp)
                if sig and sig.get("active"):
                    hits.append((clean_name, tf_label, sig))
        return hits

    # Scan top 25 high-liquidity Nifty 50 stocks per cycle smoothly without rate limits
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for _ in ex.map(scan_single_stock, NIFTY_50_STOCKS[:25]):
            pass

    save_weekly_vault(vault)
    return idx_tf_results


# ==========================================
# MAIN UI & LIVE FRAGMENT
# ==========================================
vault, week_key = load_weekly_vault()

if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = "NIFTY"
if "view_tab" not in st.session_state:
    st.session_state.view_tab = "SCANNER"


@st.fragment(run_every=8)
def live_dashboard():
    mkt_open, mkt_msg = is_indian_market_open()
    now_str = get_ist_now().strftime("%d %b %Y | %I:%M:%S %p IST")

    idx_tf_results = run_scanner_cycle(vault, st.session_state.selected_idx)
    render_browser_vault_and_notifier(vault, week_key)

    with vault["lock"]:
        spots = dict(vault["last_spots"])
        active_trades = dict(vault["active_tf_trades"])
        ledger = list(vault["weekly_ledger"])

    # TOP HEADER BAR
    idx_boxes_html = ""
    for item in FNO_ASSETS:
        ltp, prev = spots.get(item["id"], (0.0, 0.0))
        diff = ltp - prev if ltp and prev else 0.0
        pct = (diff / prev * 100.0) if prev else 0.0
        clr = "#34d399" if diff >= 0 else "#f87171"
        sign = "+" if diff >= 0 else ""
        idx_boxes_html += f"""
        <div class="qp-idx-box">
          <span style="font-size:11px;font-weight:800;color:#94a3b8;">{item['name']}</span>
          <span class="qp-mono" style="font-size:14px;font-weight:900;color:#f8fafc;">{ltp:,.2f}</span>
          <span class="qp-mono" style="font-size:11px;font-weight:800;color:{clr};">{sign}{diff:,.2f} ({sign}{pct:.2f}%)</span>
        </div>
        """

    st.markdown(f"""
    <div class="qp-topbar">
      <div style="display:flex;align-items:center;gap:10px;">
        <span style="font-size:16px;font-weight:900;color:#38bdf8;">⚡ QUANTPULSE PRO</span>
        <span class="qp-pill qp-neut">PURE HEIKIN-ASHI + S/R (NO INDICATORS)</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">{idx_boxes_html}</div>
      <div style="font-size:11px;font-weight:800;color:#cbd5e1;">
        <span class="live-dot"></span>{mkt_msg} &nbsp;|&nbsp; <span class="qp-mono">{now_str}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # NAVIGATION BUTTONS (INDICES + WEEKLY LOGS)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("📈 NIFTY 50 (1m–1D)", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "NIFTY" else "secondary"):
            st.session_state.selected_idx = "NIFTY"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c2:
        if st.button("🏦 BANK NIFTY (1m–1D)", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "BANKNIFTY" else "secondary"):
            st.session_state.selected_idx = "BANKNIFTY"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c3:
        if st.button("📊 SENSEX (1m–1D)", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "SENSEX" else "secondary"):
            st.session_state.selected_idx = "SENSEX"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c4:
        t_hits = sum(1 for x in ledger if x["status"] in ("T1 HIT", "T2 HIT"))
        sl_hits = sum(1 for x in ledger if x["status"] == "SL HIT")
        if st.button(f"🗂️ 1-WEEK DATA LOG ({len(ledger)} | ✅{t_hits} ❌{sl_hits})", type="primary" if st.session_state.view_tab == "WEEKLY_LOG" else "secondary"):
            st.session_state.view_tab = "WEEKLY_LOG"
            st.rerun()

    # ==========================================
    # VIEW 1: LIVE HEIKIN-ASHI + S/R SCANNER
    # ==========================================
    if st.session_state.view_tab == "SCANNER":
        sel_obj = next(a for a in FNO_ASSETS if a["id"] == st.session_state.selected_idx)
        st.markdown(f"<div style='font-size:13px;font-weight:900;color:#38bdf8;margin:6px 0;'>🎯 {sel_obj['name']} — ALL TIMEFRAMES (1m, 5m, 15m, 30m, 1h, 1D) HEIKIN-ASHI BREAKOUT & S/R</div>", unsafe_allow_html=True)

        for tf_label, _, _ in TIMEFRAMES:
            tkey = f"{sel_obj['id']}_{tf_label}"
            tr = active_trades.get(tkey)
            sig = idx_tf_results.get(tf_label)

            if tr:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                badge_cls = "qp-bull" if tr["side"] == "BUY" else "qp-bear"
                st.markdown(f"""
                <div class="qp-strip {st_cls}">
                  <div>
                    <span class="qp-tf-tag">{tf_label}</span>
                    <span class="qp-pill {badge_cls}">{tr['side']} ({tr['strike']})</span>
                    <span class="qp-pill qp-neut">STATUS: {tr['status']}</span>
                    <span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr['desc']}</span>
                  </div>
                  <div class="qp-mono" style="font-size:12px;font-weight:900;">
                    ENTRY: <span style="color:#38bdf8;">{tr['entry']}</span> &nbsp;|&nbsp;
                    T1: <span style="color:#34d399;">{tr['t1']}</span> &nbsp;|&nbsp;
                    T2: <span style="color:#10b981;">{tr['t2']}</span> &nbsp;|&nbsp;
                    SL: <span style="color:#f87171;">{tr['sl']}</span> &nbsp;|&nbsp;
                    <span style="color:#fde047;">Sent: {tr['signal_time']}</span>
                  </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                sup_txt = sig["near_sup"] if sig else "-"
                res_txt = sig["near_res"] if sig else "-"
                ha_col = sig["ha_color"] if sig else "SCANNING"
                st.markdown(f"""
                <div class="qp-strip qp-wait">
                  <div>
                    <span class="qp-tf-tag">{tf_label}</span>
                    <span class="qp-pill qp-neut">WAITING FOR HA PAUSE &amp; BREAKOUT CLOSE</span>
                    <span style="font-size:11px;color:#94a3b8;margin-left:6px;">Current HA Candle: <b>{ha_col}</b> | Pure Support: <b>{sup_txt}</b> | Pure Resistance: <b>{res_txt}</b></span>
                  </div>
                  <div class="qp-mono" style="font-size:11px;color:#94a3b8;">
                    Rule: ≥2 Same Color HA → Opposite Color Candle → Break &amp; Close High/Low
                  </div>
                </div>
                """, unsafe_allow_html=True)

        # ACTIVE NIFTY 50 STOCK SIGNALS SECTION
        st.markdown("<div style='font-size:13px;font-weight:900;color:#f59e0b;margin:14px 0 6px 0;'>🔥 NIFTY 50 TOP STOCKS — LIVE HEIKIN-ASHI BREAKOUT ALERTS (UPSIDE &amp; DOWNSIDE)</div>", unsafe_allow_html=True)
        stock_trades = [x for x in ledger if x["asset_type"] == "NSE STOCK"][:20]
        if not stock_trades:
            st.markdown("<div class='qp-strip qp-wait'><span style='font-size:12px;color:#94a3b8;'>Scanning Nifty 50 stocks across 5m, 15m, 1h &amp; 1D for ≥2 HA streak + opposite candle breakout close...</span></div>", unsafe_allow_html=True)
        else:
            for tr in stock_trades:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                badge_cls = "qp-bull" if tr["side"] == "BUY" else "qp-bear"
                st.markdown(f"""
                <div class="qp-strip {st_cls}">
                  <div>
                    <span class="qp-type-tag">{tr['asset_name']}</span>
                    <span class="qp-tf-tag">{tr['tf']}</span>
                    <span class="qp-pill {badge_cls}">{tr['side']}</span>
                    <span class="qp-pill qp-neut">{tr['status']}</span>
                    <span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr['desc']}</span>
                  </div>
                  <div class="qp-mono" style="font-size:12px;font-weight:900;">
                    ENTRY: <span style="color:#38bdf8;">{tr['entry']}</span> &nbsp;|&nbsp;
                    T1: <span style="color:#34d399;">{tr['t1']}</span> &nbsp;|&nbsp;
                    T2: <span style="color:#10b981;">{tr['t2']}</span> &nbsp;|&nbsp;
                    SL: <span style="color:#f87171;">{tr['sl']}</span>
                  </div>
                </div>
                """, unsafe_allow_html=True)

    # ==========================================
    # VIEW 2: 7-DAY (1 WEEK) COMPLETE HISTORY LOG
    # ==========================================
    else:
        st.markdown(f"<div style='font-size:14px;font-weight:900;color:#38bdf8;margin:8px 0;'>🗂️ 1-WEEK COMPLETE TRADE &amp; MESSAGE LEDGER (WEEK: {week_key}) — PERSISTS ACROSS REFRESHES</div>", unsafe_allow_html=True)
        if not ledger:
            st.info("No Heikin-Ashi breakout signals recorded yet for this week. Signals will auto-save here for 7 days.")
        else:
            for item in ledger:
                card_cls = "qp-green" if item["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if item["status"] == "SL HIT" else "qp-log-card")
                side_cls = "qp-bull" if item["side"] == "BUY" else "qp-bear"
                st.markdown(f"""
                <div class="qp-log-card {card_cls}">
                  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;">
                    <div>
                      <span class="qp-type-tag">{item['asset_type']}</span>
                      <span style="font-size:14px;font-weight:900;color:#ffffff;margin-right:6px;">{item['asset_name']}</span>
                      <span class="qp-tf-tag">{item['tf']}</span>
                      <span class="qp-pill {side_cls}">{item['side']} ({item['strike']})</span>
                      <span class="qp-pill qp-neut">{item['status']}</span>
                    </div>
                    <div class="qp-mono" style="font-size:11px;font-weight:800;color:#fde047;">
                      📩 Message Sent: {item['signal_time']} &nbsp;|&nbsp; ⏱️ Outcome Time: {item['hit_time']}
                    </div>
                  </div>
                  <div style="font-size:11px;color:#e2e8f0;margin-top:5px;">{item['desc']}</div>
                  <div class="qp-log-grid qp-mono">
                    <div><b>Entry:</b> {item['entry']}</div>
                    <div><b>Target 1 (S/R):</b> {item['t1']}</div>
                    <div><b>Target 2:</b> {item['t2']}</div>
                    <div><b>Stop Loss:</b> {item['sl']}</div>
                    <div><b>Support / Res:</b> {item['support']} / {item['resistance']}</div>
                    <div><b>Hit Price:</b> {item['hit_price']}</div>
                  </div>
                </div>
                """, unsafe_allow_html=True)


live_dashboard()
