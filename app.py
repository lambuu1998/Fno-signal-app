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
# COOL PREMIUM NEON + COIN/EMOJI ANIMATION CSS
# ==========================================
st.markdown(
    '<style>'
    '.stApp { background: radial-gradient(circle at 15% 10%, #0f172a 0%, #050811 65%, #02040a 100%); color: #f8fafc; }'
    '.block-container { padding: 0.55rem 0.95rem 1.8rem 0.95rem !important; max-width: 1540px !important; }'
    'header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }'
    '[data-testid="stAppViewBlockContainer"], [data-testid="stVerticalBlock"], [data-testid="stFragment"], .element-container, .stMarkdown { opacity: 1 !important; transition: none !important; filter: none !important; }'
    '[data-testid="stStatusWidget"] { display: none !important; }'
    '.qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }'

    /* Top Glass Header */
    '.qp-topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; background: linear-gradient(90deg, rgba(15,23,42,0.95), rgba(30,41,59,0.75)); border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 14px; padding: 11px 18px; margin-bottom: 12px; box-shadow: 0 8px 28px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08); }'
    '.qp-idx-box { display: flex; align-items: center; gap: 8px; background: rgba(7, 11, 22, 0.9); border: 1px solid #1e293b; border-radius: 9px; padding: 6px 12px; box-shadow: inset 0 0 10px rgba(0,0,0,0.5); }'

    /* Cards & Glossy Shine */
    '.qp-card { position: relative; overflow: hidden; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; border-radius: 12px; padding: 13px 17px; margin-bottom: 9px; border: 1px solid #1e293b; background: rgba(13, 21, 42, 0.92); box-shadow: 0 4px 16px rgba(0,0,0,0.35); }'
    '.qp-buy { border: 1.5px solid #0284c7; border-left: 6px solid #38bdf8; background: linear-gradient(90deg, rgba(12, 74, 110, 0.52) 0%, #0d152a 100%); }'
    '.qp-sell { border: 1.5px solid #d97706; border-left: 6px solid #fbbf24; background: linear-gradient(90deg, rgba(120, 53, 15, 0.52) 0%, #0d152a 100%); }'

    /* Target Hit Green Card with Glossy Shine Sweep */
    '@keyframes greenShine { 0% { left: -100%; } 50% { left: 120%; } 100% { left: 120%; } }'
    '.qp-green { border: 2px solid #34d399 !important; border-left: 7px solid #6ee7b7 !important; background: linear-gradient(100deg, rgba(6, 78, 59, 0.96) 0%, rgba(4, 120, 87, 0.92) 60%, rgba(16, 185, 129, 0.85) 100%) !important; box-shadow: 0 0 22px rgba(16, 185, 129, 0.35) !important; }'
    '.qp-green::after { content: ""; position: absolute; top: 0; left: -100%; width: 55%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.18), transparent); transform: skewX(-22deg); animation: greenShine 3.2s infinite; pointer-events: none; }'

    /* SL Hit Red Card with Soft Pulse */
    '@keyframes redPulse { 0% { box-shadow: 0 0 12px rgba(239, 68, 68, 0.25); } 50% { box-shadow: 0 0 22px rgba(239, 68, 68, 0.45); } 100% { box-shadow: 0 0 12px rgba(239, 68, 68, 0.25); } }'
    '.qp-red { border: 2px solid #f87171 !important; border-left: 7px solid #fca5a5 !important; background: linear-gradient(100deg, rgba(127, 29, 29, 0.96) 0%, rgba(153, 27, 27, 0.92) 100%) !important; animation: redPulse 2.8s infinite; }'

    /* Badges */
    '.badge-buy { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: linear-gradient(90deg, #0284c7, #0ea5e9); color: #ffffff; border: 1px solid #7dd3fc; box-shadow: 0 0 8px rgba(56,189,248,0.4); }'
    '.badge-sell { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: linear-gradient(90deg, #b45309, #d97706); color: #ffffff; border: 1px solid #fde68a; box-shadow: 0 0 8px rgba(245,158,11,0.4); }'
    '.badge-tf { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 900; background: #090e1c; color: #38bdf8; border: 1px solid #334155; }'
    '.badge-st { display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 800; background: rgba(0, 0, 0, 0.42); color: #f8fafc; border: 1px solid rgba(255,255,255,0.28); }'

    /* 52W Grid */
    '.hl-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 8px; margin-top: 6px; }'
    '.hl-chip { display: flex; align-items: center; justify-content: space-between; background: #0d152a; border: 1px solid #1e293b; border-radius: 9px; padding: 9px 12px; font-size: 12px; font-weight: 800; }'

    /* Cool Glowing Buttons */
    'div.stButton > button { width: 100% !important; background: linear-gradient(180deg, #111b33 0%, #090f1f 100%) !important; color: #e2e8f0 !important; border: 1.5px solid #1e293b !important; border-radius: 10px !important; padding: 10px 6px !important; font-weight: 800 !important; font-size: 12px !important; letter-spacing: 0.3px !important; box-shadow: 0 3px 10px rgba(0,0,0,0.4) !important; transition: all 0.15s ease !important; }'
    'div.stButton > button:hover { border-color: #38bdf8 !important; color: #ffffff !important; box-shadow: 0 0 14px rgba(56, 189, 248, 0.35) !important; transform: translateY(-1px); }'
    'div.stButton > button[kind="primary"] { background: linear-gradient(90deg, #0284c7 0%, #2563eb 100%) !important; color: #ffffff !important; border: 1.5px solid #7dd3fc !important; box-shadow: 0 0 18px rgba(56, 189, 248, 0.5) !important; }'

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

TIMEFRAMES = [
    ("1m",  "1m",  "1d"),
    ("5m",  "5m",  "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D",  "1d",  "1y"),
]

TF_TARGET_CFG = {
    "1m":  {"t1_mult": 1.15, "t2_mult": 1.85, "sl_pad": 0.0018, "horizon": "Scalp (5-15m)"},
    "5m":  {"t1_mult": 1.35, "t2_mult": 2.25, "sl_pad": 0.0028, "horizon": "Intraday (15-45m)"},
    "15m": {"t1_mult": 1.60, "t2_mult": 2.75, "sl_pad": 0.0040, "horizon": "Intraday Trend (1-3h)"},
    "30m": {"t1_mult": 1.90, "t2_mult": 3.20, "sl_pad": 0.0055, "horizon": "Session Swing (3-6h)"},
    "1D":  {"t1_mult": 2.40, "t2_mult": 4.20, "sl_pad": 0.0120, "horizon": "Positional (2-5 Days)"},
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
        return False, "Weekend (Weekly Log Active)"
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
        "fx_event": None,
        "scan_offset": 0,
    }


def _vault_filepath(week_key):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/ha_pure_v6_{week_key}.json"


def cleanup_previous_weeks(current_week_key):
    try:
        if not os.path.exists(".qp_vault"):
            return
        keep_name = f"ha_pure_v6_{current_week_key}.json"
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


def render_browser_vault_and_fx(vault, week_key):
    with vault["lock"]:
        payload = {
            "week_key": week_key,
            "active_tf_trades": vault["active_tf_trades"],
            "weekly_ledger": vault["weekly_ledger"][:220],
        }
        alert_obj = vault.get("latest_alert")
        fx_obj = vault.get("fx_event")

    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    server_count = len(payload["weekly_ledger"])
    alert_id = alert_obj["id"] if alert_obj else ""
    alert_title = alert_obj["title"].replace('"', "'") if alert_obj else ""
    alert_body = alert_obj["body"].replace('"', "'") if alert_obj else ""

    fx_id = fx_obj["id"] if fx_obj else ""
    fx_type = fx_obj["type"] if fx_obj else ""

    components.html(f"""
    <script>
      (function() {{
        const KEY = "qp_ha_pure_v6_{week_key}";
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
        if (alertId && localStorage.getItem("qp_ha_alert_v6") !== alertId) {{
          localStorage.setItem("qp_ha_alert_v6", alertId);
          try {{
            if ("Notification" in window && Notification.permission === "granted") {{
              new Notification("{alert_title}", {{ body: "{alert_body}", requireInteraction: true }});
            }}
          }} catch(e) {{}}
        }}

        // Flying Coins (Target Hit) or Floating Sad Emoji (SL Hit)
        const fxId = "{fx_id}";
        const fxType = "{fx_type}";
        if (fxId && localStorage.getItem("qp_ha_fx_v6") !== fxId) {{
          localStorage.setItem("qp_ha_fx_v6", fxId);
          const doc = window.parent.document;
          const styleId = "qp_fx_anim_style";
          if (!doc.getElementById(styleId)) {{
            const st = doc.createElement("style");
            st.id = styleId;
            st.innerHTML = `
              @keyframes qpCoinFly {{
                0% {{ transform: translateY(100vh) scale(0.7) rotate(0deg); opacity: 1; }}
                85% {{ opacity: 1; }}
                100% {{ transform: translateY(-15vh) scale(1.25) rotate(360deg); opacity: 0; }}
              }}
              @keyframes qpSadFloat {{
                0% {{ transform: translateY(65vh) scale(0.8); opacity: 0.75; }}
                100% {{ transform: translateY(15vh) scale(1.1); opacity: 0; }}
              }}
            `;
            doc.head.appendChild(st);
          }}

          if (fxType === "TARGET") {{
            const icons = ["🪙", "💰", "✨", "🪙", "💵"];
            for (let i = 0; i < 24; i++) {{
              const el = doc.createElement("div");
              el.textContent = icons[i % icons.length];
              el.style.position = "fixed";
              el.style.left = (Math.random() * 92 + 4) + "vw";
              el.style.top = "0px";
              el.style.fontSize = (Math.random() * 14 + 22) + "px";
              el.style.zIndex = "999999";
              el.style.pointerEvents = "none";
              el.style.animation = `qpCoinFly ${{1.8 + Math.random() * 1.3}}s ease-out ${{Math.random() * 0.5}}s forwards`;
              doc.body.appendChild(el);
              setTimeout(() => el.remove(), 3800);
            }}
          }} else if (fxType === "SL") {{
            for (let i = 0; i < 5; i++) {{
              const el = doc.createElement("div");
              el.textContent = "☹️";
              el.style.position = "fixed";
              el.style.left = (18 + i * 16) + "vw";
              el.style.top = "0px";
              el.style.fontSize = "26px";
              el.style.zIndex = "999999";
              el.style.pointerEvents = "none";
              el.style.animation = `qpSadFloat ${{2.4 + Math.random() * 0.8}}s ease-out forwards`;
              doc.body.appendChild(el);
              setTimeout(() => el.remove(), 3500);
            }}
          }}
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
# USER'S EXACT HEIKIN-ASHI ENGINE
# (SWING-PROTECTED SL TO PREVENT WICK STOP-OUTS)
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
    1. >= 2 consecutive same-color HA candles (Green or Red).
    2. Opposite-color HA candle forms -> Lock its High & Low.
    3. Any subsequent candle (immediately next or up to 12 candles later) that breaks
       AND closes above High (BUY/CALL) or below Low (SELL/PUT) triggers the trade.
    4. Swing-Protected Stop-Loss: Placed below recent 4-candle swing low (for BUY)
       or above recent 4-candle swing high (for SELL) + timeframe buffer so minor wicks don't hit SL.
    """
    if df is None or len(df) < 8:
        return None

    ha = compute_heikin_ashi(df)
    finished = ha.iloc[:-1].reset_index(drop=True)
    if len(finished) < 6:
        return None

    latest_candle = finished.iloc[-1]
    prev_candle = finished.iloc[-2]
    b_color = latest_candle["color"]
    b_close = float(latest_candle["ha_close"])
    real_close = float(latest_candle["real_close"])
    prev_real_close = float(prev_candle["real_close"])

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

    # Recent 4-candle structural swing for wider wick-safe Stop-Loss
    recent_low = float(finished["real_low"].iloc[-4:].min())
    recent_high = float(finished["real_high"].iloc[-4:].max())
    pad = real_close * cfg["sl_pad"]

    if side == "BUY":
        sl = round(min(opp_low, recent_low) - pad, 2)
        risk = max(real_close - sl, pad * 1.5)
        t1 = round(real_close + risk * cfg["t1_mult"], 2)
        t2 = round(real_close + risk * cfg["t2_mult"], 2)
        atm = int(round(real_close / step) * step) if step else 0
        strike_txt = f"BUY {atm} CE (CALL)" if step else "UPSIDE BUY"
        desc = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} High {opp_high} Break · {cfg['horizon']}"
    else:
        sl = round(max(opp_high, recent_high) + pad, 2)
        risk = max(sl - real_close, pad * 1.5)
        t1 = round(real_close - risk * cfg["t1_mult"], 2)
        t2 = round(real_close - risk * cfg["t2_mult"], 2)
        atm = int(round(real_close / step) * step) if step else 0
        strike_txt = f"BUY {atm} PE (PUT)" if step else "DOWNSIDE SELL"
        desc = f"{matched['streak_count']} {matched['streak_color']} → {matched['opp_color']} Low {opp_low} Break · {cfg['horizon']}"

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

    high_52w = float(df_1d["high"].max())
    low_52w = float(df_1d["low"].min())

    if ltp >= high_52w * 0.985:
        hl_item = {
            "name": clean_name,
            "price": round(ltp, 2),
            "tag": "52W HIGH",
            "dir": "UP",
        }
    elif ltp <= low_52w * 1.015:
        hl_item = {
            "name": clean_name,
            "price": round(ltp, 2),
            "tag": "52W LOW",
            "dir": "DOWN",
        }

    return btst_item, hl_item


# ==========================================
# AUTO-MOVE LIFECYCLE (LIVE -> 7-DAY LOG ON HIT)
# ==========================================
def update_trade_lifecycle(vault, asset_id, asset_name, asset_type, tf_label, sig, live_price):
    now_ist = get_ist_now()
    time_str = now_ist.strftime("%a %d %b, %I:%M %p")
    sort_ts = int(now_ist.timestamp())
    tkey = f"{asset_id}_{tf_label}"

    with vault["lock"]:
        cur = vault["active_tf_trades"].get(tkey)

        # Monitor active trade; as soon as Target or SL hits, close it so it moves out of Active view into 7-Day Log
        if cur and cur["status"] == "LIVE":
            side = cur["side"]
            if side == "BUY":
                if live_price <= cur["sl"]:
                    cur["status"] = "SL HIT"
                    cur["hit_time"] = time_str
                    vault["fx_event"] = {"id": f"fx_sl_{cur['uid']}_{sort_ts}", "type": "SL"}
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} SL {cur['sl']} hit at {live_price}",
                    }
                elif live_price >= cur["t1"]:
                    cur["status"] = "T2 HIT" if live_price >= cur["t2"] else "T1 HIT"
                    cur["hit_time"] = time_str
                    vault["fx_event"] = {"id": f"fx_tgt_{cur['uid']}_{sort_ts}", "type": "TARGET"}
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} Target hit at {live_price}",
                    }
            else:
                if live_price >= cur["sl"]:
                    cur["status"] = "SL HIT"
                    cur["hit_time"] = time_str
                    vault["fx_event"] = {"id": f"fx_sl_{cur['uid']}_{sort_ts}", "type": "SL"}
                    vault["latest_alert"] = {
                        "id": f"sl_{cur['uid']}_{sort_ts}",
                        "title": f"SL HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} SL {cur['sl']} hit at {live_price}",
                    }
                elif live_price <= cur["t1"]:
                    cur["status"] = "T2 HIT" if live_price <= cur["t2"] else "T1 HIT"
                    cur["hit_time"] = time_str
                    vault["fx_event"] = {"id": f"fx_tgt_{cur['uid']}_{sort_ts}", "type": "TARGET"}
                    vault["latest_alert"] = {
                        "id": f"t1_{cur['uid']}_{sort_ts}",
                        "title": f"TARGET HIT: {asset_name} ({tf_label})",
                        "body": f"{cur['strike']} Target hit at {live_price}",
                    }

        if sig and sig.get("active"):
            uid = f"{asset_id}_{tf_label}_{sig['side']}_{sig['setup_ts']}"
            already_logged = any(item["uid"] == uid for item in vault["weekly_ledger"])
            can_open = (cur is None) or (cur["status"] in ("T1 HIT", "T2 HIT", "SL HIT"))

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
    render_browser_vault_and_fx(vault, week_key)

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
        f'<span style="font-size:17px;font-weight:900;color:#38bdf8;text-shadow:0 0 12px rgba(56,189,248,0.4);">⚡ QUANTPULSE PRO</span>'
        f'<span class="badge-tf">PURE HEIKIN-ASHI</span>'
        f'</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{idx_boxes_html}</div>'
        f'<div style="font-size:11px;font-weight:800;color:#cbd5e1;">'
        f'<span class="live-dot"></span>{mkt_msg} &nbsp;|&nbsp; <span class="qp-mono">{now_str}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # SEPARATE LIVE TRADES FROM COMPLETED (GREEN/RED) TRADES
    live_idx_trades = [x for x in ledger if x["asset_type"] == "INDEX" and x["status"] == "LIVE"]
    live_stk_trades = [x for x in ledger if x["asset_type"] == "STOCK" and x["status"] == "LIVE"]
    closed_trades = [x for x in ledger if x["status"] in ("T1 HIT", "T2 HIT", "SL HIT")]

    t_hits = sum(1 for x in closed_trades if x["status"] in ("T1 HIT", "T2 HIT"))
    sl_hits = sum(1 for x in closed_trades if x["status"] == "SL HIT")

    b1, b2, b3, b4, b5 = st.columns(5)
    with b1:
        if st.button(f"📊 INDEX CE/PE ({len(live_idx_trades)})", type="primary" if st.session_state.active_tab == "INDEX" else "secondary"):
            st.session_state.active_tab = "INDEX"
            st.rerun()
    with b2:
        if st.button(f"🔥 TOP 50 STOCKS ({len(live_stk_trades)})", type="primary" if st.session_state.active_tab == "STOCKS" else "secondary"):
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
    # TAB 1: LIVE INDEX CALL (CE) & PUT (PE) ONLY
    # ==========================================
    if tab == "INDEX":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#38bdf8;margin:8px 0;">📊 ACTIVE INDEX SIGNALS — TARGET/SL HIT AUTO-MOVES TO 7-DAY LOG</div>', unsafe_allow_html=True)
        if not live_idx_trades:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">Scanning NIFTY 50, BANK NIFTY &amp; SENSEX (1m, 5m, 15m, 30m, 1D)... New CALL / PUT signals will appear here.</span></div>', unsafe_allow_html=True)
        else:
            cards = []
            for tr in live_idx_trades:
                st_cls = "qp-buy" if tr["side"] == "BUY" else "qp-sell"
                side_badge = f'<span class="badge-buy">▲ {tr["strike"]}</span>' if tr["side"] == "BUY" else f'<span class="badge-sell">▼ {tr["strike"]}</span>'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span style="font-size:13px;font-weight:900;color:#ffffff;margin-right:6px;">{tr["asset_name"]}</span>'
                    f'<span class="badge-tf">{tr["tf"]}</span> {side_badge} <span class="badge-st">LIVE</span> '
                    f'<span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr["desc"]} · <b>{tr["signal_time"]}</b></span></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;">'
                    f'ENTRY: <span style="color:#38bdf8;">{tr["entry"]}</span> · '
                    f'T1: <span style="color:#6ee7b7;">{tr["t1"]}</span> · '
                    f'T2: <span style="color:#34d399;">{tr["t2"]}</span> · '
                    f'SL: <span style="color:#fca5a5;">{tr["sl"]}</span>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)

    # ==========================================
    # TAB 2: LIVE TOP 50 STOCKS ONLY
    # ==========================================
    elif tab == "STOCKS":
        st.markdown('<div style="font-size:13px;font-weight:900;color:#fbbf24;margin:8px 0;">🔥 ACTIVE TOP 50 STOCKS — TARGET/SL HIT AUTO-MOVES TO 7-DAY LOG</div>', unsafe_allow_html=True)
        if not live_stk_trades:
            st.markdown('<div class="qp-card"><span style="font-size:12px;color:#94a3b8;">Scanning all 50 Nifty stocks... Active BUY / SELL breakouts will appear here.</span></div>', unsafe_allow_html=True)
        else:
            cards = []
            for tr in live_stk_trades:
                st_cls = "qp-buy" if tr["side"] == "BUY" else "qp-sell"
                side_badge = '<span class="badge-buy">▲ BUY UPSIDE</span>' if tr["side"] == "BUY" else '<span class="badge-sell">▼ SELL DOWNSIDE</span>'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span style="font-size:13px;font-weight:900;color:#ffffff;margin-right:6px;">{tr["asset_name"]}</span>'
                    f'<span class="badge-tf">{tr["tf"]}</span> {side_badge} <span class="badge-st">LIVE</span> '
                    f'<span style="font-size:11px;color:#e2e8f0;margin-left:6px;">{tr["desc"]} · <b>{tr["signal_time"]}</b></span></div>'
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
        st.markdown('<div style="font-size:13px;font-weight:900;color:#34d399;margin:8px 0;">🌙 BTST CARRY-FORWARD PICKS (STRONG DAILY HA GREEN CLOSE)</div>', unsafe_allow_html=True)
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
    # TAB 4: 52-WEEK HIGH / LOW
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
    # TAB 5: 7-DAY DATA LOG (ONLY GREEN & RED HITS)
    # ==========================================
    else:
        st.markdown(f'<div style="font-size:14px;font-weight:900;color:#38bdf8;margin:8px 0;">📅 7-DAY COMPLETED TRADES ({week_label}) — ONLY GREEN (TARGET) &amp; RED (SL)</div>', unsafe_allow_html=True)
        if not closed_trades:
            st.info("Abhi tak koi Target ya SL hit nahi hua hai. Jaise hi koi trade Target ya SL hit karega, woh yahan Green ya Red box mein save ho jayega.")
        else:
            cards = []
            for item in closed_trades:
                is_win = item["status"] in ("T1 HIT", "T2 HIT")
                st_cls = "qp-green" if is_win else "qp-red"
                icon_tag = "🪙💰" if is_win else "☹️"
                side_badge = f'<span class="badge-buy">▲ {item["strike"]}</span>' if item["side"] == "BUY" else f'<span class="badge-sell">▼ {item["strike"]}</span>'
                cards.append(
                    f'<div class="qp-card {st_cls}">'
                    f'<div><span style="font-size:15px;margin-right:6px;">{icon_tag}</span>'
                    f'<span class="badge-tf">{item["asset_type"]}</span> '
                    f'<span style="font-size:14px;font-weight:900;color:#ffffff;margin:0 6px;">{item["asset_name"]}</span>'
                    f'<span class="badge-tf">{item["tf"]}</span> {side_badge} <span class="badge-st">{item["status"]}</span>'
                    f'<div style="font-size:11px;color:#f1f5f9;margin-top:4px;">{item["desc"]} &nbsp;|&nbsp; Sent: <b>{item["signal_time"]}</b> &nbsp;|&nbsp; Hit: <b>{item["hit_time"]}</b></div></div>'
                    f'<div class="qp-mono" style="font-size:12px;font-weight:900;text-align:right;">'
                    f'<div>ENTRY: <span style="color:#ffffff;">{item["entry"]}</span> · SL: <span style="color:#fecaca;">{item["sl"]}</span></div>'
                    f'<div style="margin-top:3px;">T1: <span style="color:#a7f3d0;">{item["t1"]}</span> · T2: <span style="color:#6ee7b7;">{item["t2"]}</span></div>'
                    f'</div></div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)


live_dashboard()
