import os
import json
import time
import base64
import threading
import concurrent.futures
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="QuantPulse Pro — Indices · NSE Stocks · CoinDCX Crypto",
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
    display: inline-block; padding: 1px 6px; border-radius: 4px;
    font-size: 10px; font-weight: 800; margin-right: 2px;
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
    grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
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
  .qp-crypto-tag {
    display: inline-block;
    background: rgba(245, 158, 11, 0.22);
    border: 1px solid rgba(245, 158, 11, 0.55);
    color: #fcd34d;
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
# INDICES + NSE STOCKS + COINDCX CRYPTO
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

BANKNIFTY_12_STOCKS = [
    "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS",
    "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS", "FEDERALBNK.NS", "AUBANK.NS",
    "CANBK.NS", "IDFCFIRSTB.NS"
]

SENSEX_30_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "BHARTIARTL.NS", "TCS.NS", "ICICIBANK.NS",
    "SBIN.NS", "INFY.NS", "BAJFINANCE.NS", "HINDUNILVR.NS", "ITC.NS",
    "LT.NS", "HCLTECH.NS", "SUNPHARMA.NS", "M&M.NS", "MARUTI.NS",
    "KOTAKBANK.NS", "AXISBANK.NS", "ULTRACEMCO.NS", "NTPC.NS", "TITAN.NS",
    "BAJAJFINSV.NS", "ADANIPORTS.NS", "POWERGRID.NS", "TATAMOTORS.NS", "NESTLEIND.NS",
    "ASIANPAINT.NS", "TATASTEEL.NS", "TECHM.NS", "INDUSINDBK.NS", "JSWSTEEL.NS"
]

TOP_SCAN_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "TCS.NS",
    "INFY.NS", "BHARTIARTL.NS", "BAJFINANCE.NS", "LT.NS", "AXISBANK.NS",
    "KOTAKBANK.NS", "TATAMOTORS.NS", "M&M.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "TITAN.NS", "ADANIENT.NS", "ADANIPORTS.NS", "TATASTEEL.NS", "JSWSTEEL.NS",
    "HINDALCO.NS", "BEL.NS", "NTPC.NS", "POWERGRID.NS", "TRENT.NS",
    "BAJAJ-AUTO.NS", "TECHM.NS", "HCLTECH.NS", "WIPRO.NS", "INDUSINDBK.NS"
]

ALL_BACKEND_STOCKS = sorted(list(set(NIFTY_50_STOCKS + BANKNIFTY_12_STOCKS + SENSEX_30_STOCKS + TOP_SCAN_STOCKS)))

FNO_ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "groww": "nifty", "step": 50, "stocks": NIFTY_50_STOCKS},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "groww": "nifty-bank", "step": 100, "stocks": BANKNIFTY_12_STOCKS},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "groww": "sp-bse-sensex", "step": 100, "stocks": SENSEX_30_STOCKS},
]

CRYPTO_ASSETS = [
    {"id": "BTC",  "name": "BITCOIN (BTC)",   "cdx": "BTCINR",  "yf": "BTC-INR"},
    {"id": "ETH",  "name": "ETHEREUM (ETH)",  "cdx": "ETHINR",  "yf": "ETH-INR"},
    {"id": "SOL",  "name": "SOLANA (SOL)",    "cdx": "SOLINR",  "yf": "SOL-INR"},
    {"id": "XRP",  "name": "RIPPLE (XRP)",    "cdx": "XRPINR",  "yf": "XRP-INR"},
    {"id": "DOGE", "name": "DOGECOIN (DOGE)", "cdx": "DOGEINR", "yf": "DOGE-INR"},
    {"id": "BNB",  "name": "BNB (BNB)",       "cdx": "BNBINR",  "yf": "BNB-INR"},
]

TIMEFRAMES = [
    ("1m", "1m", "1d"),
    ("5m", "5m", "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D", "1d", "6mo"),
]

TF_RISK_PARAMS = {
    "1m":  {"t1": 1.10, "t2": 1.85, "sl": 1.00},
    "5m":  {"t1": 1.25, "t2": 2.15, "sl": 1.15},
    "15m": {"t1": 1.45, "t2": 2.50, "sl": 1.25},
    "30m": {"t1": 1.70, "t2": 2.90, "sl": 1.40},
    "1D":  {"t1": 2.00, "t2": 3.40, "sl": 1.60},
}


def get_ist_now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def is_indian_market_open():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False, "NSE Closed (Crypto 24/7 LIVE)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "NSE + CRYPTO LIVE"
    elif mins < 555:
        return False, "NSE Pre-Open (Crypto 24/7 LIVE)"
    return False, "NSE Closed (Crypto 24/7 LIVE)"


def is_prime_entry_window():
    now = get_ist_now()
    if now.weekday() >= 5:
        return False
    mins = now.hour * 60 + now.minute
    return 570 <= mins <= 915


# ==========================================
# CRASH-PROOF & RESTART-PROOF 24-HOUR STORAGE
# ==========================================
@st.cache_resource
def get_global_vault():
    return {
        "lock": threading.Lock(),
        "date": "",
        "active_tf_trades": {},
        "outer_status": {},
        "daily_ledger": [],
        "feed_lock": {},
        "last_spots": {},
        "last_save_hash": "",
        "latest_alert": None,
    }


def _vault_filepath(date_str):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/trades_v7_{date_str}.json"


def merge_vault_records(vault, external_data):
    if not external_data or not isinstance(external_data, dict):
        return False
    changed = False
    ext_ledger = external_data.get("daily_ledger", [])
    ext_active = external_data.get("active_tf_trades", {})
    ext_outer = external_data.get("outer_status", {})

    existing_map = {item["uid"]: item for item in vault["daily_ledger"] if "uid" in item}
    status_rank = {"LIVE": 1, "T1 HIT": 2, "T2 HIT": 3, "SL HIT": 4}

    for item in ext_ledger:
        uid = item.get("uid")
        if not uid:
            continue
        if uid not in existing_map:
            vault["daily_ledger"].append(item)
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

    for aid, st_obj in ext_outer.items():
        if aid not in vault["outer_status"]:
            vault["outer_status"][aid] = st_obj
            changed = True

    vault["daily_ledger"].sort(key=lambda x: x.get("uid", ""), reverse=True)
    return changed


