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
# ULTRA-SMOOTH DARK EXECUTIVE CSS
# ==========================================
st.markdown(
    '<style>'
    '.stApp { background: linear-gradient(180deg, #070b19 0%, #040711 100%); color: #f8fafc; }'
    '.block-container { padding: 0.55rem 0.95rem 1.8rem 0.95rem !important; max-width: 1540px !important; }'
    'header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }'
    '[data-testid="stAppViewBlockContainer"], [data-testid="stVerticalBlock"], [data-testid="stFragment"], .element-container, .stMarkdown { opacity: 1 !important; transition: none !important; filter: none !important; }'
    '[data-testid="stStatusWidget"] { display: none !important; }'
    '.qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }'
    '.qp-topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; background: #0c1326; border: 1px solid #1e293b; border-radius: 12px; padding: 10px 16px; margin-bottom: 10px; box-shadow: 0 4px 18px rgba(0,0,0,0.45); }'
    '.qp-idx-box { display: flex; align-items: center; gap: 8px; background: #070b16; border: 1px solid #1e293b; border-radius: 8px; padding: 6px 12px; }'
    '.qp-card { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; border-radius: 10px; padding: 12px 16px; margin-bottom: 8px; border: 1px solid #1e293b; background: #0d152a; }'
    '.qp-buy { border: 1.5px solid #0284c7; border-left: 6px solid #38bdf8; background: linear-gradient(90deg, rgba(12, 74, 110, 0.45) 0%, #0d152a 100%); }'
    '.qp-sell { border: 1.5px solid #d97706; border-left: 6px solid #fbbf24; background: linear-gradient(90deg, rgba(120, 53, 15, 0.45) 0%, #0d152a 100%); }'
    '.qp-green { border: 2px solid #34d399 !important; border-left: 7px solid #6ee7b7 !important; background: linear-gradient(90deg, rgba(6, 78, 59, 0.96) 0%, rgba(4, 120, 87, 0.90) 100%) !important; }'
    '.qp-red { border: 2px solid #f87171 !important; border-left: 7px solid #fca5a5 !important; background: linear-gradient(90deg, rgba(127, 29, 29, 0.96) 0%, rgba(185, 28, 28, 0.90) 100%) !important; }'
    '.badge-buy { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: #0284c7; color: #ffffff; border: 1px solid #7dd3fc; }'
    '.badge-sell { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: #d97706; color: #ffffff; border: 1px solid #fde68a; }'
    '.badge-tf { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 900; background: #090e1c; color: #38bdf8; border: 1px solid #334155; }'
    '.badge-st { display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 800; background: rgba(0, 0, 0, 0.4); color: #f8fafc; border: 1px solid rgba(255,255,255,0.25); }'
    '.hl-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 8px; margin-top: 6px; }'
    '.hl-chip { display: flex; align-items: center; justify-content: space-between; background: #0d152a; border: 1px solid #1e293b; border-radius: 8px; padding: 9px 12px; font-size: 12px; font-weight: 800; }'
    'div.stButton > button { width: 100% !important; background-color: #0d152a !important; color: #f8fafc !important; border: 1.5px solid #1e293b !important; border-radius: 9px !important; padding: 9px 6px !important; font-weight: 800 !important; font-size: 12px !important; transition: none !important; }'
    'div.stButton > button:hover { border-color: #38bdf8 !important; background-color: #15213d !important; }'
    'div.stButton > button[kind="primary"] { background: linear-gradient(90deg, #0369a1, #1d4ed8) !important; border: 1.5px solid #38bdf8 !important; box-shadow: 0 0 12px rgba(56, 189, 248, 0.3) !important; }'
    '@keyframes pulseDot { 0% { opacity: 1; } 50% { opacity: 0.3; } 100% { opacity: 1; } }'
    '.live-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10b981; margin-right: 6px; animation: pulseDot 1s infinite; }'
    '</style>',
    unsafe_allow_html=True,
)

# ==========================================
# INDICES & TOP 50 NSE STOCKS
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

