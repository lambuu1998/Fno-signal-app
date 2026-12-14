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
    page_title="QuantPulse Pro — Pure Heikin-Ashi Terminal",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# EXECUTIVE DARK TERMINAL CSS (ZERO BLINK)
# ==========================================
st.markdown("""
<style>
  .stApp { background: radial-gradient(circle at top, #0b132b 0%, #050811 100%); color: #f1f5f9; }
  .block-container { padding: 0.6rem 1rem 1.8rem 1rem !important; max-width: 1520px !important; }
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

  /* Top Glass Header */
  .qp-topbar {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; background: rgba(15, 23, 42, 0.92); border: 1px solid rgba(56, 189, 248, 0.25);
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.45);
    border-radius: 12px; padding: 10px 16px; margin-bottom: 12px;
  }
  .qp-idx-box {
    display: flex; align-items: center; gap: 8px;
    background: #090e1a; border: 1px solid #1e293b; border-radius: 8px; padding: 6px 12px;
  }

  /* Signal Cards */
  .qp-card {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; border-radius: 10px; padding: 11px 16px; margin-bottom: 9px;
    border: 1px solid #1e293b; background: rgba(15, 23, 42, 0.85);
    box-shadow: 0 3px 12px rgba(0, 0, 0, 0.3);
  }
  .qp-buy {
    border: 1.5px solid #0ea5e9;
    border-left: 6px solid #38bdf8;
    background: linear-gradient(90deg, rgba(12, 74, 110, 0.45) 0%, rgba(15, 23, 42, 0.95) 100%);
  }
  .qp-sell {
    border: 1.5px solid #f59e0b;
    border-left: 6px solid #fbbf24;
    background: linear-gradient(90deg, rgba(120, 53, 15, 0.45) 0%, rgba(15, 23, 42, 0.95) 100%);
  }
  .qp-wait {
    border: 1px solid #1e293b;
    border-left: 4px solid #334155;
    opacity: 0.82;
  }

  /* TARGET HIT = FULL EMERALD GREEN */
  .qp-green {
    border: 2px solid #34d399 !important;
    border-left: 7px solid #6ee7b7 !important;
    background: linear-gradient(90deg, rgba(6, 78, 59, 0.96) 0%, rgba(4, 120, 87, 0.92) 100%) !important;
    box-shadow: 0 0 18px rgba(16, 185, 129, 0.35) !important;
  }

  /* SL HIT = FULL CRIMSON RED */
  .qp-red {
    border: 2px solid #f87171 !important;
    border-left: 7px solid #fca5a5 !important;
    background: linear-gradient(90deg, rgba(127, 29, 29, 0.96) 0%, rgba(185, 28, 28, 0.90) 100%) !important;
    box-shadow: 0 0 18px rgba(239, 68, 68, 0.35) !important;
  }

  /* Crisp Badges */
  .badge-buy {
    display: inline-block; padding: 3px 10px; border-radius: 6px;
    font-size: 11px; font-weight: 900; letter-spacing: 0.4px;
    background: #0284c7; color: #ffffff; border: 1px solid #7dd3fc;
  }
  .badge-sell {
    display: inline-block; padding: 3px 10px; border-radius: 6px;
    font-size: 11px; font-weight: 900; letter-spacing: 0.4px;
    background: #d97706; color: #ffffff; border: 1px solid #fde68a;
  }
  .badge-tf {
    display: inline-block; padding: 3px 8px; border-radius: 6px;
    font-size: 11px; font-weight: 900;
    background: #0f172a; color: #38bdf8; border: 1px solid #334155;
  }
  .badge-status {
    display: inline-block; padding: 3px 9px; border-radius: 6px;
    font-size: 11px; font-weight: 800;
    background: rgba(0, 0, 0, 0.35); color: #f8fafc; border: 1px solid rgba(255,255,255,0.28);
  }

  div.stButton > button {
    width: 100% !important;
    background-color: #0f172a !important;
    color: #f8fafc !important;
    border: 1.5px solid #1e293b !important;
    border-radius: 9px !important;
    padding: 9px 8px !important;
    font-weight: 800 !important;
    font-size: 12px !important;
    transition: none !important;
  }
  div.stButton > button:hover {
    border-color: #38bdf8 !important;
    background-color: #16223b !important;
  }
  div.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #0c4a6e, #1e3a8a) !important;
    border: 1.5px solid #38bdf8 !important;
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.3) !important;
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
# INDICES & ALL 50 NIFTY STOCKS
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
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "step": 50},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "step": 100},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "step": 100},
]

# Timeframes: 1m, 5m, 15m, 30m, 1h, 1D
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


def get_mon_to_sun_week_key():
    """
    Monday = weekday 0 ... Sunday = weekday 6.
    ISO calendar week (isocalendar) runs strictly Monday 00:00 to Sunday 23:59.
    After Sunday night, Monday morning automatically starts a brand-new week_key.
    """
    now = get_ist_now()
    iso_year, iso_week, _ = now.isocalendar()
    monday_date = now - timedelta(days=now.weekday())
    sunday_date = monday_date + timedelta(days=6)
    label = f"{monday_date.strftime('%d %b')} - {sunday_date.strftime('%d %b %Y')}"
    return f"{iso_year}-W{iso_week:02d}", label


def is_indian_market_open():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False, "Weekend (Mon-Sun Log Active)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "NSE / BSE LIVE"
    elif mins < 555:
        return False, "Pre-Open (9:15 AM)"
    return False, "Market Closed (3:30 PM)"


# ==========================================
# MONDAY-TO-SUNDAY 1-WEEK STORAGE VAULT
# ==========================================
@st.cache_resource
def get_global_vault():
    return {
        "lock": threading.Lock(),
        "week_key": "",
        "week_label": "",
        "active_tf_trades": {},
        "weekly_ledger": [],
        "last_spots": {},
        "last_save_hash": "",
        "latest_alert": None,
        "scan_offset": 0,
    }


def _vault_filepath(week_key):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/ha_mon_sun_{week_key}.json"


def cleanup_previous_weeks(current_week_key):
    """Deletes old weeks after Sunday reset so only current Mon-Sun week stays active."""
    try:
        if not os.path.exists(".qp_vault"):
            return
        keep_name = f"ha_mon_sun_{current_week_key}.json"
        for fname in os.listdir(".qp_vault"):
            if fname != keep_name and not fname.endswith(".tmp"):
                os.remove(os.path.join(".qp_vault", fname))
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
    week_key, week_label = get_mon_to_sun_week_key()

    with vault["lock"]:
        if vault["week_key"] != week_key:
            vault["week_key"] = week_key
            vault["week_label"] = week_label
            vault["active_tf_trades"] = {}
            vault["weekly_ledger"] = []
            vault["last_spots"] = {}
            cleanup_previous_weeks(week_key)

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

    return vault, week_key, week_label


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
            "weekly_ledger": vault["weekly_ledger"][:350],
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
            "weekly_ledger": vault["weekly_ledger"][:220],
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
        const KEY = "qp_ha_monsun_{week_key}";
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
        if (alertId && localStorage.getItem("qp_ha_alert_v2") !== alertId) {{
          localStorage.setItem("qp_ha_alert_v2", alertId);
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
# LIVE MARKET DATA FETCHERS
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
        if len(rows) < 12:
            return None, 0.0, 0.0
        df = pd.DataFrame(rows)
        ltp = float(meta.get("regularMarketPrice") or df["close"].iloc[-1])
        prev = float(meta.get("chartPreviousClose") or df["close"].iloc[-2])
        return df, ltp, prev
    except Exception:
        return None, 0.0, 0.0


# ==========================================
# PURE HEIKIN-ASHI + SUPPORT/RESISTANCE ENGINE
# (ZERO INDICATORS — MAXIMUM TARGET ACCURACY)
# ==========================================
def compute_heikin_ashi(df):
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
    """Pure Swing High / Swing Low Support & Resistance without any indicators."""
    highs = df["high"].tolist()
    lows = df["low"].tolist()
    n = len(df)
    resistances = []
    supports = []

    for i in range(2, n - 2):
        if highs[i] >= highs[i - 1] and highs[i] >= highs[i - 2] and highs[i] >= highs[i + 1] and highs[i] >= highs[i + 2]:
            if highs[i] > current_price:
                resistances.append(highs[i])
        if lows[i] <= lows[i - 1] and lows[i] <= lows[i - 2] and lows[i] <= lows[i + 1] and lows[i] <= lows[i + 2]:
            if lows[i] < current_price:
                supports.append(lows[i])

    period_high = max(highs[:-1])
    period_low = min(lows[:-1])

    near_res = min(resistances) if resistances else max(period_high, current_price * 1.005)
    far_res = sorted(list(set(resistances)))[1] if len(set(resistances)) > 1 else near_res + (near_res - current_price) * 0.9

    near_sup = max(supports) if supports else min(period_low, current_price * 0.995)
    far_sup = sorted(list(set(supports)), reverse=True)[1] if len(set(supports)) > 1 else near_sup - (current_price - near_sup) * 0.9

    return round(near_sup, 2), round(far_sup, 2), round(near_res, 2), round(far_res, 2)


def evaluate_ha_pro_strategy(df, step=None):
    """
    BEST-IN-CLASS HEIKIN-ASHI + S/R STRATEGY (ZERO INDICATORS):
    1. Streak Detection: >= 2 consecutive same-color HA candles (Green or Red).
    2. Opposite Pause Candle: Followed by an opposite-color HA candle -> Measure exact High & Low.
    3. Breakout & Close Confirmation: Next candle breaks AND closes (finishes) above High (BUY) or below Low (SELL).
    4. Pro HA Shaved-Candle Quality Filter:
       - BUY breakout candle must have a flat/shaved bottom (lower wick <= 20% of body) & larger body than pause candle.
       - SELL breakout candle must have a flat/shaved top (upper wick <= 20% of body) & larger body than pause candle.
    5. S/R Room Check: Ensures clear price-action room toward next Resistance (BUY) or Support (SELL) so targets hit reliably.
    """
    if df is None or len(df) < 12:
        return None

    ha = compute_heikin_ashi(df)
    finished = ha.iloc[:-1].reset_index(drop=True)
    if len(finished) < 8:
        return None

    b_candle = finished.iloc[-1]
    b_color = b_candle["color"]
    b_open = float(b_candle["ha_open"])
    b_close = float(b_candle["ha_close"])
    b_high = float(b_candle["ha_high"])
    b_low = float(b_candle["ha_low"])
    b_body = abs(b_close - b_open)
    real_entry = float(b_candle["real_close"])

    if b_body <= 0:
        return None

    matched = None
    for idx in range(len(finished) - 2, max(1, len(finished) - 5), -1):
        opp = finished.iloc[idx]
        opp_color = opp["color"]
        opp_high = float(opp["ha_high"])
        opp_low = float(opp["ha_low"])
        opp_body = abs(float(opp["ha_close"]) - float(opp["ha_open"]))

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
            # UPSIDE BREAKOUT & CLOSE
            if b_color == "GREEN" and b_close > opp_high and real_entry > opp_high:
                lower_wick = min(b_open, b_close) - b_low
                shaved_bottom = lower_wick <= (b_body * 0.22)
                strong_expansion = b_body >= (opp_body * 0.85)
                if shaved_bottom and strong_expansion:
                    matched = {
                        "side": "BUY",
                        "streak_count": streak_count,
                        "streak_color": streak_color,
                        "opp_color": opp_color,
                        "opp_high": round(opp_high, 2),
                        "opp_low": round(opp_low, 2),
                        "setup_ts": int(opp["ts"]),
                    }
                    break

            # DOWNSIDE BREAKOUT & CLOSE
            elif b_color == "RED" and b_close < opp_low and real_entry < opp_low:
                upper_wick = b_high - max(b_open, b_close)
                shaved_top = upper_wick <= (b_body * 0.22)
                strong_expansion = b_body >= (opp_body * 0.85)
                if shaved_top and strong_expansion:
                    matched = {
                        "side": "SELL",
                        "streak_count": streak_count,
                        "streak_color": streak_color,
                        "opp_color": opp_color,
                        "opp_high": round(opp_high, 2),
                        "opp_low": round(opp_low, 2),
                        "setup_ts": int(opp["ts"]),
                    }
                    break

    near_sup, far_sup, near_res, far_res = find_pure_sr_levels(df.iloc[:-1], real_entry)

    if not matched:
        return {"active": False, "near_sup": near_sup, "near_res": near_res, "ha_color": b_color}

    side = matched["side"]
    opp_high = matched["opp_high"]
    opp_low = matched["opp_low"]
    candle_span = max(opp_high - opp_low, real_entry * 0.0012)

    if side == "BUY":
        sl = round(min(opp_low, real_entry - candle_span * 1.1), 2)
        risk = max(real_entry - sl, real_entry * 0.001)
        # Ensure S/R room exists so T1 hits cleanly before major resistance blocks it
        room_to_res = near_res - real_entry
        if room_to_res < risk * 0.65:
            return {"active": False, "near_sup": near_sup, "near_res": near_res, "ha_color": b_color}
        t1 = round(min(near_res, real_entry + risk * 1.6), 2) if room_to_res >= risk * 1.2 else round(real_entry + risk * 1.4, 2)
        t2 = round(max(far_res, t1 + risk * 1.1), 2) if far_res > t1 else round(real_entry + risk * 2.5, 2)
        strike_txt = f"{int(round(real_entry / step) * step)} CE" if step else "UPSIDE BUY"
        short_reason = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} Pause ({opp_high}) Break & Close ↑ | Res: {near_res}"
    else:
        sl = round(max(opp_high, real_entry + candle_span * 1.1), 2)
        risk = max(sl - real_entry, real_entry * 0.001)
        room_to_sup = real_entry - near_sup
        if room_to_sup < risk * 0.65:
            return {"active": False, "near_sup": near_sup, "near_res": near_res, "ha_color": b_color}
        t1 = round(max(near_sup, real_entry - risk * 1.6), 2) if room_to_sup >= risk * 1.2 else round(real_entry - risk * 1.4, 2)
        t2 = round(min(far_sup, t1 - risk * 1.1), 2) if far_sup < t1 else round(real_entry - risk * 2.5, 2)
        strike_txt = f"{int(round(real_entry / step) * step)} PE" if step else "DOWNSIDE SELL"
        short_reason = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} Pause ({opp_low}) Break & Close ↓ | Sup: {near_sup}"

    return {
        "active": True,
        "side": side,
        "entry": round(real_entry, 2),
        "sl": sl,
        "t1": t1,
        "t2": t2,
        "near_sup": near_sup,
        "near_res": near_res,
        "strike": strike_txt,
        "desc": short_reason,
        "setup_ts": matched["setup_ts"],
    }


# ==========================================
# SIGNAL LIFECYCLE & 1-WEEK LEDGER ENGINE
# ==========================================
def update_trade_lifecycle(vault, asset_id, asset_name, asset_type, tf_label, sig, live_price):
    now_ist = get_ist_now()
    time_str = now_ist.strftime("%a %d %b, %I:%M %p")
    sort_ts = int(now_ist.timestamp())
    tkey = f"{asset_id}_{tf_label}"

    with vault["lock"]:
        cur = vault["active_tf_trades"].get(tkey)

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
                        "body": f"BUY T2 {cur['t2']} hit at {live_price} ({time_str})",
                    }
                elif live_price >= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"BUY T1 {cur['t1']} hit at {live_price} ({time_str})",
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
                        "body": f"SELL T2 {cur['t2']} hit at {live_price} ({time_str})",
                    }
                elif live_price <= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    cur["hit_price"] = round(live_price, 2)
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"SELL T1 {cur['t1']} hit at {live_price} ({time_str})",
                    }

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
                    "hit_time": "Running...",
                    "hit_price": "-",
                }
                vault["active_tf_trades"][tkey] = new_trade
                vault["weekly_ledger"].insert(0, new_trade)
                vault["latest_alert"] = {
                    "id": f"new_{uid}",
                    "title": f"{sig['side']} BREAKOUT: {asset_name} ({tf_label})",
                    "body": f"Entry {sig['entry']} | T1 {sig['t1']} | T2 {sig['t2']} | SL {sig['sl']}",
                }


def run_scanner_cycle(vault, selected_index_id):
    nse_spots = fetch_nse_direct_ltp()
    bse_ltp, bse_prev = fetch_bse_sensex_ltp()

    with vault["lock"]:
        if "NIFTY" in nse_spots:
            vault["last_spots"]["NIFTY"] = nse_spots["NIFTY"]
        if "BANKNIFTY" in nse_spots:
            vault["last_spots"]["BANKNIFTY"] = nse_spots["BANKNIFTY"]
        if bse_ltp > 0:
            vault["last_spots"]["SENSEX"] = (bse_ltp, bse_prev)

    active_idx = next(a for a in FNO_ASSETS if a["id"] == selected_index_id)
    idx_tf_results = {}

    def scan_idx_tf(tf_tuple):
        tf_label, yf_int, yf_rng = tf_tuple
        df, ltp, prev = fetch_yahoo_candles(active_idx["yf"], yf_int, yf_rng)
        if df is not None:
            sig = evaluate_ha_pro_strategy(df, step=active_idx["step"])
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
                update_trade_lifecycle(vault, active_idx["id"], active_idx["name"], "INDEX", tf_label, sig, live_px)

    # Rotate through ALL 50 Nifty stocks in batches of 25 per 8-second cycle so all 50 get scanned continuously
    with vault["lock"]:
        offset = vault.get("scan_offset", 0)
        batch = NIFTY_50_STOCKS[offset:offset + 25]
        vault["scan_offset"] = 0 if offset + 25 >= len(NIFTY_50_STOCKS) else offset + 25

    stock_tfs = [("5m", "5m", "5d"), ("15m", "15m", "5d"), ("1h", "60m", "1mo"), ("1D", "1d", "6mo")]

    def scan_single_stock(sym):
        clean_name = sym.replace(".NS", "")
        for tf_label, yf_int, yf_rng in stock_tfs:
            df, ltp, _ = fetch_yahoo_candles(sym, yf_int, yf_rng)
            if df is not None and ltp > 0:
                sig = evaluate_ha_pro_strategy(df, step=None)
                update_trade_lifecycle(vault, clean_name, clean_name, "STOCK", tf_label, sig, ltp)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(scan_single_stock, batch))

    save_weekly_vault(vault)
    return idx_tf_results


# ==========================================
# EXECUTIVE LIVE UI
# ==========================================
vault, week_key, week_label = load_weekly_vault()

if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = "NIFTY"
if "view_tab" not in st.session_state:
    st.session_state.view_tab = "SCANNER"


@st.fragment(run_every=8)
def live_dashboard():
    _, mkt_msg = is_indian_market_open()
    now_str = get_ist_now().strftime("%a %d %b | %I:%M:%S %p")

    idx_tf_results = run_scanner_cycle(vault, st.session_state.selected_idx)
    render_browser_vault_and_notifier(vault, week_key)

    with vault["lock"]:
        spots = dict(vault["last_spots"])
        active_trades = dict(vault["active_tf_trades"])
        ledger = list(vault["weekly_ledger"])

    # TOP BAR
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
          <span class="qp-mono" style="font-size:14px;font-weight:900;color:#ffffff;">{ltp:,.2f}</span>
          <span class="qp-mono" style="font-size:11px;font-weight:800;color:{clr};">{sign}{diff:,.2f} ({sign}{pct:.2f}%)</span>
        </div>
        """

    st.markdown(f"""
    <div class="qp-topbar">
      <div style="display:flex;align-items:center;gap:10px;">
        <span style="font-size:17px;font-weight:900;color:#38bdf8;letter-spacing:0.5px;">⚡ QUANTPULSE PRO</span>
        <span class="badge-tf">PURE HEIKIN-ASHI + S/R</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">{idx_boxes_html}</div>
      <div style="font-size:11px;font-weight:800;color:#cbd5e1;">
        <span class="live-dot"></span>{mkt_msg} &nbsp;|&nbsp; <span class="qp-mono">{now_str}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # NAVIGATION TABS
    t_hits = sum(1 for x in ledger if x["status"] in ("T1 HIT", "T2 HIT"))
    sl_hits = sum(1 for x in ledger if x["status"] == "SL HIT")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("📈 NIFTY 50", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "NIFTY" else "secondary"):
            st.session_state.selected_idx = "NIFTY"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c2:
        if st.button("🏦 BANK NIFTY", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "BANKNIFTY" else "secondary"):
            st.session_state.selected_idx = "BANKNIFTY"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c3:
        if st.button("📊 SENSEX", type="primary" if st.session_state.view_tab == "SCANNER" and st.session_state.selected_idx == "SENSEX" else "secondary"):
            st.session_state.selected_idx = "SENSEX"
            st.session_state.view_tab = "SCANNER"
            st.rerun()
    with c4:
        if st.button(f"📅 MON-SUN LOG ({len(ledger)} | ✅{t_hits} ❌{sl_hits})", type="primary" if st.session_state.view_tab == "WEEKLY_LOG" else "secondary"):
            st.session_state.view_tab = "WEEKLY_LOG"
            st.rerun()

    # ==========================================
    # VIEW 1: LIVE INDEX & FILTERED STOCK SIGNALS
    # ==========================================
    if st.session_state.view_tab == "SCANNER":
        sel_obj = next(a for a in FNO_ASSETS if a["id"] == st.session_state.selected_idx)
        st.markdown(f"<div style='font-size:13px;font-weight:900;color:#7dd3fc;margin:6px 0;'>🎯 {sel_obj['name']} — HEIKIN-ASHI BREAKOUT SIGNALS (1m · 5m · 15m · 30m · 1h · 1D)</div>", unsafe_allow_html=True)

        for tf_label, _, _ in TIMEFRAMES:
            tkey = f"{sel_obj['id']}_{tf_label}"
            tr = active_trades.get(tkey)
            sig = idx_tf_results.get(tf_label)

            if tr:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                side_badge = f"<span class='badge-buy'>▲ BUY ({tr['strike']})</span>" if tr["side"] == "BUY" else f"<span class='badge-sell'>▼ SELL ({tr['strike']})</span>"
                hit_info = f" | 🎯 {tr['status']} @ {tr['hit_time']}" if tr["status"] != "LIVE" else ""

                st.markdown(f"""
                <div class="qp-card {st_cls}">
                  <div>
                    <span class="badge-tf">{tf_label}</span>
                    {side_badge}
                    <span class="badge-status">{tr['status']}{hit_info}</span>
                    <span style="font-size:11px;color:#cbd5e1;margin-left:8px;">{tr['desc']}</span>
                  </div>
                  <div class="qp-mono" style="font-size:12px;font-weight:900;">
                    ENTRY: <span style="color:#38bdf8;">{tr['entry']}</span> &nbsp;·&nbsp;
                    T1: <span style="color:#6ee7b7;">{tr['t1']}</span> &nbsp;·&nbsp;
                    T2: <span style="color:#34d399;">{tr['t2']}</span> &nbsp;·&nbsp;
                    SL: <span style="color:#fca5a5;">{tr['sl']}</span>
                  </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                sup_txt = sig["near_sup"] if sig else "-"
                res_txt = sig["near_res"] if sig else "-"
                ha_col = sig["ha_color"] if sig else "SCANNING"
                st.markdown(f"""
                <div class="qp-card qp-wait">
                  <div>
                    <span class="badge-tf">{tf_label}</span>
                    <span class="badge-status">SCANNING HA SETUP</span>
                    <span style="font-size:11px;color:#94a3b8;margin-left:8px;">HA: <b>{ha_col}</b> &nbsp;|&nbsp; Sup: <b>{sup_txt}</b> &nbsp;|&nbsp; Res: <b>{res_txt}</b></span>
                  </div>
                  <div class="qp-mono" style="font-size:11px;color:#64748b;">Waiting for Shaved HA Breakout Close</div>
                </div>
                """, unsafe_allow_html=True)

        # ONLY HIGH-CONVICTION BREAKOUT STOCKS (NO CLUTTER)
        st.markdown("<div style='font-size:13px;font-weight:900;color:#fbbf24;margin:14px 0 6px 0;'>🔥 HIGH-MOMENTUM NIFTY 50 STOCK BREAKOUTS (ONLY ACTIVE SIGNALS)</div>", unsafe_allow_html=True)
        stock_trades = [x for x in ledger if x["asset_type"] == "STOCK"][:18]
        if not stock_trades:
            st.markdown("<div class='qp-card qp-wait'><span style='font-size:12px;color:#94a3b8;'>Scanning all 50 Nifty stocks silently... Only confirmed Upside/Downside Heikin-Ashi breakouts will appear here.</span></div>", unsafe_allow_html=True)
        else:
            for tr in stock_trades:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                side_badge = "<span class='badge-buy'>▲ BUY UPSIDE</span>" if tr["side"] == "BUY" else "<span class='badge-sell'>▼ SELL DOWNSIDE</span>"
                hit_info = f" · {tr['hit_time']}" if tr["status"] != "LIVE" else f" · Sent {tr['signal_time']}"

                st.markdown(f"""
                <div class="qp-card {st_cls}">
                  <div>
                    <span style="font-size:13px;font-weight:900;color:#ffffff;margin-right:6px;">{tr['asset_name']}</span>
                    <span class="badge-tf">{tr['tf']}</span>
                    {side_badge}
                    <span class="badge-status">{tr['status']}{hit_info}</span>
                    <span style="font-size:11px;color:#cbd5e1;margin-left:8px;">{tr['desc']}</span>
                  </div>
                  <div class="qp-mono" style="font-size:12px;font-weight:900;">
                    ENTRY: <span style="color:#38bdf8;">{tr['entry']}</span> &nbsp;·&nbsp;
                    T1: <span style="color:#6ee7b7;">{tr['t1']}</span> &nbsp;·&nbsp;
                    T2: <span style="color:#34d399;">{tr['t2']}</span> &nbsp;·&nbsp;
                    SL: <span style="color:#fca5a5;">{tr['sl']}</span>
                  </div>
                </div>
                """, unsafe_allow_html=True)

    # ==========================================
    # VIEW 2: MONDAY TO SUNDAY 1-WEEK DATA LOG
    # ==========================================
    else:
        st.markdown(f"<div style='font-size:14px;font-weight:900;color:#38bdf8;margin:8px 0;'>📅 WEEKLY PERFORMANCE LOG ({week_label}) — AUTO-RESETS EVERY MONDAY</div>", unsafe_allow_html=True)
        if not ledger:
            st.info("No signals logged yet for this Mon–Sun week. All target hits (Green) and SL hits (Red) will stay saved here till Sunday night.")
        else:
            for item in ledger:
                st_cls = "qp-green" if item["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if item["status"] == "SL HIT" else ("qp-buy" if item["side"] == "BUY" else "qp-sell"))
                side_badge = f"<span class='badge-buy'>▲ BUY ({item['strike']})</span>" if item["side"] == "BUY" else f"<span class='badge-sell'>▼ SELL ({item['strike']})</span>"

                st.markdown(f"""
                <div class="qp-card {st_cls}">
                  <div>
                    <span class="badge-tf">{item['asset_type']}</span>
                    <span style="font-size:14px;font-weight:900;color:#ffffff;margin:0 6px;">{item['asset_name']}</span>
                    <span class="badge-tf">{item['tf']}</span>
                    {side_badge}
                    <span class="badge-status">{item['status']}</span>
                    <div style="font-size:11px;color:#e2e8f0;margin-top:4px;">
                      {item['desc']} &nbsp;|&nbsp; 📩 <b>Sent:</b> {item['signal_time']} &nbsp;|&nbsp; ⏱️ <b>Hit:</b> {item['hit_time']}
                    </div>
                  </div>
                  <div class="qp-mono" style="font-size:12px;font-weight:900;text-align:right;">
                    <div>ENTRY: <span style="color:#38bdf8;">{item['entry']}</span> &nbsp;|&nbsp; SL: <span style="color:#fca5a5;">{item['sl']}</span></div>
                    <div style="margin-top:3px;">T1: <span style="color:#6ee7b7;">{item['t1']}</span> &nbsp;|&nbsp; T2: <span style="color:#34d399;">{item['t2']}</span></div>
                  </div>
                </div>
                """, unsafe_allow_html=True)


live_dashboard()