def load_daily_vault():
    vault = get_global_vault()
    today_str = get_ist_now().strftime("%Y-%m-%d")

    with vault["lock"]:
        if vault["date"] != today_str:
            vault["date"] = today_str
            vault["active_tf_trades"] = {}
            vault["outer_status"] = {}
            vault["daily_ledger"] = []
            vault["feed_lock"] = {}
            vault["last_spots"] = {}

            fpath = _vault_filepath(today_str)
            if os.path.exists(fpath):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        merge_vault_records(vault, json.load(f))
                except Exception:
                    pass

        qp_b64 = st.query_params.get("v_sync", "")
        if qp_b64:
            try:
                decoded = json.loads(base64.urlsafe_b64decode(qp_b64.encode("utf-8")).decode("utf-8"))
                if decoded.get("date") == today_str:
                    merge_vault_records(vault, decoded)
            except Exception:
                pass

    return vault, today_str


def save_daily_vault(vault):
    today_str = vault["date"]
    if not today_str:
        return
    fpath = _vault_filepath(today_str)
    tmp_path = f"{fpath}.tmp"
    with vault["lock"]:
        payload = {
            "date": today_str,
            "active_tf_trades": vault["active_tf_trades"],
            "outer_status": vault["outer_status"],
            "daily_ledger": vault["daily_ledger"],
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


def render_browser_vault_and_notifier(vault, today_str):
    """Inbuilt 24h localStorage Sync + Instant Push Notification + Chime Beep (No external setup needed)."""
    with vault["lock"]:
        payload = {
            "date": today_str,
            "active_tf_trades": vault["active_tf_trades"],
            "outer_status": vault["outer_status"],
            "daily_ledger": vault["daily_ledger"],
        }
        alert_obj = vault.get("latest_alert")

    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    server_count = len(payload["daily_ledger"])
    alert_id = alert_obj["id"] if alert_obj else ""
    alert_title = alert_obj["title"].replace('"', "'") if alert_obj else ""
    alert_body = alert_obj["body"].replace('"', "'") if alert_obj else ""

    components.html(f"""
    <script>
      (function() {{
        const KEY = "qp_vault_v7_{today_str}";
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
              if ((sObj.daily_ledger || []).length >= (lObj.daily_ledger || []).length) {{
                localStorage.setItem(KEY, serverB64);
              }} else if (!window.parent.location.search.includes("v_sync=")) {{
                const url = new URL(window.parent.location.href);
                url.searchParams.set("v_sync", savedB64);
                window.parent.history.replaceState(null, "", url.toString());
                window.parent.location.reload();
              }}
            }} catch(e) {{
              localStorage.setItem(KEY, serverB64);
            }}
          }}
        }} else if (savedB64 && !window.parent.location.search.includes("v_sync=")) {{
          const url = new URL(window.parent.location.href);
          url.searchParams.set("v_sync", savedB64);
          window.parent.history.replaceState(null, "", url.toString());
          window.parent.location.reload();
        }}

        // Auto-request browser notification permission on first load
        try {{
          if ("Notification" in window && Notification.permission === "default") {{
            Notification.requestPermission();
          }}
        }} catch(e) {{}}

        // Fire Instant Phone/Desktop Notification + Sound Beep on New Trade or Target/SL Hit
        const alertId = "{alert_id}";
        if (alertId && localStorage.getItem("qp_last_notified") !== alertId) {{
          localStorage.setItem("qp_last_notified", alertId);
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


def http_json(url, headers=None, timeout=2.0):
    default_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
        "Accept": "application/json,text/plain,*/*",
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
    }
    if headers:
        default_headers.update(headers)
    req = urllib.request.Request(url, headers=default_headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ==========================================
# LIVE SPOT ENGINES: NSE/BSE + COINDCX INR
# ==========================================
def fetch_coindcx_inr_prices():
    try:
        data = http_json(f"https://api.coindcx.com/exchange/ticker?_={int(time.time() * 1000)}", timeout=2.0)
        wanted = {c["cdx"]: c["id"] for c in CRYPTO_ASSETS}
        out = {}
        for row in data:
            mkt = row.get("market")
            if mkt in wanted:
                cid = wanted[mkt]
                ltp = float(row.get("last_price") or 0)
                chg_pct = float(row.get("change_24_hour") or 0)
                if ltp > 0:
                    prev = ltp / (1.0 + chg_pct / 100.0) if (1.0 + chg_pct / 100.0) != 0 else ltp
                    out[cid] = (ltp, prev)
        return out
    except Exception:
        return {}


def fetch_nse_direct_ltp():
    try:
        data = http_json(
            f"https://www.nseindia.com/api/allIndices?_={int(time.time() * 1000)}",
            headers={"Referer": "https://www.nseindia.com/market-data/live-equity-market"},
            timeout=1.8,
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
            timeout=1.8,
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


def fetch_groww_instant_spot(groww_slug):
    try:
        ts = int(time.time() * 1000)
        url = f"https://groww.in/v1/api/stocks_data/v1/accord_points/exchange/NSE/segment/CASH/latest_indices_ohlc/{groww_slug}?_={ts}"
        data = http_json(url, timeout=1.8)
        ltp = float(data.get("ltp") or data.get("close") or 0)
        prev = float(data.get("close") or ltp)
        return ltp, prev
    except Exception:
        return 0.0, 0.0


def fetch_yahoo_instant_spot(yf_symbol):
    try:
        ts = int(time.time() * 1000)
        url = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yf_symbol)}?interval=1m&range=1d&_={ts}"
        res = http_json(url, timeout=2.0)["chart"]["result"][0]["meta"]
        spot = float(res.get("regularMarketPrice") or 0)
        prev = float(res.get("chartPreviousClose") or res.get("previousClose") or spot)
        mkt_t = int(res.get("regularMarketTime") or 0)
        return spot, prev, mkt_t
    except Exception:
        return 0.0, 0.0, 0


def get_synchronized_spots(vault):
    sync_ts = get_ist_now().strftime("%I:%M:%S %p")
    spots = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        f_nse = ex.submit(fetch_nse_direct_ltp)
        f_bse = ex.submit(fetch_bse_sensex_ltp)
        f_cdx = ex.submit(fetch_coindcx_inr_prices)
        f_groww = {a["id"]: ex.submit(fetch_groww_instant_spot, a["groww"]) for a in FNO_ASSETS}
        f_yf = {a["id"]: ex.submit(fetch_yahoo_instant_spot, a["yf"]) for a in FNO_ASSETS}

        nse_res = f_nse.result()
        bse_ltp, bse_prev = f_bse.result()
        cdx_prices = f_cdx.result()

        for a in FNO_ASSETS:
            aid = a["id"]
            g_spot, g_prev = f_groww[aid].result()
            yf_spot, yf_prev, yf_mkt_t = f_yf[aid].result()

            candidates = {}
            if aid in nse_res and nse_res[aid][0] > 0:
                candidates["EXCHANGE"] = (nse_res[aid][0], nse_res[aid][1], 9999999999)
            if aid == "SENSEX" and bse_ltp > 0:
                candidates["EXCHANGE"] = (bse_ltp, bse_prev, 9999999999)
            if g_spot > 0:
                candidates["GROWW"] = (g_spot, yf_prev if yf_prev > 0 else g_prev, int(time.time()))
            if yf_spot > 0:
                candidates["YAHOO"] = (yf_spot, yf_prev, yf_mkt_t)

            locked_src = vault["feed_lock"].get(aid)
            chosen = None
            for src_key in ("EXCHANGE", "GROWW", "YAHOO"):
                if src_key in candidates:
                    if locked_src is None or src_key == locked_src or src_key == "EXCHANGE":
                        chosen = (src_key, candidates[src_key])
                        vault["feed_lock"][aid] = src_key
                        break
            if chosen is None and candidates:
                first_k = next(iter(candidates))
                chosen = (first_k, candidates[first_k])
                vault["feed_lock"][aid] = first_k

            if chosen:
                src_key, (sp, pr, mkt_t) = chosen
                prev_entry = vault["last_spots"].get(aid)
                if prev_entry and src_key == "YAHOO" and mkt_t < prev_entry[4]:
                    sp, pr = prev_entry[0], prev_entry[1]
                entry = (sp, pr, "LIVE SYNC", sync_ts, mkt_t)
                vault["last_spots"][aid] = entry
                spots[aid] = (sp, pr, "LIVE SYNC", sync_ts)
            elif aid in vault["last_spots"]:
                sp, pr, _, _, _ = vault["last_spots"][aid]
                spots[aid] = (sp, pr, "LIVE SYNC", sync_ts)

    return spots, cdx_prices, sync_ts


# ==========================================
# BACKGROUND CANDLES & INDICATORS (TTL 10s)
# ==========================================
@st.cache_data(ttl=10, show_spinner=False)
def fetch_candles_cached(yf_symbol, interval, rng):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yf_symbol)}?interval={interval}&range={rng}"
        res = http_json(url, timeout=3.0)["chart"]["result"][0]
        meta = res["meta"]
        q = res["indicators"]["quote"][0]
        candles = []
        for o, h, l, c, v in zip(q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", []), q.get("volume", [])):
            if None not in (o, h, l, c):
                candles.append({"o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 100)})
        spot = float(meta.get("regularMarketPrice") or (candles[-1]["c"] if candles else 0))
        prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or spot)
        return spot, prev, candles[-105:]
    except Exception:
        return 0.0, 0.0, []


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
        return 20.0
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


def analyze_tf_strict(candles):
    """All-Criteria Confluence Check (EMA 9/21/50/100 + VWAP + Fibonacci + S&R + ADX + RSI + Volume)."""
    if len(candles) < 25:
        return None
    closes = [c["c"] for c in candles]
    last = candles[-1]
    prev_c = candles[-2]

    e9 = calc_ema(closes, 9)[-1]
    e21 = calc_ema(closes, 21)[-1]
    e50 = calc_ema(closes, 50)[-1]
    e100 = calc_ema(closes, min(100, len(closes)))[-1]
    rsi = calc_rsi(closes, 14)
    atr = calc_atr(candles, 14)
    adx = calc_adx(candles, 14)

    pv = sum(((c["h"] + c["l"] + c["c"]) / 3) * c["v"] for c in candles[-30:])
    vv = sum(c["v"] for c in candles[-30:])
    vwap = pv / vv if vv > 0 else last["c"]

    lb = candles[-50:]
    sh, sl = max(c["h"] for c in lb), min(c["l"] for c in lb)
    rng = max(atr * 0.6, sh - sl)
    fib618 = sl + rng * 0.618
    fib382 = sl + rng * 0.382

    res_lvl = max(c["h"] for c in candles[-20:-1])
    sup_lvl = min(c["l"] for c in candles[-20:-1])

    avg_vol = sum(c["v"] for c in candles[-15:-1]) / 14.0
    vol_ok = True if avg_vol <= 0 else (last["v"] >= avg_vol * 0.95)

    bull_candle = last["c"] > last["o"] and last["c"] > prev_c["c"]
    bear_candle = last["c"] < last["o"] and last["c"] < prev_c["c"]

    bull_all_match = (
        last["c"] > e9 > e21 > e50 >= e100 * 0.998
        and last["c"] > vwap
        and last["c"] > fib618
        and last["c"] >= res_lvl - atr * 0.15
        and 54.0 <= rsi <= 74.0
        and adx >= 20.0
        and bull_candle
        and vol_ok
    )

    bear_all_match = (
        last["c"] < e9 < e21 < e50 <= e100 * 1.002
        and last["c"] < vwap
        and last["c"] < fib382
        and last["c"] <= sup_lvl + atr * 0.15
        and 26.0 <= rsi <= 46.0
        and adx >= 20.0
        and bear_candle
        and vol_ok
    )

    bias = "BULL" if bull_all_match else ("BEAR" if bear_all_match else "NEUT")
    return {"bias": bias, "atr": atr, "price": last["c"]}


@st.cache_data(ttl=10, show_spinner=False)
def scan_all_constituent_stocks_cached():
    def _scan_one(sym):
        _, _, c5 = fetch_candles_cached(sym, "5m", "5d")
        if len(c5) < 25:
            return sym, "NEUT", 0.0
        closes = [x["c"] for x in c5]
        e9 = calc_ema(closes, 9)[-1]
        e21 = calc_ema(closes, 21)[-1]
        e50 = calc_ema(closes, 50)[-1]
        rsi = calc_rsi(closes, 14)
        ltp = closes[-1]
        if ltp > e9 > e21 > e50 and rsi >= 54:
            return sym, "BULL", ltp
        if ltp < e9 < e21 < e50 and rsi <= 46:
            return sym, "BEAR", ltp
        return sym, "NEUT", ltp

    results = {}
    prices = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for sym, st_bias, ltp in ex.map(_scan_one, ALL_BACKEND_STOCKS):
            results[sym] = st_bias
            if ltp > 0:
                prices[sym] = ltp
    return results, prices


@st.cache_data(ttl=10, show_spinner=False)
def scan_all_markets_cached():
    stock_map, stock_prices = scan_all_constituent_stocks_cached()
    index_out = {}

    def _scan_asset(asset):
        aid = asset["id"]
        tf_res = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            futs = {lbl: ex.submit(fetch_candles_cached, asset["yf"], iv, rng) for lbl, iv, rng in TIMEFRAMES}
            for lbl, fut in futs.items():
                _, _, candles = fut.result()
                tf_res[lbl] = analyze_tf_strict(candles)

        bull_c = sum(1 for s in asset["stocks"] if stock_map.get(s) == "BULL")
        bear_c = sum(1 for s in asset["stocks"] if stock_map.get(s) == "BEAR")
        tot_s = len(asset["stocks"])

        bull_tfs = [lbl for lbl, _, _ in TIMEFRAMES if tf_res.get(lbl) and tf_res[lbl]["bias"] == "BULL"]
        bear_tfs = [lbl for lbl, _, _ in TIMEFRAMES if tf_res.get(lbl) and tf_res[lbl]["bias"] == "BEAR"]

        min_stocks = max(3, int(tot_s * 0.25))
        side = None
        aligned = []
        if len(bull_tfs) >= 2 and bull_c >= min_stocks and bull_c > bear_c:
            side = "BUY"
            aligned = bull_tfs
        elif len(bear_tfs) >= 2 and bear_c >= min_stocks and bear_c > bull_c:
            side = "SELL"
            aligned = bear_tfs

        ref = tf_res.get("5m") or tf_res.get("15m") or tf_res.get("1m")
        atr = ref["atr"] if ref else 35.0
        return aid, {
            "tf_res": tf_res,
            "bull_c": bull_c,
            "bear_c": bear_c,
            "tot_s": tot_s,
            "side": side,
            "aligned": aligned,
            "atr": atr,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for aid, data in ex.map(_scan_asset, FNO_ASSETS):
            index_out[aid] = data

    # Scan Top NSE Stocks
    candidate_stocks = [s for s in TOP_SCAN_STOCKS if stock_map.get(s) in ("BULL", "BEAR")]
    stock_setups = {}

    def _scan_stock_detail(sym):
        clean_name = sym.replace(".NS", "")
        tf_res = {}
        spot_p = stock_prices.get(sym, 0.0)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            futs = {lbl: ex.submit(fetch_candles_cached, sym, iv, rng) for lbl, iv, rng in TIMEFRAMES[1:]}
            for lbl, fut in futs.items():
                sp, _, candles = fut.result()
                if sp > 0:
                    spot_p = sp
                tf_res[lbl] = analyze_tf_strict(candles)

        bull_tfs = [lbl for lbl in ("5m", "15m", "30m", "1D") if tf_res.get(lbl) and tf_res[lbl]["bias"] == "BULL"]
        bear_tfs = [lbl for lbl in ("5m", "15m", "30m", "1D") if tf_res.get(lbl) and tf_res[lbl]["bias"] == "BEAR"]

        side = None
        aligned = []
        if len(bull_tfs) >= 2:
            side = "BUY"
            aligned = bull_tfs
        elif len(bear_tfs) >= 2:
            side = "SELL"
            aligned = bear_tfs

        ref = tf_res.get("5m") or tf_res.get("15m")
        atr = ref["atr"] if ref else max(1.5, spot_p * 0.005)
        return clean_name, {
            "symbol": clean_name,
            "price": spot_p,
            "tf_res": tf_res,
            "side": side,
            "aligned": aligned,
            "atr": atr,
        }

    if candidate_stocks:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for cname, sdata in ex.map(_scan_stock_detail, candidate_stocks):
                stock_setups[cname] = sdata

    # Scan 24/7 CoinDCX Crypto (Spot BUY Setups)
    crypto_setups = {}

    def _scan_crypto_detail(c_obj):
        cid = c_obj["id"]
        tf_res = {}
        spot_p = 0.0
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            futs = {lbl: ex.submit(fetch_candles_cached, c_obj["yf"], iv, rng) for lbl, iv, rng in TIMEFRAMES[1:]}
            for lbl, fut in futs.items():
                sp, _, candles = fut.result()
                if sp > 0:
                    spot_p = sp
                tf_res[lbl] = analyze_tf_strict(candles)

        bull_tfs = [lbl for lbl in ("5m", "15m", "30m", "1D") if tf_res.get(lbl) and tf_res[lbl]["bias"] == "BULL"]

        side = None
        aligned = []
        if len(bull_tfs) >= 2:
            side = "BUY"
            aligned = bull_tfs

        ref = tf_res.get("5m") or tf_res.get("15m")
        atr = ref["atr"] if ref else max(0.05, spot_p * 0.006)
        return cid, {
            "id": cid,
            "name": c_obj["name"],
            "price": spot_p,
            "tf_res": tf_res,
            "side": side,
            "aligned": aligned,
            "atr": atr,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for cid, cdata in ex.map(_scan_crypto_detail, CRYPTO_ASSETS):
            crypto_setups[cid] = cdata

    return index_out, stock_setups, stock_prices, crypto_setups


# ==========================================
# PRO TRADE ENGINE + INBUILT ALERT DISPATCHER
# ==========================================
def _trigger_notification(vault, event_type, tr):
    alert_id = f"{tr['uid']}_{event_type}"
    tf_lbl = tr.get("tf", "5m")
    cat = tr.get("category", "INDEX")
    if event_type == "NEW":
        title = f"🚀 NEW {cat} SETUP [{tf_lbl}]: {tr['title']}"
        body = f"Entry: ₹{tr['entry']:,.2f} | T1: ₹{tr['t1']:,.2f} | T2: ₹{tr['t2']:,.2f} | SL: ₹{tr['sl']:,.2f}"
    elif event_type in ("T1 HIT", "T2 HIT"):
        title = f"🟢 {event_type} [{tf_lbl}]: {tr['title']}"
        body = f"Hit @ ₹{tr['hit_price']:,.2f} ({tr['hit_time']}) | Entry was ₹{tr['entry']:,.2f}"
    else:
        title = f"🔴 SL HIT [{tf_lbl}]: {tr['title']}"
        body = f"SL Hit @ ₹{tr['hit_price']:,.2f} ({tr['hit_time']}) | Entry was ₹{tr['entry']:,.2f}"

    vault["latest_alert"] = {"id": alert_id, "title": title, "body": body}


def _process_single_trade_hit(vault, cur, live_price, sync_ts):
    side = cur["side"]
    changed = False
    if side == "BUY":
        if cur["status"] == "LIVE" and live_price >= cur["t1"]:
            cur["status"] = "T1 HIT"
            cur["hit_time"] = sync_ts
            cur["hit_price"] = round(live_price, 2)
            cur["sl"] = cur["entry"]
            cur["trailed"] = True
            _trigger_notification(vault, "T1 HIT", cur)
            changed = True
        if live_price >= cur["t2"]:
            cur["status"] = "T2 HIT"
            cur["hit_time"] = sync_ts
            cur["hit_price"] = round(live_price, 2)
            _trigger_notification(vault, "T2 HIT", cur)
            changed = True
        elif live_price <= cur["sl"]:
            if cur["status"] == "T1 HIT":
                cur["status"] = "T1 HIT"
            else:
                cur["status"] = "SL HIT"
                cur["hit_time"] = sync_ts
                cur["hit_price"] = round(live_price, 2)
                _trigger_notification(vault, "SL HIT", cur)
            changed = True
    else:
        if cur["status"] == "LIVE" and live_price <= cur["t1"]:
            cur["status"] = "T1 HIT"
            cur["hit_time"] = sync_ts
            cur["hit_price"] = round(live_price, 2)
            cur["sl"] = cur["entry"]
            cur["trailed"] = True
            _trigger_notification(vault, "T1 HIT", cur)
            changed = True
        if live_price <= cur["t2"]:
            cur["status"] = "T2 HIT"
            cur["hit_time"] = sync_ts
            cur["hit_price"] = round(live_price, 2)
            _trigger_notification(vault, "T2 HIT", cur)
            changed = True
        elif live_price >= cur["sl"]:
            if cur["status"] == "T1 HIT":
                cur["status"] = "T1 HIT"
            else:
                cur["status"] = "SL HIT"
                cur["hit_time"] = sync_ts
                cur["hit_price"] = round(live_price, 2)
                _trigger_notification(vault, "SL HIT", cur)
            changed = True
    return changed


def evaluate_all_trades(vault, spots, index_setups, stock_setups, stock_prices, crypto_setups, cdx_prices, sync_ts):
    dirty = False
    prime_window = is_prime_entry_window()

    with vault["lock"]:
        # A. F&O Indices (BUY & SELL)
        for asset in FNO_ASSETS:
            aid = asset["id"]
            if aid not in spots:
                continue
            spot = spots[aid][0]
            setup = index_setups.get(aid, {})
            tf_res = setup.get("tf_res", {})
            bull_c = setup.get("bull_c", 0)
            bear_c = setup.get("bear_c", 0)
            tot_s = setup.get("tot_s", 1)
            min_stocks = max(3, int(tot_s * 0.25))
            aligned_tfs = setup.get("aligned", [])
            master_side = setup.get("side")

            for lbl, _, _ in TIMEFRAMES:
                tkey = f"IDX_{aid}_{lbl}"
                cur = vault["active_tf_trades"].get(tkey)

                if cur and cur["status"] in ("LIVE", "T1 HIT"):
                    if _process_single_trade_hit(vault, cur, spot, sync_ts):
                        vault["outer_status"][aid] = cur
                        dirty = True

                can_open = (cur is None) or (cur["status"] in ("T2 HIT", "SL HIT"))
                tf_info = tf_res.get(lbl) or {}
                tf_bias = tf_info.get("bias", "NEUT")

                tf_side = None
                if prime_window:
                    if master_side == "BUY" and tf_bias == "BULL" and lbl in aligned_tfs and bull_c >= min_stocks and bull_c > bear_c:
                        tf_side = "BUY"
                    elif master_side == "SELL" and tf_bias == "BEAR" and lbl in aligned_tfs and bear_c >= min_stocks and bear_c > bull_c:
                        tf_side = "SELL"

                if can_open and tf_side in ("BUY", "SELL"):
                    raw_atr = tf_info.get("atr") or setup.get("atr", 30.0)
                    atr = max(raw_atr, asset["step"] * 0.30)
                    mult = TF_RISK_PARAMS.get(lbl, {"t1": 1.25, "t2": 2.15, "sl": 1.15})
                    strike = int(round(spot / asset["step"]) * asset["step"])
                    title_txt = f"BUY {aid} {strike} {'CE' if tf_side == 'BUY' else 'PE'}"

                    if tf_side == "BUY":
                        t1 = round(spot + atr * mult["t1"], 2)
                        t2 = round(spot + atr * mult["t2"], 2)
                        sl = round(spot - atr * mult["sl"], 2)
                    else:
                        t1 = round(spot - atr * mult["t1"], 2)
                        t2 = round(spot - atr * mult["t2"], 2)
                        sl = round(spot + atr * mult["sl"], 2)

                    uid = f"{int(time.time() * 1000)}_IDX_{aid}_{lbl}"
                    new_tr = {
                        "uid": uid,
                        "category": "INDEX",
                        "aid": aid,
                        "name": asset["name"],
                        "tf": lbl,
                        "side": tf_side,
                        "title": title_txt,
                        "entry": round(spot, 2),
                        "t1": t1,
                        "t2": t2,
                        "sl": sl,
                        "trailed": False,
                        "entry_time": sync_ts,
                        "status": "LIVE",
                        "hit_time": "",
                        "hit_price": 0.0,
                    }
                    vault["active_tf_trades"][tkey] = new_tr
                    vault["daily_ledger"].insert(0, new_tr)
                    _trigger_notification(vault, "NEW", new_tr)
                    dirty = True

        # B. NSE Stocks (BUY & SELL)
        for tkey, cur in list(vault["active_tf_trades"].items()):
            if cur.get("category") == "STOCK" and cur["status"] in ("LIVE", "T1 HIT"):
                sym_ns = f"{cur['aid']}.NS"
                st_price = stock_prices.get(sym_ns, 0.0)
                if st_price > 0 and _process_single_trade_hit(vault, cur, st_price, sync_ts):
                    dirty = True

        for cname, sdata in stock_setups.items():
            st_price = sdata.get("price", 0.0)
            if st_price <= 0:
                continue
            master_side = sdata.get("side")
            aligned_tfs = sdata.get("aligned", [])
            tf_res = sdata.get("tf_res", {})

            for lbl in ("5m", "15m", "30m", "1D"):
                tkey = f"STK_{cname}_{lbl}"
                cur = vault["active_tf_trades"].get(tkey)
                can_open = (cur is None) or (cur["status"] in ("T2 HIT", "SL HIT"))
                tf_info = tf_res.get(lbl) or {}
                tf_bias = tf_info.get("bias", "NEUT")

                tf_side = None
                if prime_window:
                    if master_side == "BUY" and tf_bias == "BULL" and lbl in aligned_tfs:
                        tf_side = "BUY"
                    elif master_side == "SELL" and tf_bias == "BEAR" and lbl in aligned_tfs:
                        tf_side = "SELL"

                if can_open and tf_side in ("BUY", "SELL"):
                    raw_atr = tf_info.get("atr") or sdata.get("atr", max(1.5, st_price * 0.005))
                    atr = max(raw_atr, st_price * 0.0025)
                    mult = TF_RISK_PARAMS.get(lbl, {"t1": 1.25, "t2": 2.15, "sl": 1.15})
                    title_txt = f"{tf_side} {cname} (NSE EQ)"

                    if tf_side == "BUY":
                        t1 = round(st_price + atr * mult["t1"], 2)
                        t2 = round(st_price + atr * mult["t2"], 2)
                        sl = round(st_price - atr * mult["sl"], 2)
                    else:
                        t1 = round(st_price - atr * mult["t1"], 2)
                        t2 = round(st_price - atr * mult["t2"], 2)
                        sl = round(st_price + atr * mult["sl"], 2)

                    uid = f"{int(time.time() * 1000)}_STK_{cname}_{lbl}"
                    new_tr = {
                        "uid": uid,
                        "category": "STOCK",
                        "aid": cname,
                        "name": cname,
                        "tf": lbl,
                        "side": tf_side,
                        "title": title_txt,
                        "entry": round(st_price, 2),
                        "t1": t1,
                        "t2": t2,
                        "sl": sl,
                        "trailed": False,
                        "entry_time": sync_ts,
                        "status": "LIVE",
                        "hit_time": "",
                        "hit_price": 0.0,
                    }
                    vault["active_tf_trades"][tkey] = new_tr
                    vault["daily_ledger"].insert(0, new_tr)
                    _trigger_notification(vault, "NEW", new_tr)
                    dirty = True

        # C. 24/7 CoinDCX Crypto (Spot BUY Setups)
        for tkey, cur in list(vault["active_tf_trades"].items()):
            if cur.get("category") == "CRYPTO" and cur["status"] in ("LIVE", "T1 HIT"):
                cid = cur["aid"]
                c_price = cdx_prices.get(cid, (0.0, 0.0))[0]
                if c_price <= 0:
                    c_price = crypto_setups.get(cid, {}).get("price", 0.0)
                if c_price > 0 and _process_single_trade_hit(vault, cur, c_price, sync_ts):
                    dirty = True

        for cid, cdata in crypto_setups.items():
            c_price = cdx_prices.get(cid, (0.0, 0.0))[0] or cdata.get("price", 0.0)
            if c_price <= 0:
                continue
            master_side = cdata.get("side")
            aligned_tfs = cdata.get("aligned", [])
            tf_res = cdata.get("tf_res", {})

            for lbl in ("5m", "15m", "30m", "1D"):
                tkey = f"CRY_{cid}_{lbl}"
                cur = vault["active_tf_trades"].get(tkey)
                can_open = (cur is None) or (cur["status"] in ("T2 HIT", "SL HIT"))
                tf_info = tf_res.get(lbl) or {}
                tf_bias = tf_info.get("bias", "NEUT")

                if can_open and master_side == "BUY" and tf_bias == "BULL" and lbl in aligned_tfs:
                    raw_atr = tf_info.get("atr") or cdata.get("atr", max(0.05, c_price * 0.006))
                    atr = max(raw_atr, c_price * 0.003)
                    mult = TF_RISK_PARAMS.get(lbl, {"t1": 1.25, "t2": 2.15, "sl": 1.15})
                    title_txt = f"BUY {cid}/INR (CoinDCX)"

                    t1 = round(c_price + atr * mult["t1"], 2)
                    t2 = round(c_price + atr * mult["t2"], 2)
                    sl = round(c_price - atr * mult["sl"], 2)

                    uid = f"{int(time.time() * 1000)}_CRY_{cid}_{lbl}"
                    new_tr = {
                        "uid": uid,
                        "category": "CRYPTO",
                        "aid": cid,
                        "name": cdata["name"],
                        "tf": lbl,
                        "side": "BUY",
                        "title": title_txt,
                        "entry": round(c_price, 2),
                        "t1": t1,
                        "t2": t2,
                        "sl": sl,
                        "trailed": False,
                        "entry_time": sync_ts,
                        "status": "LIVE",
                        "hit_time": "",
                        "hit_price": 0.0,
                    }
                    vault["active_tf_trades"][tkey] = new_tr
                    vault["daily_ledger"].insert(0, new_tr)
                    _trigger_notification(vault, "NEW", new_tr)
                    dirty = True

    if dirty:
        save_daily_vault(vault)


# ==========================================
# MAIN APP RENDERER
# ==========================================
if "log_filter" not in st.session_state:
    st.session_state.log_filter = "ALL"


@st.fragment(run_every=2)
def render_live_dashboard():
    vault, today_str = load_daily_vault()
    mkt_open, mkt_msg = is_indian_market_open()
    spots, cdx_prices, sync_ts = get_synchronized_spots(vault)
    index_setups, stock_setups, stock_prices, crypto_setups = scan_all_markets_cached()
    evaluate_all_trades(vault, spots, index_setups, stock_setups, stock_prices, crypto_setups, cdx_prices, sync_ts)

    render_browser_vault_and_notifier(vault, today_str)

    # Top Bar: Indices + CoinDCX BTC/ETH/SOL Live Strip
    idx_parts = []
    for a in FNO_ASSETS:
        aid = a["id"]
        sp, pr, _, _ = spots.get(aid, (0.0, 0.0, "", sync_ts))
        diff = sp - pr
        pct = (diff / pr * 100) if pr > 0 else 0.0
        col = "#10b981" if diff >= 0 else "#f43f5e"
        sign = "+" if diff >= 0 else ""
        idx_parts.append(
            f'<div class="qp-idx-box">'
            f'<span style="font-weight:800;font-size:12px;color:#94a3b8;">{a["name"]}</span>'
            f'<span class="qp-mono" style="font-weight:900;font-size:13px;color:#f8fafc;">₹{sp:,.2f}</span>'
            f'<span class="qp-mono" style="font-size:11px;font-weight:700;color:{col};">({sign}{pct:.2f}%)</span>'
            f'</div>'
        )
    for cid in ("BTC", "ETH", "SOL"):
        if cid in cdx_prices:
            csp, cpr = cdx_prices[cid]
            cdiff = csp - cpr
            cpct = (cdiff / cpr * 100) if cpr > 0 else 0.0
            ccol = "#10b981" if cdiff >= 0 else "#f43f5e"
            csign = "+" if cdiff >= 0 else ""
            idx_parts.append(
                f'<div class="qp-idx-box" style="border-color:rgba(245,158,11,0.4);">'
                f'<span style="font-weight:800;font-size:12px;color:#fcd34d;">{cid}</span>'
                f'<span class="qp-mono" style="font-weight:900;font-size:13px;color:#f8fafc;">₹{csp:,.2f}</span>'
                f'<span class="qp-mono" style="font-size:11px;font-weight:700;color:{ccol};">({csign}{cpct:.2f}%)</span>'
                f'</div>'
            )

    idx_html = "".join(idx_parts)
    mkt_col = "#10b981" if mkt_open else "#f59e0b"

    topbar_html = (
        f'<div class="qp-topbar">'
        f'<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">'
        f'<span class="live-dot"></span>'
        f'<span style="font-weight:900;font-size:15px;letter-spacing:0.4px;color:#f8fafc;">QUANTPULSE PRO</span>'
        f'<span style="font-size:11px;font-weight:700;padding:2px 8px;border-radius:5px;background:#0f172a;border:1px solid #1e293b;color:{mkt_col};">{mkt_msg}</span>'
        f'<span style="font-size:10px;font-weight:800;padding:2px 7px;border-radius:5px;background:rgba(16,185,129,0.18);border:1px solid #10b981;color:#6ee7b7;">🔔 AUTO ALERTS ON</span>'
        f'</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:6px;">{idx_html}</div>'
        f'<div class="qp-mono" style="font-size:11px;color:#94a3b8;font-weight:700;">SYNC • {sync_ts} IST</div>'
        f'</div>'
    )
    st.markdown(topbar_html, unsafe_allow_html=True)

    # Top 3 Large Index Strips
    for a in FNO_ASSETS:
        aid = a["id"]
        sp, pr, _, _ = spots.get(aid, (0.0, 0.0, "", sync_ts))
        diff = sp - pr
        pct = (diff / pr * 100) if pr > 0 else 0.0
        col = "#10b981" if diff >= 0 else "#f43f5e"
        sign = "+" if diff >= 0 else ""
        st_data = index_setups.get(aid, {})
        tf_res = st_data.get("tf_res", {})

        pill_list = []
        for lbl, _, _ in TIMEFRAMES:
            b = (tf_res.get(lbl) or {}).get("bias", "NEUT")
            if b == "BULL":
                pill_list.append(f'<span class="qp-pill qp-bull">{lbl}▲</span>')
            elif b == "BEAR":
                pill_list.append(f'<span class="qp-pill qp-bear">{lbl}▼</span>')
            else:
                pill_list.append(f'<span class="qp-pill qp-neut">{lbl}•</span>')
        pills = "".join(pill_list)

        live_tfs = [
            vault["active_tf_trades"][f"IDX_{aid}_{lbl}"]
            for lbl, _, _ in TIMEFRAMES
            if f"IDX_{aid}_{lbl}" in vault["active_tf_trades"]
            and vault["active_tf_trades"][f"IDX_{aid}_{lbl}"]["status"] in ("LIVE", "T1 HIT")
        ]
        last_hit = vault["outer_status"].get(aid)

        if live_tfs:
            primary_tr = live_tfs[0]
            mix_lbl = "+".join([x["tf"] for x in live_tfs])
            any_t1 = any(x["status"] == "T1 HIT" for x in live_tfs)
            cls = "qp-green" if any_t1 else ("qp-buy" if primary_tr["side"] == "BUY" else "qp-sell")
            badge_bg = "#34d399" if any_t1 else "#f59e0b"
            status_txt = f"T1 HIT ({primary_tr['tf']}) • SL AT COST" if any_t1 else "CONFIRMED LIVE"
            sl_lbl = "SL (COST)" if primary_tr.get("trailed") else "SL"
            body_html = (
                f'<div style="font-weight:900;font-size:14px;color:#ffffff;margin:4px 0;">'
                f'{primary_tr["title"]} <span style="color:#cbd5e1;font-size:12px;">({mix_lbl})</span>'
                f'</div>'
                f'<div class="qp-mono" style="font-size:12px;font-weight:800;color:#ffffff;">'
                f'ENTRY: ₹{primary_tr["entry"]:,.2f} &nbsp;|&nbsp; '
                f'<span style="color:#6ee7b7;">T1: ₹{primary_tr["t1"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#7dd3fc;">T2: ₹{primary_tr["t2"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#fda4af;">{sl_lbl}: ₹{primary_tr["sl"]:,.2f}</span>'
                f'</div>'
                f'<div style="margin-top:6px;">'
                f'<span class="qp-mono" style="background:{badge_bg};color:#060913;font-weight:900;font-size:11px;padding:2px 9px;border-radius:4px;">'
                f'{status_txt} • {primary_tr["entry_time"]}'
                f'</span>'
                f'</div>'
            )
        elif last_hit:
            status = last_hit["status"]
            is_t = status in ("T1 HIT", "T2 HIT")
            cls = "qp-green" if is_t else "qp-red"
            badge_bg = "#34d399" if is_t else "#f87171"
            hit_info = f" • HIT @ ₹{last_hit['hit_price']:,.2f} ({last_hit['hit_time']})" if last_hit.get("hit_time") else ""
            body_html = (
                f'<div style="font-weight:900;font-size:14px;color:#ffffff;margin:4px 0;">'
                f'{last_hit["title"]} <span style="color:#f8fafc;font-size:12px;">[{last_hit["tf"]}]</span>'
                f'</div>'
                f'<div class="qp-mono" style="font-size:12px;font-weight:800;color:#ffffff;">'
                f'ENTRY: ₹{last_hit["entry"]:,.2f} &nbsp;|&nbsp; '
                f'<span style="color:#6ee7b7;">T1: ₹{last_hit["t1"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#7dd3fc;">T2: ₹{last_hit["t2"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#fda4af;">SL: ₹{last_hit["sl"]:,.2f}</span>'
                f'</div>'
                f'<div style="margin-top:6px;">'
                f'<span class="qp-mono" style="background:{badge_bg};color:#060913;font-weight:900;font-size:11px;padding:2px 9px;border-radius:4px;">'
                f'{last_hit["tf"]} {status} • {last_hit["entry_time"]}{hit_info}'
                f'</span>'
                f'</div>'
            )
        else:
            cls = "qp-wait"
            body_html = (
                f'<div style="font-size:12px;color:#94a3b8;margin:6px 0;">Scanning Indices + NSE Stocks + 24/7 CoinDCX Crypto for 100% confluence...</div>'
                f'<div><span class="qp-mono" style="background:#334155;color:#e2e8f0;font-weight:800;font-size:11px;padding:2px 8px;border-radius:4px;">WAIT • {sync_ts}</span></div>'
            )

        strip_html = (
            f'<div class="qp-strip {cls}">'
            f'<div style="width:100%;">'
            f'<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;">'
            f'<div>'
            f'<span style="font-weight:900;font-size:15px;color:#ffffff;">{a["name"]}</span>'
            f'<span class="qp-mono" style="font-weight:900;font-size:15px;color:#ffffff;margin-left:10px;">₹{sp:,.2f}</span>'
            f'<span class="qp-mono" style="font-size:12px;font-weight:700;color:{col};margin-left:6px;">({sign}{diff:,.2f} / {sign}{pct:.2f}%)</span>'
            f'</div>'
            f'<div style="display:flex;align-items:center;gap:6px;">'
            f'<div>{pills}</div>'
            f'<span class="qp-mono" style="font-size:11px;background:rgba(15,23,42,0.75);border:1px solid rgba(255,255,255,0.2);padding:2px 7px;border-radius:4px;color:#f8fafc;">'
            f'Stocks({st_data.get("tot_s", 0)}): {st_data.get("bull_c", 0)}▲ / {st_data.get("bear_c", 0)}▼'
            f'</span>'
            f'</div>'
            f'</div>'
            f'{body_html}'
            f'</div>'
            f'</div>'
        )
        st.markdown(strip_html, unsafe_allow_html=True)

    # Full-Day Ledger Stats (6 Filter Tabs)
    with vault["lock"]:
        ledger = list(vault["daily_ledger"])

    total_setups = len(ledger)
    targets_hit = [x for x in ledger if x.get("status") in ("T1 HIT", "T2 HIT")]
    sl_hit = [x for x in ledger if x.get("status") == "SL HIT"]
    live_running = [x for x in ledger if x.get("status") == "LIVE"]
    stock_trades = [x for x in ledger if x.get("category") == "STOCK"]
    crypto_trades = [x for x in ledger if x.get("category") == "CRYPTO"]

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        if st.button(f"📋 ALL: {total_setups}", type="primary" if st.session_state.log_filter == "ALL" else "secondary", use_container_width=True):
            st.session_state.log_filter = "ALL"
    with c2:
        if st.button(f"🟢 TARGETS: {len(targets_hit)}", type="primary" if st.session_state.log_filter == "TARGETS" else "secondary", use_container_width=True):
            st.session_state.log_filter = "TARGETS"
    with c3:
        if st.button(f"🔴 SL HIT: {len(sl_hit)}", type="primary" if st.session_state.log_filter == "SL" else "secondary", use_container_width=True):
            st.session_state.log_filter = "SL"
    with c4:
        if st.button(f"🔵 LIVE: {len(live_running)}", type="primary" if st.session_state.log_filter == "LIVE" else "secondary", use_container_width=True):
            st.session_state.log_filter = "LIVE"
    with c5:
        if st.button(f"📈 STOCKS: {len(stock_trades)}", type="primary" if st.session_state.log_filter == "STOCKS" else "secondary", use_container_width=True):
            st.session_state.log_filter = "STOCKS"
    with c6:
        if st.button(f"🪙 CRYPTO: {len(crypto_trades)}", type="primary" if st.session_state.log_filter == "CRYPTO" else "secondary", use_container_width=True):
            st.session_state.log_filter = "CRYPTO"

    flt = st.session_state.log_filter
    if flt == "TARGETS":
        shown = targets_hit
        title = f"🟢 TARGETS HIT RECORD TODAY ({today_str}) — {len(shown)} INDIVIDUAL TF TRADES"
    elif flt == "SL":
        shown = sl_hit
        title = f"🔴 STOP-LOSS HIT RECORD TODAY ({today_str}) — {len(shown)} INDIVIDUAL TF TRADES"
    elif flt == "LIVE":
        shown = live_running
        title = f"🔵 LIVE RUNNING TRADES ({today_str}) — {len(shown)} INDIVIDUAL TF TRADES"
    elif flt == "STOCKS":
        shown = stock_trades
        title = f"📈 NSE STOCKS CONFIRMED SETUPS ({today_str}) — {len(shown)} TRADES"
    elif flt == "CRYPTO":
        shown = crypto_trades
        title = f"🪙 COINDCX CRYPTO 24/7 SETUPS ({today_str}) — {len(shown)} TRADES"
    else:
        shown = ledger
        title = f"📋 ALL TODAY'S SETUPS: INDICES + STOCKS + CRYPTO ({today_str}) — {len(shown)} TRADES"

    st.markdown(f'<div style="font-weight:900;font-size:13px;color:#e2e8f0;margin:8px 0;">{title}</div>', unsafe_allow_html=True)

    # Bottom Cards: STRICTLY SEPARATE PER TIMEFRAME & ASSET
    if not shown:
        st.markdown('<div class="qp-log-card" style="color:#64748b;font-size:12px;">Abhi tak koi setup trigger nahi hua — jaise hi Index, NSE Stock ya CoinDCX Crypto mein saare criteria match honge, aapko turant notification aur yahan alag box milega.</div>', unsafe_allow_html=True)
    else:
        for item in shown:
            st_lbl = item["status"]
            tf_single = item.get("tf", "5m")
            cat_lbl = item.get("category", "INDEX")
            cat_cls = "qp-crypto-tag" if cat_lbl == "CRYPTO" else "qp-type-tag"
            is_t = st_lbl in ("T1 HIT", "T2 HIT")
            is_s = st_lbl == "SL HIT"
            card_cls = "qp-green" if is_t else ("qp-red" if is_s else ("qp-buy" if item["side"] == "BUY" else "qp-sell"))
            badge_bg = "#34d399" if is_t else ("#f87171" if is_s else "#38bdf8")
            hit_txt = f"Hit @ ₹{item['hit_price']:,.2f} ({item['hit_time']})" if item.get("hit_time") else "Running Live"
            sl_tag = "SL (COST)" if item.get("trailed") else f"SL ({tf_single})"

            card_html = (
                f'<div class="qp-log-card {card_cls}">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">'
                f'<div>'
                f'<span class="{cat_cls} qp-mono">{cat_lbl}</span>'
                f'<span class="qp-tf-tag qp-mono">{tf_single}</span>'
                f'<span style="font-weight:900;font-size:13px;color:#ffffff;">{item["title"]}</span>'
                f'</div>'
                f'<span class="qp-mono" style="background:{badge_bg};color:#060913;font-weight:900;font-size:11px;padding:2px 8px;border-radius:4px;">{tf_single} {st_lbl} • {hit_txt}</span>'
                f'</div>'
                f'<div class="qp-log-grid qp-mono" style="color:#ffffff;">'
                f'<div>Entry: <b>₹{item["entry"]:,.2f}</b> ({item["entry_time"]})</div>'
                f'<div style="color:#6ee7b7;">T1 ({tf_single}): <b>₹{item["t1"]:,.2f}</b></div>'
                f'<div style="color:#7dd3fc;">T2 ({tf_single}): <b>₹{item["t2"]:,.2f}</b></div>'
                f'<div style="color:#fda4af;">{sl_tag}: <b>₹{item["sl"]:,.2f}</b></div>'
                f'</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)


render_live_dashboard()