# Timeframes: 1m, 5m, 15m, 30m, 1D with timeframe-specific target multipliers
TIMEFRAMES = [
    ("1m",  "1m",  "1d"),
    ("5m",  "5m",  "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D",  "1d",  "1y"),
]

TF_TARGET_CFG = {
    "1m":  {"t1_mult": 1.15, "t2_mult": 1.85, "sl_mult": 1.00, "horizon": "Scalp (5-15m)"},
    "5m":  {"t1_mult": 1.35, "t2_mult": 2.25, "sl_mult": 1.05, "horizon": "Intraday (15-45m)"},
    "15m": {"t1_mult": 1.60, "t2_mult": 2.75, "sl_mult": 1.10, "horizon": "Intraday Trend (1-3h)"},
    "30m": {"t1_mult": 1.90, "t2_mult": 3.20, "sl_mult": 1.15, "horizon": "Session Swing (3-6h)"},
    "1D":  {"t1_mult": 2.40, "t2_mult": 4.20, "sl_mult": 1.25, "horizon": "Positional (2-5 Days)"},
}


def get_ist_now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def get_mon_to_sun_week_key():
    now = get_ist_now()
    iso_year, iso_week, _ = now.isocalendar()
    monday_date = now - timedelta(days=now.weekday())
    sunday_date = monday_date + timedelta(days=6)
    label = f"{monday_date.strftime('%d %b')} - {sunday_date.strftime('%d %b %Y')}"
    return f"{iso_year}-W{iso_week:02d}", label


def is_indian_market_open():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False, "Weekend (Weekly Data Active)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "NSE / BSE LIVE"
    elif mins < 555:
        return False, "Pre-Open (9:15 AM)"
    return False, "Market Closed (3:30 PM)"


# ==========================================
# 7-DAY PERSISTENT STORAGE VAULT (MON-SUN)
# ==========================================
@st.cache_resource
def get_global_vault():
    return {
        "lock": threading.Lock(),
        "week_key": "",
        "week_label": "",
        "active_tf_trades": {},
        "weekly_ledger": [],
        "btst_list": [],
        "high_low_list": [],
        "last_spots": {},
        "last_save_hash": "",
        "latest_alert": None,
        "scan_offset": 0,
    }


def _vault_filepath(week_key):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/ha_pure_v5_{week_key}.json"


