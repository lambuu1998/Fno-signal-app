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
st.markdown("""
<style>
  .stApp { background: radial-gradient(circle at 15% 10%, #0f172a 0%, #050811 65%, #02040a 100%); color: #f8fafc; }
  .block-container { padding: 0.55rem 0.95rem 1.8rem 0.95rem !important; max-width: 1540px !important; }
  header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }
  [data-testid="stAppViewBlockContainer"], [data-testid="stVerticalBlock"], [data-testid="stFragment"], .element-container, .stMarkdown { opacity: 1 !important; transition: none !important; filter: none !important; }
  [data-testid="stStatusWidget"] { display: none !important; }
  .qp-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }

  .qp-topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; background: linear-gradient(90deg, rgba(15,23,42,0.95), rgba(30,41,59,0.75)); border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 14px; padding: 11px 18px; margin-bottom: 12px; box-shadow: 0 8px 28px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08); }
  .qp-idx-box { display: flex; align-items: center; gap: 8px; background: rgba(7, 11, 22, 0.9); border: 1px solid #1e293b; border-radius: 9px; padding: 6px 12px; box-shadow: inset 0 0 10px rgba(0,0,0,0.5); }

  .qp-card { position: relative; overflow: hidden; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; border-radius: 12px; padding: 13px 17px; margin-bottom: 9px; border: 1px solid #1e293b; background: rgba(13, 21, 42, 0.92); box-shadow: 0 4px 16px rgba(0,0,0,0.35); }
  .qp-buy { border: 1.5px solid #0284c7; border-left: 6px solid #38bdf8; background: linear-gradient(90deg, rgba(12, 74, 110, 0.52) 0%, #0d152a 100%); }
  .qp-sell { border: 1.5px solid #d97706; border-left: 6px solid #fbbf24; background: linear-gradient(90deg, rgba(120, 53, 15, 0.52) 0%, #0d152a 100%); }

  @keyframes greenShine { 0% { left: -100%; } 50% { left: 120%; } 100% { left: 120%; } }
  .qp-green { border: 2px solid #34d399 !important; border-left: 7px solid #6ee7b7 !important; background: linear-gradient(100deg, rgba(6, 78, 59, 0.96) 0%, rgba(4, 120, 87, 0.92) 60%, rgba(16, 185, 129, 0.85) 100%) !important; box-shadow: 0 0 22px rgba(16, 185, 129, 0.35) !important; }
  .qp-green::after { content: ""; position: absolute; top: 0; left: -100%; width: 55%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.18), transparent); transform: skewX(-22deg); animation: greenShine 3.2s infinite; pointer-events: none; }

  @keyframes redPulse { 0% { box-shadow: 0 0 12px rgba(239, 68, 68, 0.25); } 50% { box-shadow: 0 0 22px rgba(239, 68, 68, 0.45); } 100% { box-shadow: 0 0 12px rgba(239, 68, 68, 0.25); } }
  .qp-red { border: 2px solid #f87171 !important; border-left: 7px solid #fca5a5 !important; background: linear-gradient(100deg, rgba(127, 29, 29, 0.96) 0%, rgba(153, 27, 27, 0.92) 100%) !important; animation: redPulse 2.8s infinite; }

  .badge-buy { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: linear-gradient(90deg, #0284c7, #0ea5e9); color: #ffffff; border: 1px solid #7dd3fc; box-shadow: 0 0 8px rgba(56,189,248,0.4); }
  .badge-sell { display: inline-block; padding: 3px 10px; border-radius: 6px; font-size: 11px; font-weight: 900; background: linear-gradient(90deg, #b45309, #d97706); color: #ffffff; border: 1px solid #fde68a; box-shadow: 0 0 8px rgba(245,158,11,0.4); }
  .badge-tf { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 900; background: #090e1c; color: #38bdf8; border: 1px solid #334155; }
  .badge-st { display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 800; background: rgba(0, 0, 0, 0.42); color: #f8fafc; border: 1px solid rgba(255,255,255,0.28); }

  .hl-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 8px; margin-top: 6px; }
  .hl-chip { display: flex; align-items: center; justify-content: space-between; background: #0d152a; border: 1px solid #1e293b; border-radius: 9px; padding: 9px 12px; font-size: 12px; font-weight: 800; }

  div.stButton > button { width: 100% !important; background: linear-gradient(180deg, #111b33 0%, #090f1f 100%) !important; color: #e2e8f0 !important; border: 1.5px solid #1e293b !important; border-radius: 10px !important; padding: 10px 6px !important; font-weight: 800 !important; font-size: 12px !important; letter-spacing: 0.3px !important; box-shadow: 0 3px 10px rgba(0,0,0,0.4) !important; transition: all 0.15s ease !important; }
  div.stButton > button:hover { border-color: #38bdf8 !important; color: #ffffff !important; box-shadow: 0 0 14px rgba(56, 189, 248, 0.35) !important; transform: translateY(-1px); }
  div.stButton > button[kind="primary"] { background: linear-gradient(90deg, #0284c7 0%, #2563eb 100%) !important; color: #ffffff !important; border: 1.5px solid #7dd3fc !important; box-shadow: 0 0 18px rgba(56, 189, 248, 0.5) !important; }

  @keyframes pulseDot { 0% { opacity: 1; } 50% { opacity: 0.3; } 100% { opacity: 1; } }
  .live-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10b981; margin-right: 6px; animation: pulseDot 1s infinite; }
</style>
""", unsafe_allow_html=True)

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