def cleanup_previous_weeks(current_week_key):
    try:
        if not os.path.exists(".qp_vault"):
            return
        keep_name = f"ha_pure_v5_{current_week_key}.json"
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
            vault["btst_list"] = []
            vault["high_low_list"] = []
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
        const KEY = "qp_ha_pure_v5_{week_key}";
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
        if (alertId && localStorage.getItem("qp_ha_alert_v5") !== alertId) {{
          localStorage.setItem("qp_ha_alert_v5", alertId);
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
# LIVE DATA FETCHERS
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
        if len(rows) < 8:
            return None, 0.0, 0.0
        df = pd.DataFrame(rows)
        ltp = float(meta.get("regularMarketPrice") or df["close"].iloc[-1])
        prev = float(meta.get("chartPreviousClose") or df["close"].iloc[-2])
        return df, ltp, prev
    except Exception:
        return None, 0.0, 0.0


# ==========================================
# USER'S EXACT HEIKIN-ASHI STRATEGY ENGINE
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


def evaluate_exact_ha_strategy(df, tf_label, step=None):
    """
    USER'S EXACT HEIKIN-ASHI METHOD:
    1. Continuous streak of >= 2 same-color HA candles (Green or Red).
    2. Sudden opposite-color HA candle forms -> Lock its exact High & Low.
    3. ANY subsequent candle (whether immediately next or up to 12 candles later)
       that breaks AND closes (finishes) above that opposite candle's High -> BUY / CALL;
       or breaks AND closes below that opposite candle's Low -> SELL / PUT.
    4. Targets & Stop-Loss adapt dynamically to each timeframe (1m, 5m, 15m, 30m, 1D).
    """
    if df is None or len(df) < 8:
        return None

    ha = compute_heikin_ashi(df)
    finished = ha.iloc[:-1].reset_index(drop=True)
    if len(finished) < 5:
        return None

    latest_candle = finished.iloc[-1]
    prev_candle = finished.iloc[-2]
    b_color = latest_candle["color"]
    b_close = float(latest_candle["ha_close"])
    real_close = float(latest_candle["real_close"])
    prev_real_close = float(prev_candle["real_close"])

    # Scan backwards up to 12 finished candles for the opposite-color pause candle preceded by >= 2 same-color candles
    matched = None
    for idx in range(len(finished) - 2, max(1, len(finished) - 13), -1):
        opp = finished.iloc[idx]
        opp_color = opp["color"]
        opp_high = float(opp["ha_high"])
        opp_low = float(opp["ha_low"])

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
            # First candle that breaks and closes above opp_high
            if b_color == "GREEN" and b_close > opp_high and real_close > opp_high and prev_real_close <= opp_high:
                matched = {
                    "side": "BUY",
                    "streak_count": streak_count,
                    "streak_color": streak_color,
                    "opp_color": opp_color,
                    "opp_high": round(opp_high, 2),
                    "opp_low": round(opp_low, 2),
                    "candles_after": (len(finished) - 1) - idx,
                    "setup_ts": int(opp["ts"]),
                }
                break

            # First candle that breaks and closes below opp_low
            elif b_color == "RED" and b_close < opp_low and real_close < opp_low and prev_real_close >= opp_low:
                matched = {
                    "side": "SELL",
                    "streak_count": streak_count,
                    "streak_color": streak_color,
                    "opp_color": opp_color,
                    "opp_high": round(opp_high, 2),
                    "opp_low": round(opp_low, 2),
                    "candles_after": (len(finished) - 1) - idx,
                    "setup_ts": int(opp["ts"]),
                }
                break

    if not matched:
        return None

    cfg = TF_TARGET_CFG[tf_label]
    side = matched["side"]
    opp_high = matched["opp_high"]
    opp_low = matched["opp_low"]
    candle_range = max(opp_high - opp_low, real_close * 0.001)

    if side == "BUY":
        sl = round(min(opp_low, real_close - candle_range * cfg["sl_mult"]), 2)
        risk = max(real_close - sl, real_close * 0.001)
        t1 = round(real_close + risk * cfg["t1_mult"], 2)
        t2 = round(real_close + risk * cfg["t2_mult"], 2)
        atm = int(round(real_close / step) * step) if step else 0
        strike_txt = f"BUY {atm} CE (CALL)" if step else "UPSIDE BUY"
        desc = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} High {opp_high} Break (+{matched['candles_after']}c) · {cfg['horizon']}"
    else:
        sl = round(max(opp_high, real_close + candle_range * cfg["sl_mult"]), 2)
        risk = max(sl - real_close, real_close * 0.001)
        t1 = round(real_close - risk * cfg["t1_mult"], 2)
        t2 = round(real_close - risk * cfg["t2_mult"], 2)
        atm = int(round(real_close / step) * step) if step else 0
        strike_txt = f"BUY {atm} PE (PUT)" if step else "DOWNSIDE SELL"
        desc = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} Low {opp_low} Break (+{matched['candles_after']}c) · {cfg['horizon']}"

    return {
        "active": True,
        "side": side,
        "entry": round(real_close, 2),
        "sl": sl,
        "t1": t1,
        "t2": t2,
        "strike": strike_txt,
        "desc": desc,
        "setup_ts": matched["setup_ts"],
    }


def evaluate_btst_and_52w(df_1d, clean_name, ltp):
    """
    1. BTST Strategy (Buy Today Sell Tomorrow):
       - Daily Heikin-Ashi turns/continues strong GREEN (no lower wick)
       - Price closes in top 25% of day's range with > +1.0% intraday gain (strong institutional carry-forward).
    2. 52-Week / All-Time High & Low Scanner:
       - Checks if stock is within 1.5% of its 1-Year (52W) High or 52W Low.
    """
    btst_item = None
    hl_item = None

    if df_1d is None or len(df_1d) < 20 or ltp <= 0:
        return None, None

    ha_1d = compute_heikin_ashi(df_1d)
    last_ha = ha_1d.iloc[-1]
    prev_day_close = float(df_1d["close"].iloc[-2])
    day_high = float(df_1d["high"].iloc[-1])
    day_low = float(df_1d["low"].iloc[-1])
    day_range = max(day_high - day_low, 0.01)
    chg_pct = ((ltp - prev_day_close) / prev_day_close) * 100.0

    # BTST Check: Strong Green HA + Closing near Day High + > 0.9% move
    close_pos = (ltp - day_low) / day_range
    if last_ha["color"] == "GREEN" and close_pos >= 0.72 and chg_pct >= 0.90:
        t1 = round(ltp * 1.018, 2)
        sl = round(max(day_low, ltp * 0.988), 2)
        btst_item = {
            "name": clean_name,
            "entry": round(ltp, 2),
            "target": t1,
            "sl": sl,
            "chg_pct": round(chg_pct, 2),
            "reason": f"Strong HA Green Close near Day High (+{chg_pct:.2f}%)",
        }

    # 52-Week High / Low Check (using 1-year daily data)
    high_52w = float(df_1d["high"].max())
    low_52w = float(df_1d["low"].min())

    if ltp >= high_52w * 0.985:
        hl_item = {
            "name": clean_name,
            "price": round(ltp, 2),
            "tag": "52W HIGH",
            "dir": "UP",
            "level": round(high_52w, 2),
        }
    elif ltp <= low_52w * 1.015:
        hl_item = {
            "name": clean_name,
            "price": round(ltp, 2),
            "tag": "52W LOW",
            "dir": "DOWN",
            "level": round(low_52w, 2),
        }

    return btst_item, hl_item


# ==========================================
# SIGNAL LIFECYCLE & 7-DAY LEDGER ENGINE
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
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} SL {cur['sl']} hit at {live_price}",
                    }
                elif live_price >= cur["t2"]:
                    cur["status"] = "T2 HIT"
                    cur["hit_time"] = time_str
                    vault["latest_alert"] = {
                        "id": f"t2_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 2 HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} T2 {cur['t2']} hit at {live_price}",
                    }
                elif live_price >= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} T1 {cur['t1']} hit at {live_price}",
                    }
            else:
                if live_price >= cur["sl"] and cur["status"] == "LIVE":
                    cur["status"] = "SL HIT"
                    cur["hit_time"] = time_str
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} SL {cur['sl']} hit at {live_price}",
                    }
                elif live_price <= cur["t2"]:
                    cur["status"] = "T2 HIT"
                    cur["hit_time"] = time_str
                    vault["latest_alert"] = {
                        "id": f"t2_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 2 HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} T2 {cur['t2']} hit at {live_price}",
                    }
                elif live_price <= cur["t1"] and cur["status"] == "LIVE":
                    cur["status"] = "T1 HIT"
                    cur["hit_time"] = time_str
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET 1 HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} T1 {cur['t1']} hit at {live_price}",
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
                    "desc": sig["desc"],
                    "signal_time": time_str,
                    "status": "LIVE",
                    "hit_time": "Running",
                }
                vault["active_tf_trades"][tkey] = new_trade
                vault["weekly_ledger"].insert(0, new_trade)
                vault["latest_alert"] = {
                    "id": f"new_{uid}",
                    "title": f"{asset_name} ({tf_label}) — {sig['strike']}",
                    "body": f"Entry {sig['entry']} | T1 {sig['t1']} | T2 {sig['t2']} | SL {sig['sl']}",
                }