TF_CACHE_TTL = {"1m": 12, "5m": 45, "15m": 90, "30m": 180, "1D": 600}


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
        "ohlc_cache": {},
    }


def _vault_filepath(week_key):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/ha_pure_v7_{week_key}.json"


def cleanup_previous_weeks(current_week_key):
    try:
        if not os.path.exists(".qp_vault"):
            return
        keep_name = f"ha_pure_v7_{current_week_key}.json"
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
        const KEY = "qp_ha_pure_v7_{week_key}";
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
        if (alertId && localStorage.getItem("qp_ha_alert_v7") !== alertId) {{
          localStorage.setItem("qp_ha_alert_v7", alertId);
          try {{
            if ("Notification" in window && Notification.permission === "granted") {{
              new Notification("{alert_title}", {{ body: "{alert_body}", requireInteraction: true }});
            }}
          }} catch(e) {{}}
        }}

        const fxId = "{fx_id}";
        const fxType = "{fx_type}";
        if (fxId && localStorage.getItem("qp_ha_fx_v7") !== fxId) {{
          localStorage.setItem("qp_ha_fx_v7", fxId);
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
# ULTRA-FAST CACHED YAHOO OHLC FETCHER (1.5s TIMEOUT)
# ==========================================
def http_json(url, headers=None, timeout=1.5):
    default_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
        "Accept": "application/json,text/plain,*/*",
    }
    if headers:
        default_headers.update(headers)
    req = urllib.request.Request(url, headers=default_headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_yf_ohlc_cached(vault, symbol, tf_label, interval, rng):
    cache_key = f"{symbol}_{tf_label}"
    now_ts = time.time()
    ttl = TF_CACHE_TTL.get(tf_label, 30)

    cached = vault["ohlc_cache"].get(cache_key)
    if cached and (now_ts - cached["ts"]) < ttl:
        return cached["df"]

    try:
        enc_sym = urllib.parse.quote(symbol)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{enc_sym}?interval={interval}&range={rng}"
        data = http_json(url, timeout=1.6)
        res = data["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        meta = res.get("meta", {})
        df = pd.DataFrame({
            "Open": q["open"],
            "High": q["high"],
            "Low": q["low"],
            "Close": q["close"],
        }).dropna()
        if df.empty:
            return cached["df"] if cached else None
        df.attrs["prev_close"] = float(meta.get("chartPreviousClose") or df["Close"].iloc[0])
        df.attrs["52w_high"] = float(meta.get("fiftyTwoWeekHigh") or df["High"].max())
        df.attrs["52w_low"] = float(meta.get("fiftyTwoWeekLow") or df["Low"].min())
        vault["ohlc_cache"][cache_key] = {"ts": now_ts, "df": df}
        return df
    except Exception:
        return cached["df"] if cached else None


# ==========================================
# PURE HEIKIN-ASHI + SUPPORT/RESISTANCE ENGINE
# ==========================================
def compute_heikin_ashi(df):
    ha_close = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4.0
    ha_open = [float((df["Open"].iloc[0] + df["Close"].iloc[0]) / 2.0)]
    for i in range(1, len(df)):
        ha_open.append((ha_open[i - 1] + float(ha_close.iloc[i - 1])) / 2.0)
    ha = pd.DataFrame(index=df.index)
    ha["Open"] = ha_open
    ha["Close"] = ha_close
    ha["High"] = pd.concat([df["High"], ha["Open"], ha["Close"]], axis=1).max(axis=1)
    ha["Low"] = pd.concat([df["Low"], ha["Open"], ha["Close"]], axis=1).min(axis=1)
    ha["Green"] = ha["Close"] > ha["Open"]
    return ha


def evaluate_pure_ha_signal(symbol, display_name, tf_label, df, is_index=False, step=50):
    if df is None or len(df) < 12:
        return None
    ha = compute_heikin_ashi(df)
    ltp = float(df["Close"].iloc[-1])

    # Support & Resistance from last 25 candles
    recent = df.iloc[-26:-1]
    res_lvl = float(recent["High"].max())
    sup_lvl = float(recent["Low"].min())

    # Pattern 1: 2+ consecutive same-color HA candles -> opposite color pivot candle -> breakout close
    # Pattern 2: Strong Trend Continuation / Pullback Rejection off S/R
    c_prev2 = bool(ha["Green"].iloc[-4])
    c_prev1 = bool(ha["Green"].iloc[-3])
    pivot_green = bool(ha["Green"].iloc[-2])
    curr_green = bool(ha["Green"].iloc[-1])

    pivot_high = float(ha["High"].iloc[-2])
    pivot_low = float(ha["Low"].iloc[-2])
    curr_close = float(ha["Close"].iloc[-1])

    side = None
    reason = ""

    # Bullish Reversal Breakout: 2+ Red HA -> 1 Green HA pivot -> Close above pivot high (or near Support bounce)
    if (not c_prev2) and (not c_prev1) and pivot_green and curr_green and curr_close > pivot_high:
        side = "BUY"
        reason = "HA Reversal Breakout + S/R"
    # Bearish Reversal Breakdown: 2+ Green HA -> 1 Red HA pivot -> Close below pivot low
    elif c_prev2 and c_prev1 and (not pivot_green) and (not curr_green) and curr_close < pivot_low:
        side = "SELL"
        reason = "HA Reversal Breakdown + S/R"
    # Method 2: 3 consecutive strong momentum HA candles breaking S/R
    elif c_prev2 and c_prev1 and pivot_green and curr_green and ltp >= res_lvl * 0.9985:
        side = "BUY"
        reason = "HA Momentum + Resistance Breakout"
    elif (not c_prev2) and (not c_prev1) and (not pivot_green) and (not curr_green) and ltp <= sup_lvl * 1.0015:
        side = "SELL"
        reason = "HA Momentum + Support Breakdown"

    if not side:
        return None

    cfg = TF_TARGET_CFG[tf_label]
    candle_rng = max(abs(pivot_high - pivot_low), ltp * 0.0022)

    if side == "BUY":
        sl = round(min(pivot_low, sup_lvl) * (1.0 - cfg["sl_pad"]), 2)
        risk = max(ltp - sl, candle_rng)
        t1 = round(ltp + risk * cfg["t1_mult"], 2)
        t2 = round(ltp + risk * cfg["t2_mult"], 2)
    else:
        sl = round(max(pivot_high, res_lvl) * (1.0 + cfg["sl_pad"]), 2)
        risk = max(sl - ltp, candle_rng)
        t1 = round(ltp - risk * cfg["t1_mult"], 2)
        t2 = round(ltp - risk * cfg["t2_mult"], 2)

    opt_tag = ""
    if is_index:
        atm = int(round(ltp / step) * step)
        opt_tag = f"{atm} CE" if side == "BUY" else f"{atm} PE"

    now_ist = get_ist_now()
    return {
        "uid": f"{symbol}_{tf_label}_{side}_{now_ist.strftime('%Y%m%d_%H%M')}",
        "tkey": f"{symbol}_{tf_label}",
        "symbol": symbol,
        "name": display_name,
        "is_index": is_index,
        "opt_tag": opt_tag,
        "tf": tf_label,
        "side": side,
        "reason": reason,
        "entry": round(ltp, 2),
        "ltp": round(ltp, 2),
        "t1": t1,
        "t2": t2,
        "sl": sl,
        "sup": round(sup_lvl, 2),
        "res": round(res_lvl, 2),
        "horizon": cfg["horizon"],
        "status": "LIVE",
        "hit_price": None,
        "time_str": now_ist.strftime("%a %H:%M"),
        "sort_ts": now_ist.timestamp(),
    }


# ==========================================
# FAST NON-BLOCKING SCANNER (INDICES + BATCHED 12 STOCKS/CYCLE)
# ==========================================
def run_fast_scan_cycle(vault):
    tasks = []

    # 1. Always scan all 3 indices across 5 TFs (15 fast cached calls)
    for idx in FNO_ASSETS:
        for tf_label, interval, rng in TIMEFRAMES:
            tasks.append((idx["yf"], idx["name"], tf_label, interval, rng, True, idx["step"]))

    # 2. Scan 12 stocks per cycle in rotation (full 50 stocks complete in 4 fast cycles without freezing startup!)
    offset = vault.get("scan_offset", 0)
    batch_stocks = NIFTY_50_STOCKS[offset: offset + 12]
    vault["scan_offset"] = 0 if (offset + 12) >= len(NIFTY_50_STOCKS) else (offset + 12)

    for stk in batch_stocks:
        clean_name = stk.replace(".NS", "")
        for tf_label, interval, rng in TIMEFRAMES:
            tasks.append((stk, clean_name, tf_label, interval, rng, False, 0))

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        fut_map = {
            ex.submit(fetch_yf_ohlc_cached, vault, sym, tf_l, intr, rng): (sym, name, tf_l, is_idx, step)
            for (sym, name, tf_l, intr, rng, is_idx, step) in tasks
        }
        for fut in concurrent.futures.as_completed(fut_map):
            sym, name, tf_l, is_idx, step = fut_map[fut]
            try:
                df = fut.result()
                if df is not None and not df.empty:
                    results[(sym, tf_l)] = (name, is_idx, step, df)
            except Exception:
                pass

    now_ist = get_ist_now()
    with vault["lock"]:
        # Update spot tickers
        for idx in FNO_ASSETS:
            item = results.get((idx["yf"], "1m")) or results.get((idx["yf"], "5m"))
            if item:
                df = item[3]
                ltp = float(df["Close"].iloc[-1])
                prev = float(df.attrs.get("prev_close", ltp))
                vault["last_spots"][idx["id"]] = (ltp, prev)

        # Update existing active trades (T1 / T2 / SL check)
        for tkey, tr in list(vault["active_tf_trades"].items()):
            item = results.get((tr["symbol"], "1m")) or results.get((tr["symbol"], tr["tf"]))
            if not item:
                continue
            cur_ltp = float(item[3]["Close"].iloc[-1])
            tr["ltp"] = round(cur_ltp, 2)

            if tr["status"] in ("LIVE", "T1 HIT"):
                if tr["side"] == "BUY":
                    if cur_ltp >= tr["t2"]:
                        tr["status"] = "T2 HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_t2", "type": "TARGET"}
                    elif cur_ltp >= tr["t1"] and tr["status"] == "LIVE":
                        tr["status"] = "T1 HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_t1", "type": "TARGET"}
                    elif cur_ltp <= tr["sl"] and tr["status"] == "LIVE":
                        tr["status"] = "SL HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_sl", "type": "SL"}
                else:
                    if cur_ltp <= tr["t2"]:
                        tr["status"] = "T2 HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_t2", "type": "TARGET"}
                    elif cur_ltp <= tr["t1"] and tr["status"] == "LIVE":
                        tr["status"] = "T1 HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_t1", "type": "TARGET"}
                    elif cur_ltp >= tr["sl"] and tr["status"] == "LIVE":
                        tr["status"] = "SL HIT"
                        tr["hit_price"] = round(cur_ltp, 2)
                        vault["fx_event"] = {"id": f"fx_{tr['uid']}_sl", "type": "SL"}

        # Evaluate new setups
        btst_tmp = []
        hl_tmp = []
        for (sym, tf_l), (name, is_idx, step, df) in results.items():
            # Check 52W / ATH-ATL on 1D
            if tf_l == "1D":
                ltp = float(df["Close"].iloc[-1])
                h52 = float(df.attrs.get("52w_high", df["High"].max()))
                l52 = float(df.attrs.get("52w_low", df["Low"].min()))
                if ltp >= h52 * 0.992:
                    hl_tmp.append({"name": name, "ltp": round(ltp, 2), "tag": "52W / ATH HIGH", "color": "#10b981"})
                elif ltp <= l52 * 1.008:
                    hl_tmp.append({"name": name, "ltp": round(ltp, 2), "tag": "52W / ATL LOW", "color": "#f87171"})

            sig = evaluate_pure_ha_signal(symbol=sym, display_name=name, tf_label=tf_l, df=df, is_index=is_idx, step=step)
            if not sig:
                continue

            if tf_l == "1D":
                btst_tmp.append(sig)

            tkey = sig["tkey"]
            cur_tr = vault["active_tf_trades"].get(tkey)
            if not cur_tr or cur_tr["status"] in ("T2 HIT", "SL HIT"):
                vault["active_tf_trades"][tkey] = sig
                vault["weekly_ledger"].insert(0, sig)
                vault["latest_alert"] = {
                    "id": sig["uid"],
                    "title": f"{sig['name']} ({sig['tf']}) — {sig['side']} {sig['opt_tag']}",
                    "body": f"Entry ₹{sig['entry']} | T1 ₹{sig['t1']} | T2 ₹{sig['t2']} | SL ₹{sig['sl']}",
                }

        if btst_tmp:
            vault["btst_list"] = btst_tmp[:15]
        if hl_tmp:
            existing_hl = {x["name"]: x for x in vault["high_low_list"]}
            for item in hl_tmp:
                existing_hl[item["name"]] = item
            vault["high_low_list"] = list(existing_hl.values())[:24]

        vault["weekly_ledger"] = vault["weekly_ledger"][:300]