def run_scanner_cycle(vault):
    nse_spots = fetch_nse_direct_ltp()
    bse_ltp, bse_prev = fetch_bse_sensex_ltp()

    with vault["lock"]:
        if "NIFTY" in nse_spots:
            vault["last_spots"]["NIFTY"] = nse_spots["NIFTY"]
        if "BANKNIFTY" in nse_spots:
            vault["last_spots"]["BANKNIFTY"] = nse_spots["BANKNIFTY"]
        if bse_ltp > 0:
            vault["last_spots"]["SENSEX"] = (bse_ltp, bse_prev)

    # 1. Scan ALL 3 Indices simultaneously across 1m, 5m, 15m, 30m, 1D
    idx_tasks = [(idx_obj, tf_tuple) for idx_obj in FNO_ASSETS for tf_tuple in TIMEFRAMES]

    def scan_idx_task(pair):
        idx_obj, (tf_label, yf_int, yf_rng) = pair
        df, ltp, prev = fetch_yahoo_candles(idx_obj["yf"], yf_int, yf_rng)
        if df is not None:
            sig = evaluate_exact_ha_strategy(df, tf_label, step=idx_obj["step"])
            return idx_obj, tf_label, sig, ltp, prev
        return idx_obj, tf_label, None, 0.0, 0.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for idx_obj, tf_label, sig, ltp, prev in ex.map(scan_idx_task, idx_tasks):
            if ltp > 0:
                with vault["lock"]:
                    if idx_obj["id"] not in vault["last_spots"]:
                        vault["last_spots"][idx_obj["id"]] = (ltp, prev)
                live_px = vault["last_spots"].get(idx_obj["id"], (ltp, prev))[0]
                update_trade_lifecycle(vault, idx_obj["id"], idx_obj["name"], "INDEX", tf_label, sig, live_px)

    # 2. Scan Top 50 Nifty Stocks in fast rotating batches of 25
    with vault["lock"]:
        offset = vault.get("scan_offset", 0)
        batch = NIFTY_50_STOCKS[offset:offset + 25]
        vault["scan_offset"] = 0 if offset + 25 >= len(NIFTY_50_STOCKS) else offset + 25

    def scan_single_stock(sym):
        clean_name = sym.replace(".NS", "")
        btst_res, hl_res = None, None
        for tf_label, yf_int, yf_rng in TIMEFRAMES:
            df, ltp, _ = fetch_yahoo_candles(sym, yf_int, yf_rng)
            if df is not None and ltp > 0:
                sig = evaluate_exact_ha_strategy(df, tf_label, step=None)
                update_trade_lifecycle(vault, clean_name, clean_name, "STOCK", tf_label, sig, ltp)
                if tf_label == "1D":
                    btst_res, hl_res = evaluate_btst_and_52w(df, clean_name, ltp)
        return clean_name, btst_res, hl_res

    btst_updates = {}
    hl_updates = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for cname, b_item, h_item in ex.map(scan_single_stock, batch):
            btst_updates[cname] = b_item
            hl_updates[cname] = h_item

    with vault["lock"]:
        btst_map = {x["name"]: x for x in vault["btst_list"]}
        hl_map = {x["name"]: x for x in vault["high_low_list"]}
        for cname, b_item in btst_updates.items():
            if b_item:
                btst_map[cname] = b_item
            elif cname in btst_map:
                del btst_map[cname]
        for cname, h_item in hl_updates.items():
            if h_item:
                hl_map[cname] = h_item
            elif cname in hl_map:
                del hl_map[cname]
        vault["btst_list"] = sorted(btst_map.values(), key=lambda x: x["chg_pct"], reverse=True)
        vault["high_low_list"] = sorted(hl_map.values(), key=lambda x: x["name"])

    save_weekly_vault(vault)


# ==========================================
# MAIN EXECUTIVE DASHBOARD (5 CLEAN TABS)
# ==========================================
vault, week_key, week_label = load_weekly_vault()

if "active_tab" not in st.session_state:
    st.session_state.active_tab = "INDEX"