# ==========================================
# RENDER CARDS HELPER
# ==========================================
def render_trade_card(tr):
    st_val = tr["status"]
    cls = "qp-card "
    if st_val in ("T1 HIT", "T2 HIT"):
        cls += "qp-green"
    elif st_val == "SL HIT":
        cls += "qp-red"
    else:
        cls += "qp-buy" if tr["side"] == "BUY" else "qp-sell"

    b_side = f'<span class="badge-buy">{tr["side"]} {tr.get("opt_tag", "")}</span>' if tr["side"] == "BUY" else f'<span class="badge-sell">{tr["side"]} {tr.get("opt_tag", "")}</span>'
    hit_txt = f' @ ₹{tr["hit_price"]}' if tr.get("hit_price") else ""

    html = (
        f'<div class="{cls}">'
        f'<div>'
        f'<div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap;">'
        f'<span style="font-size:15px;font-weight:900;color:#fff;">{tr["name"]}</span>'
        f'<span class="badge-tf">{tr["tf"]}</span>'
        f'{b_side}'
        f'<span class="badge-st">{st_val}{hit_txt}</span>'
        f'</div>'
        f'<div style="font-size:11px;color:#cbd5e1;margin-top:4px;">{tr["reason"]} • {tr["horizon"]} • {tr["time_str"]}</div>'
        f'</div>'
        f'<div class="qp-mono" style="display:flex;gap:14px;flex-wrap:wrap;font-size:12px;font-weight:800;">'
        f'<div><span style="color:#94a3b8;">ENTRY</span><br><span style="color:#fff;">₹{tr["entry"]}</span></div>'
        f'<div><span style="color:#94a3b8;">LTP</span><br><span style="color:#38bdf8;">₹{tr["ltp"]}</span></div>'
        f'<div><span style="color:#94a3b8;">T1</span><br><span style="color:#34d399;">₹{tr["t1"]}</span></div>'
        f'<div><span style="color:#94a3b8;">T2</span><br><span style="color:#10b981;">₹{tr["t2"]}</span></div>'
        f'<div><span style="color:#94a3b8;">SL</span><br><span style="color:#f87171;">₹{tr["sl"]}</span></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


# ==========================================
# MAIN LIVE FRAGMENT (4-SEC SMOOTH REFRESH)
# ==========================================
@st.fragment(run_every=4)
def live_terminal():
    vault, week_key, week_label = load_weekly_vault()
    run_fast_scan_cycle(vault)
    save_weekly_vault(vault)
    render_browser_vault_and_fx(vault, week_key)

    mkt_open, mkt_msg = is_indian_market_open()
    spots = vault["last_spots"]

    # TOP BAR
    idx_html = ""
    for idx in FNO_ASSETS:
        ltp, prev = spots.get(idx["id"], (0.0, 0.0))
        chg = ltp - prev
        pct = (chg / prev * 100.0) if prev else 0.0
        col = "#34d399" if chg >= 0 else "#f87171"
        idx_html += (
            f'<div class="qp-idx-box">'
            f'<span style="font-size:11px;font-weight:800;color:#94a3b8;">{idx["name"]}</span>'
            f'<span class="qp-mono" style="font-size:13px;font-weight:900;color:#fff;">{ltp:,.2f}</span>'
            f'<span class="qp-mono" style="font-size:11px;font-weight:800;color:{col};">{chg:+.2f} ({pct:+.2f}%)</span>'
            f'</div>'
        )

    st.markdown(
        f'<div class="qp-topbar">'
        f'<div><span class="live-dot"></span><span style="font-size:16px;font-weight:900;color:#38bdf8;">QUANTPULSE PRO</span> '
        f'<span style="font-size:11px;color:#94a3b8;font-weight:700;">• {mkt_msg} • {week_label}</span></div>'
        f'<div style="display:flex;gap:8px;flex-wrap:wrap;">{idx_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if "qp_tab" not in st.session_state:
        st.session_state["qp_tab"] = "INDICES"

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        if st.button("📊 INDICES (CE/PE)", type="primary" if st.session_state["qp_tab"] == "INDICES" else "secondary"):
            st.session_state["qp_tab"] = "INDICES"
    with c2:
        if st.button("📈 TOP 50 STOCKS", type="primary" if st.session_state["qp_tab"] == "STOCKS" else "secondary"):
            st.session_state["qp_tab"] = "STOCKS"
    with c3:
        if st.button("🌙 BTST SETUPS", type="primary" if st.session_state["qp_tab"] == "BTST" else "secondary"):
            st.session_state["qp_tab"] = "BTST"
    with c4:
        if st.button("🚀 52W / ATH-ATL", type="primary" if st.session_state["qp_tab"] == "HL" else "secondary"):
            st.session_state["qp_tab"] = "HL"
    with c5:
        if st.button(f"🗂️ 7-DAY LOG ({len(vault['weekly_ledger'])})", type="primary" if st.session_state["qp_tab"] == "LOG" else "secondary"):
            st.session_state["qp_tab"] = "LOG"

    tab = st.session_state["qp_tab"]
    active_list = list(vault["active_tf_trades"].values())

    if tab == "INDICES":
        idx_trades = [t for t in active_list if t["is_index"]]
        if not idx_trades:
            st.info("Scanning NIFTY 50, BANK NIFTY & SENSEX across 1m, 5m, 15m, 30m, 1D for Pure Heikin-Ashi setups...")
        for tr in sorted(idx_trades, key=lambda x: x["sort_ts"], reverse=True):
            render_trade_card(tr)

    elif tab == "STOCKS":
        stk_trades = [t for t in active_list if not t["is_index"]]
        if not stk_trades:
            st.info("Scanning Top 50 NSE Stocks in fast batches... Matching Heikin-Ashi setups will appear here.")
        for tr in sorted(stk_trades, key=lambda x: x["sort_ts"], reverse=True):
            render_trade_card(tr)

    elif tab == "BTST":
        if not vault["btst_list"]:
            st.info("Checking 1D Heikin-Ashi swing setups for BTST...")
        for tr in vault["btst_list"]:
            render_trade_card(tr)

    elif tab == "HL":
        if not vault["high_low_list"]:
            st.info("Scanning Top 50 Stocks for 52-Week & All-Time High/Low breakouts...")
        else:
            chips = "".join(
                f'<div class="hl-chip"><span>{x["name"]}</span><span class="qp-mono" style="color:{x["color"]};">₹{x["ltp"]} • {x["tag"]}</span></div>'
                for x in vault["high_low_list"]
            )
            st.markdown(f'<div class="hl-grid">{chips}</div>', unsafe_allow_html=True)

    elif tab == "LOG":
        if not vault["weekly_ledger"]:
            st.info("No trades logged yet in this Mon–Sun week.")
        for tr in vault["weekly_ledger"]:
            render_trade_card(tr)


live_terminal()