@st.fragment(run_every=8)
def live_dashboard():
    _, mkt_msg = is_indian_market_open()
    now_str = get_ist_now().strftime("%a %d %b | %I:%M:%S %p")

    run_scanner_cycle(vault)
    render_browser_vault_and_notifier(vault, week_key)

    with vault["lock"]:
        spots = dict(vault["last_spots"])
        ledger = list(vault["weekly_ledger"])
        btst_list = list(vault["btst_list"])
        high_low_list = list(vault["high_low_list"])

    # TOP BAR
    idx_parts = []
    for item in FNO_ASSETS:
        ltp, prev = spots.get(item["id"], (0.0, 0.0))
        diff = ltp - prev if ltp and prev else 0.0
        pct = (diff / prev * 100.0) if prev else 0.0
        clr = "#34d399" if diff >= 0 else "#f87171"
        sign = "+" if diff >= 0 else ""
        idx_parts.append(
            f'<div class="qp-idx-box">'
            f'<span style="font-size:11px;font-weight:800;color:#94a3b8;">{item["name"]}</span>'
            f'<span class="qp-mono" style="font-size:14px;font-weight:900;color:#ffffff;">{ltp:,.2f}</span>'
            f'<span class="qp-mono" style="font-size:11px;font-weight:800;color:{clr};">{sign}{diff:,.2f} ({sign}{pct:.2f}%)</span>'
            f'</div>'
        )
    idx_boxes_html = "".join(idx_parts)

    st.markdown(
        f'<div class="qp-topbar">'
        f'<div style="display:flex;align-items:center;gap:10px;">'
        f'<span style="font-size:17px;font-weight:900;color:#38bdf8;">⚡ QUANTPULSE PRO</span>'
        f'<span class="badge-tf">PURE HEIKIN-ASHI</span>'
        f'</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{idx_boxes_html}</div>'
        f'<div style="font-size:11px;font-weight:800;color:#cbd5e1;">'
        f'<span class="live-dot"></span>{mkt_msg} &nbsp;|&nbsp; <span class="qp-mono">{now_str}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 5 DEDICATED NAVIGATION BUTTONS (ZERO KHICHDI)
    idx_trades = [x for x in ledger if x["asset_type"] == "INDEX"]
    stk_trades = [x for x in ledger if x["asset_type"] == "STOCK"]
    t_hits = sum(1 for x in ledger if x["status"] in ("T1 HIT", "T2 HIT"))
    sl_hits = sum(1 for x in ledger if x["status"] == "SL HIT")

    b1, b2, b3, b4, b5 = st.columns(5)
    with b1:
        if st.button(f"📊 INDEX CE/PE ({len(idx_trades)})", type="primary" if st.session_state.active_tab == "INDEX" else "secondary"):
            st.session_state.active_tab = "INDEX"
            st.rerun()
    with b2:
        if st.button(f"🔥 TOP 50 STOCKS ({len(stk_trades)})", type="primary" if st.session_state.active_tab == "STOCKS" else "secondary"):
            st.session_state.active_tab = "STOCKS"
            st.rerun()
    with b3:
        if st.button(f"🌙 BTST ({len(btst_list)})", type="primary" if st.session_state.active_tab == "BTST" else "secondary"):
            st.session_state.active_tab = "BTST"
            st.rerun()
    with b4:
        if st.button(f"🏆 52W HIGH/LOW ({len(high_low_list)})", type="primary" if st.session_state.active_tab == "HIGHLOW" else "secondary"):
            st.session_state.active_tab = "HIGHLOW"
            st.rerun()
    with b5:
        if st.button(f"📅 7-DAY LOG (✅{t_hits} ❌{sl_hits})", type="primary" if st.session_state.active_tab == "WEEKLOG" else "secondary"):
            st.session_state.active_tab = "WEEKLOG"
            st.rerun()

    tab = st.session_state.active_tab

    # ==========================================
    # TAB 1: INDEX CALL (CE) & PUT (PE)
    # ==========================================
    if tab == "INDEX":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#38bdf8;margin:8px 0;">📊 NIFTY 50 · BANK NIFTY · SENSEX — HEIKIN-ASHI CALL &amp; PUT SIGNALS</div>', unsafe_allow_html=True)
        if not idx_trades:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">Scanning NIFTY 50, BANK NIFTY &amp; SENSEX (1m, 5m, 15m, 30m, 1D)... CALL / PUT signal will appear immediately on HA breakout close.</span></div>', unsafe_allow_html=True)
        else:
            cards = []
            for tr in idx_trades[:24]:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                side_badge = f'<span class="badge-buy">▲ {tr["strike"]}</span>' if tr["side"] == "BUY" else f'<span class="badge-sell">▼ {tr["strike"]}</span>'
                t_info = f'Hit: {tr["hit_time"]}' if tr["status"] != "LIVE" else f'Time: {tr["signal_time"]}'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span style="font-size:13px;font-weight:900;color:#ffffff;margin-right:6px;">{tr["asset_name"]}</span>'
                    f'<span class="badge-tf">{tr["tf"]}</span> {side_badge} <span class="badge-st">{tr["status"]}</span> '
                    f'<span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr["desc"]} · <b>{t_info}</b></span></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;">'
                    f'ENTRY: <span style="color:#38bdf8;">{tr["entry"]}</span> · '
                    f'T1: <span style="color:#6ee7b7;">{tr["t1"]}</span> · '
                    f'T2: <span style="color:#34d399;">{tr["t2"]}</span> · '
                    f'SL: <span style="color:#fca5a5;">{tr["sl"]}</span>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)

    # ==========================================
    # TAB 2: TOP 50 STOCKS (HA BREAKOUTS ONLY)
    # ==========================================
    elif tab == "STOCKS":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#fbbf24;margin:8px 0;">🔥 NIFTY 50 STOCKS — ACTIVE HEIKIN-ASHI BREAKOUTS (BUY &amp; SELL)</div>', unsafe_allow_html=True)
        if not stk_trades:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">Scanning all 50 Nifty stocks... Confirmed BUY / SELL breakouts will appear here with exact timing.</span></div>', unsafe_allow_html=True)
        else:
            cards = []
            for tr in stk_trades[:30]:
                st_cls = "qp-green" if tr["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if tr["status"] == "SL HIT" else ("qp-buy" if tr["side"] == "BUY" else "qp-sell"))
                side_badge = '<span class="badge-buy">▲ BUY UPSIDE</span>' if tr["side"] == "BUY" else '<span class="badge-sell">▼ SELL DOWNSIDE</span>'
                t_info = f'Hit: {tr["hit_time"]}' if tr["status"] != "LIVE" else f'Time: {tr["signal_time"]}'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span style="font-size:13px;font-weight:900;color:#ffffff;margin-right:6px;">{tr["asset_name"]}</span>'
                    f'<span class="badge-tf">{tr["tf"]}</span> {side_badge} <span class="badge-st">{tr["status"]}</span> '
                    f'<span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr["desc"]} · <b>{t_info}</b></span></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;">'
                    f'ENTRY: <span style="color:#38bdf8;">{tr["entry"]}</span> · '
                    f'T1: <span style="color:#6ee7b7;">{tr["t1"]}</span> · '
                    f'T2: <span style="color:#34d399;">{tr["t2"]}</span> · '
                    f'SL: <span style="color:#fca5a5;">{tr["sl"]}</span>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)

    # ==========================================
    # TAB 3: BTST (BUY TODAY SELL TOMORROW)
    # ==========================================
    elif tab == "BTST":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#34d399;margin:8px 0;">🌙 BTST CARRY-FORWARD PICKS (STRONG DAILY HA GREEN CLOSE NEAR DAY HIGH)</div>', unsafe_allow_html=True)
        if not btst_list:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">No BTST stocks matching strong daily HA close near day high right now.</span></div>', unsafe_allow_html=True)
        else:
            cards = []
            for item in btst_list:
                cards.append(
                    f'<div class="qp-card qp-buy">'
                    f'<div><span style="font-size:14px;font-weight:900;color:#ffffff;margin-right:8px;">{item["name"]}</span>'
                    f'<span class="badge-buy">▲ BTST BUY (+{item["chg_pct"]}%)</span> '
                    f'<span style="font-size:11px;color:#cbd5e1;margin-left:8px;">{item["reason"]}</span></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;">'
                    f'BUY @ <span style="color:#38bdf8;">{item["entry"]}</span> · '
                    f'NEXT DAY TARGET: <span style="color:#34d399;">{item["target"]}</span> · '
                    f'SL: <span style="color:#fca5a5;">{item["sl"]}</span>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)

    # ==========================================
    # TAB 4: 52-WEEK HIGH / LOW (CLEAN NAME + PRICE + SYMBOL)
    # ==========================================
    elif tab == "HIGHLOW":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#38bdf8;margin:8px 0;">🏆 TOP 50 STOCKS AT 52-WEEK HIGH / 52-WEEK LOW</div>', unsafe_allow_html=True)
        if not high_low_list:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">None of the Nifty 50 stocks are currently at 52-Week High or Low extremes.</span></div>', unsafe_allow_html=True)
        else:
            chips = []
            for item in high_low_list:
                if item["dir"] == "UP":
                    sym = '<span style="color:#34d399;font-weight:900;">▲ 52W HIGH</span>'
                    bdr = "border-left: 4px solid #10b981;"
                else:
                    sym = '<span style="color:#f87171;font-weight:900;">▼ 52W LOW</span>'
                    bdr = "border-left: 4px solid #ef4444;"
                chips.append(
                    f'<div class="hl-chip" style="{bdr}">'
                    f'<span style="color:#ffffff;">{item["name"]}</span>'
                    f'<span class="qp-mono" style="color:#cbd5e1;">₹{item["price"]:,.2f} &nbsp;{sym}</span>'
                    f'</div>'
                )
            st.markdown(f'<div class="hl-grid">{"".join(chips)}</div>', unsafe_allow_html=True)

    # ==========================================
    # TAB 5: 7-DAY DATA LOG (SATURDAY REVIEW)
    # ==========================================
    else:
        st.markdown(f'<div style="font-size:14px;font-weight:900;color:#38bdf8;margin:8px 0;">📅 7-DAY PERFORMANCE SHEET ({week_label}) — GREEN = TARGET HIT | RED = SL HIT</div>', unsafe_allow_html=True)
        if not ledger:
            st.info("No signals recorded yet this week. All signals, target hits (Green), and SL hits (Red) stay saved here till Sunday night.")
        else:
            cards = []
            for item in ledger:
                st_cls = "qp-green" if item["status"] in ("T1 HIT", "T2 HIT") else ("qp-red" if item["status"] == "SL HIT" else ("qp-buy" if item["side"] == "BUY" else "qp-sell"))
                side_badge = f'<span class="badge-buy">▲ {item["strike"]}</span>' if item["side"] == "BUY" else f'<span class="badge-sell">▼ {item["strike"]}</span>'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span class="badge-tf">{item["asset_type"]}</span> '
                    f'<span style="font-size:14px;font-weight:900;color:#ffffff;margin:0 6px;">{item["asset_name"]}</span>'
                    f'<span class="badge-tf">{item["tf"]}</span> {side_badge} <span class="badge-st">{item["status"]}</span>'
                    f'<div style="font-size:11px;color:#e2e8f0;margin-top:4px;">{item["desc"]} &nbsp;|&nbsp; Signal: <b>{item["signal_time"]}</b> &nbsp;|&nbsp; Outcome: <b>{item["hit_time"]}</b></div></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;text-align:right;">'
                    f'<div>ENTRY: <span style="color:#38bdf8;">{item["entry"]}</span> · SL: <span style="color:#fca5a5;">{item["sl"]}</span></div>'
                    f'<div style="margin-top:3px;">T1: <span style="color:#6ee7b7;">{item["t1"]}</span> · T2: <span style="color:#34d399;">{item["t2"]}</span></div>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)


live_dashboard()
