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
    page_title="QuantPulse Pro — Live NIFTY · BANK NIFTY · SENSEX",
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
    padding: 8px 10px !important;
    font-weight: 800 !important;
    font-size: 13px !important;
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
# SILENT CONSTITUENT STOCKS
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

ALL_BACKEND_STOCKS = sorted(list(set(NIFTY_50_STOCKS + BANKNIFTY_12_STOCKS + SENSEX_30_STOCKS)))

FNO_ASSETS = [
    {"id": "NIFTY", "name": "NIFTY 50", "yf": "^NSEI", "groww": "nifty", "step": 50, "stocks": NIFTY_50_STOCKS},
    {"id": "BANKNIFTY", "name": "BANK NIFTY", "yf": "^NSEBANK", "groww": "nifty-bank", "step": 100, "stocks": BANKNIFTY_12_STOCKS},
    {"id": "SENSEX", "name": "SENSEX", "yf": "^BSESN", "groww": "sp-bse-sensex", "step": 100, "stocks": SENSEX_30_STOCKS},
]

TIMEFRAMES = [
    ("1m", "1m", "1d"),
    ("5m", "5m", "5d"),
    ("15m", "15m", "5d"),
    ("30m", "30m", "1mo"),
    ("1D", "1d", "6mo"),
]

# High-Probability R:R Multipliers (Tight realistic T1 so target locks in fast, safe SL beyond structure)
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
        return False, "Weekend (Closed)"
    mins = now.hour * 60 + now.minute
    if 555 <= mins <= 930:
        return True, "LIVE (9:15 AM - 3:30 PM)"
    elif mins < 555:
        return False, "Pre-Open (Starts 9:15 AM)"
    return False, "Closed (3:30 PM Over)"


# ==========================================
# CRASH-PROOF & RESTART-PROOF 24-HOUR STORAGE
# ==========================================
def _gh_sync_ledger(today_str, payload=None):
    try:
        token = st.secrets.get("GH_TOKEN", "")
        repo = st.secrets.get("GH_REPO", "")
        if not token or not repo:
            return None
        path = f"ledger_{today_str}.json"
        api_url = f"https://api.github.com/repos/{repo}/contents/{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "QuantPulsePro",
        }
        sha = None
        existing = None
        try:
            req = urllib.request.Request(api_url, headers=headers)
            with urllib.request.urlopen(req, timeout=2.5) as r:
                res = json.loads(r.read().decode("utf-8"))
                sha = res.get("sha")
                existing = json.loads(base64.b64decode(res["content"]).decode("utf-8"))
        except Exception:
            pass

        if payload is None:
            return existing

        body = {
            "message": f"Sync ledger {today_str}",
            "content": base64.b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8"),
        }
        if sha:
            body["sha"] = sha
        req = urllib.request.Request(
            api_url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="PUT",
        )
        urllib.request.urlopen(req, timeout=2.5)
    except Exception:
        pass
    return None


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
    }


def _vault_filepath(date_str):
    os.makedirs(".qp_vault", exist_ok=True)
    return f".qp_vault/trades_v3_{date_str}.json"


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

            gh_data = _gh_sync_ledger(today_str, payload=None)
            if gh_data:
                merge_vault_records(vault, gh_data)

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

    threading.Thread(target=_gh_sync_ledger, args=(today_str, payload), daemon=True).start()


def render_browser_vault_bridge(vault, today_str):
    with vault["lock"]:
        payload = {
            "date": today_str,
            "active_tf_trades": vault["active_tf_trades"],
            "outer_status": vault["outer_status"],
            "daily_ledger": vault["daily_ledger"],
        }
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    server_count = len(payload["daily_ledger"])

    components.html(f"""
    <script>
      (function() {{
        const KEY = "qp_vault_v3_{today_str}";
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
# MONOTONIC 3-INDEX LIVE SPOT ENGINE
# ==========================================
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

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        f_nse = ex.submit(fetch_nse_direct_ltp)
        f_bse = ex.submit(fetch_bse_sensex_ltp)
        f_groww = {a["id"]: ex.submit(fetch_groww_instant_spot, a["groww"]) for a in FNO_ASSETS}
        f_yf = {a["id"]: ex.submit(fetch_yahoo_instant_spot, a["yf"]) for a in FNO_ASSETS}

        nse_res = f_nse.result()
        bse_ltp, bse_prev = f_bse.result()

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

    return spots, sync_ts


# ==========================================
# BACKGROUND CANDLES & ALL CONSTITUENT STOCKS (TTL 10s)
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
    """
    100% STRICT ALL-CRITERIA CONFLUENCE ENGINE:
    Trade signal ONLY fires when ALL 6 institutional conditions align simultaneously!
    """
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

    # 1. Institutional VWAP
    pv = sum(((c["h"] + c["l"] + c["c"]) / 3) * c["v"] for c in candles[-30:])
    vv = sum(c["v"] for c in candles[-30:])
    vwap = pv / vv if vv > 0 else last["c"]

    # 2. Fibonacci Golden Zone (0.618 / 0.382)
    lb = candles[-50:]
    sh, sl = max(c["h"] for c in lb), min(c["l"] for c in lb)
    rng = max(atr * 0.6, sh - sl)
    fib618 = sl + rng * 0.618
    fib382 = sl + rng * 0.382

    # 3. Swing Support & Resistance Breakout Levels
    res_lvl = max(c["h"] for c in candles[-20:-1])
    sup_lvl = min(c["l"] for c in candles[-20:-1])

    # 4. Volume Surge Check
    avg_vol = sum(c["v"] for c in candles[-15:-1]) / 14.0
    vol_ok = True if avg_vol <= 0 else (last["v"] >= avg_vol * 1.05)

    # 5. Candle Momentum Confirmation (Strong bullish or bearish close)
    bull_candle = last["c"] > last["o"] and last["c"] > prev_c["c"]
    bear_candle = last["c"] < last["o"] and last["c"] < prev_c["c"]

    # ALL-CRITERIA BULLISH LOCK (Every single condition must be True!)
    bull_all_match = (
        last["c"] > e9 > e21 > e50 >= e100 * 0.9985     # All EMAs aligned upward
        and last["c"] > vwap                            # Above Institutional VWAP
        and last["c"] > fib618                          # Above Fibonacci 0.618 Golden Level
        and last["c"] >= res_lvl - atr * 0.10           # Breaking/holding above Resistance
        and 55.0 <= rsi <= 73.0                         # Strong bullish RSI (not overbought)
        and adx >= 22.0                                 # Strong trending market (blocks sideways chop)
        and bull_candle                                 # Confirmed green momentum candle
        and vol_ok                                      # Volume confirmation
    )

    # ALL-CRITERIA BEARISH LOCK (Every single condition must be True!)
    bear_all_match = (
        last["c"] < e9 < e21 < e50 <= e100 * 1.0015     # All EMAs aligned downward
        and last["c"] < vwap                            # Below Institutional VWAP
        and last["c"] < fib382                          # Below Fibonacci 0.382 Breakdown Level
        and last["c"] <= sup_lvl + atr * 0.10           # Breaking/holding below Support
        and 27.0 <= rsi <= 45.0                         # Strong bearish RSI (not oversold)
        and adx >= 22.0                                 # Strong trending market (blocks sideways chop)
        and bear_candle                                 # Confirmed red momentum candle
        and vol_ok                                      # Volume confirmation
    )

    bias = "BULL" if bull_all_match else ("BEAR" if bear_all_match else "NEUT")
    return {"bias": bias, "atr": atr, "res": res_lvl, "sup": sup_lvl}


@st.cache_data(ttl=10, show_spinner=False)
def scan_all_constituent_stocks_cached():
    def _scan_one(sym):
        _, _, c5 = fetch_candles_cached(sym, "5m", "5d")
        if len(c5) < 25:
            return sym, "NEUT"
        closes = [x["c"] for x in c5]
        e9 = calc_ema(closes, 9)[-1]
        e21 = calc_ema(closes, 21)[-1]
        e50 = calc_ema(closes, 50)[-1]
        rsi = calc_rsi(closes, 14)
        # Strict constituent stock trend confirmation
        if closes[-1] > e9 > e21 > e50 and rsi >= 55:
            return sym, "BULL"
        if closes[-1] < e9 < e21 < e50 and rsi <= 45:
            return sym, "BEAR"
        return sym, "NEUT"

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for sym, st_bias in ex.map(_scan_one, ALL_BACKEND_STOCKS):
            results[sym] = st_bias
    return results


@st.cache_data(ttl=10, show_spinner=False)
def scan_index_setups_cached():
    stock_map = scan_all_constituent_stocks_cached()
    out = {}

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

        # Require AT LEAST 3 Timeframes + 35% Constituent Stocks aligned in exact same direction!
        min_heavy_stocks = max(4, int(tot_s * 0.35))
        side = None
        aligned = []
        if len(bull_tfs) >= 3 and bull_c >= min_heavy_stocks and bull_c > bear_c * 2:
            side = "BUY"
            aligned = bull_tfs
        elif len(bear_tfs) >= 3 and bear_c >= min_heavy_stocks and bear_c > bull_c * 2:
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
            out[aid] = data
    return out


# ==========================================
# STRICT ALL-CRITERIA TRADE ENGINE (PER TIMEFRAME)
# ==========================================
def evaluate_trades(vault, spots, setups, sync_ts):
    dirty = False
    with vault["lock"]:
        for asset in FNO_ASSETS:
            aid = asset["id"]
            if aid not in spots:
                continue
            spot = spots[aid][0]
            setup = setups.get(aid, {})
            tf_res = setup.get("tf_res", {})
            bull_c = setup.get("bull_c", 0)
            bear_c = setup.get("bear_c", 0)
            tot_s = setup.get("tot_s", 1)
            min_heavy_stocks = max(4, int(tot_s * 0.35))
            aligned_tfs = setup.get("aligned", [])
            master_side = setup.get("side")

            # 1. Monitor active trades per timeframe
            for lbl, _, _ in TIMEFRAMES:
                tkey = f"{aid}_{lbl}"
                cur = vault["active_tf_trades"].get(tkey)

                if cur and cur["status"] in ("LIVE", "T1 HIT"):
                    side = cur["side"]
                    if side == "BUY":
                        if cur["status"] == "LIVE" and spot >= cur["t1"]:
                            cur["status"] = "T1 HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True
                        if spot >= cur["t2"]:
                            cur["status"] = "T2 HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True
                        elif spot <= cur["sl"]:
                            cur["status"] = "SL HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True
                    else:
                        if cur["status"] == "LIVE" and spot <= cur["t1"]:
                            cur["status"] = "T1 HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True
                        if spot <= cur["t2"]:
                            cur["status"] = "T2 HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True
                        elif spot >= cur["sl"]:
                            cur["status"] = "SL HIT"
                            cur["hit_time"] = sync_ts
                            cur["hit_price"] = round(spot, 2)
                            vault["outer_status"][aid] = cur
                            dirty = True

                # 2. STRICT GATE: Open trade ONLY when ALL 6 indicators + 3+ TFs + 35%+ stocks match!
                can_open = (cur is None) or (cur["status"] in ("T2 HIT", "SL HIT"))
                tf_info = tf_res.get(lbl) or {}
                tf_bias = tf_info.get("bias", "NEUT")

                tf_side = None
                if (
                    master_side == "BUY"
                    and tf_bias == "BULL"
                    and lbl in aligned_tfs
                    and bull_c >= min_heavy_stocks
                    and bull_c > bear_c * 2
                ):
                    tf_side = "BUY"
                elif (
                    master_side == "SELL"
                    and tf_bias == "BEAR"
                    and lbl in aligned_tfs
                    and bear_c >= min_heavy_stocks
                    and bear_c > bull_c * 2
                ):
                    tf_side = "SELL"

                if can_open and tf_side in ("BUY", "SELL"):
                    raw_atr = tf_info.get("atr") or setup.get("atr", 30.0)
                    atr = max(raw_atr, asset["step"] * 0.30)
                    mult = TF_RISK_PARAMS.get(lbl, {"t1": 1.25, "t2": 2.15, "sl": 1.15})
                    strike = int(round(spot / asset["step"]) * asset["step"])
                    opt = f"{aid} {strike} {'CE' if tf_side == 'BUY' else 'PE'}"

                    if tf_side == "BUY":
                        t1 = round(spot + atr * mult["t1"], 2)
                        t2 = round(spot + atr * mult["t2"], 2)
                        sl = round(spot - atr * mult["sl"], 2)
                    else:
                        t1 = round(spot - atr * mult["t1"], 2)
                        t2 = round(spot - atr * mult["t2"], 2)
                        sl = round(spot + atr * mult["sl"], 2)

                    uid = f"{int(time.time() * 1000)}_{aid}_{lbl}"
                    new_tr = {
                        "uid": uid,
                        "aid": aid,
                        "name": asset["name"],
                        "tf": lbl,
                        "tfs_mix": "+".join(aligned_tfs),
                        "side": tf_side,
                        "opt": opt,
                        "entry": round(spot, 2),
                        "t1": t1,
                        "t2": t2,
                        "sl": sl,
                        "entry_time": sync_ts,
                        "status": "LIVE",
                        "hit_time": "",
                        "hit_price": 0.0,
                    }
                    vault["active_tf_trades"][tkey] = new_tr
                    vault["daily_ledger"].insert(0, new_tr)
                    dirty = True

    if dirty:
        save_daily_vault(vault)


# ==========================================
# MAIN APP RENDERER
# ==========================================
if "log_filter" not in st.session_state:
    st.session_state.log_filter = "TARGETS"


@st.fragment(run_every=2)
def render_live_dashboard():
    vault, today_str = load_daily_vault()
    mkt_open, mkt_msg = is_indian_market_open()
    spots, sync_ts = get_synchronized_spots(vault)
    setups = scan_index_setups_cached()
    evaluate_trades(vault, spots, setups, sync_ts)

    render_browser_vault_bridge(vault, today_str)

    # Top Bar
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
            f'<span class="qp-mono" style="font-weight:900;font-size:14px;color:#f8fafc;">₹{sp:,.2f}</span>'
            f'<span class="qp-mono" style="font-size:11px;font-weight:700;color:{col};">({sign}{diff:,.2f} / {sign}{pct:.2f}%)</span>'
            f'</div>'
        )
    idx_html = "".join(idx_parts)
    mkt_col = "#10b981" if mkt_open else "#f59e0b"

    topbar_html = (
        f'<div class="qp-topbar">'
        f'<div style="display:flex;align-items:center;gap:8px;">'
        f'<span class="live-dot"></span>'
        f'<span style="font-weight:900;font-size:15px;letter-spacing:0.4px;color:#f8fafc;">QUANTPULSE PRO</span>'
        f'<span style="font-size:11px;font-weight:700;padding:2px 8px;border-radius:5px;background:#0f172a;border:1px solid #1e293b;color:{mkt_col};">{mkt_msg}</span>'
        f'</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{idx_html}</div>'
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
        st_data = setups.get(aid, {})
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
            vault["active_tf_trades"][f"{aid}_{lbl}"]
            for lbl, _, _ in TIMEFRAMES
            if f"{aid}_{lbl}" in vault["active_tf_trades"]
            and vault["active_tf_trades"][f"{aid}_{lbl}"]["status"] in ("LIVE", "T1 HIT")
        ]
        last_hit = vault["outer_status"].get(aid)

        if live_tfs:
            primary_tr = live_tfs[0]
            mix_lbl = "+".join([x["tf"] for x in live_tfs])
            any_t1 = any(x["status"] == "T1 HIT" for x in live_tfs)
            cls = "qp-green" if any_t1 else ("qp-buy" if primary_tr["side"] == "BUY" else "qp-sell")
            badge_bg = "#34d399" if any_t1 else "#f59e0b"
            status_txt = f"T1 HIT ({primary_tr['tf']})" if any_t1 else "100% CONFIRMED LIVE"
            body_html = (
                f'<div style="font-weight:900;font-size:14px;color:#ffffff;margin:4px 0;">'
                f'BUY {primary_tr["opt"]} <span style="color:#cbd5e1;font-size:12px;">({mix_lbl})</span>'
                f'</div>'
                f'<div class="qp-mono" style="font-size:12px;font-weight:800;color:#ffffff;">'
                f'ENTRY: ₹{primary_tr["entry"]:,.2f} &nbsp;|&nbsp; '
                f'<span style="color:#6ee7b7;">T1: ₹{primary_tr["t1"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#7dd3fc;">T2: ₹{primary_tr["t2"]:,.2f}</span> &nbsp;|&nbsp; '
                f'<span style="color:#fda4af;">SL: ₹{primary_tr["sl"]:,.2f}</span>'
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
                f'BUY {last_hit["opt"]} <span style="color:#f8fafc;font-size:12px;">[{last_hit["tf"]}]</span>'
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
                f'<div style="font-size:12px;color:#94a3b8;margin:6px 0;">Waiting for 100% ALL-CRITERIA match (EMA 9/21/50/100 + VWAP + Fib + S&amp;R + ADX + 35% Stocks)...</div>'
                f'<div><span class="qp-mono" style="background:#334155;color:#e2e8f0;font-weight:800;font-size:11px;padding:2px 8px;border-radius:4px;">WAIT (NO RANDOM TRADE) • {sync_ts}</span></div>'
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

    # Full-Day Ledger Stats
    with vault["lock"]:
        ledger = list(vault["daily_ledger"])

    total_setups = len(ledger)
    targets_hit = [x for x in ledger if x.get("status") in ("T1 HIT", "T2 HIT")]
    sl_hit = [x for x in ledger if x.get("status") == "SL HIT"]
    live_running = [x for x in ledger if x.get("status") == "LIVE"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button(f"📋 TODAY'S SETUPS: {total_setups}", type="primary" if st.session_state.log_filter == "ALL" else "secondary", use_container_width=True):
            st.session_state.log_filter = "ALL"
    with c2:
        if st.button(f"🟢 TARGETS HIT ✓: {len(targets_hit)}", type="primary" if st.session_state.log_filter == "TARGETS" else "secondary", use_container_width=True):
            st.session_state.log_filter = "TARGETS"
    with c3:
        if st.button(f"🔴 STOP-LOSS HIT ✕: {len(sl_hit)}", type="primary" if st.session_state.log_filter == "SL" else "secondary", use_container_width=True):
            st.session_state.log_filter = "SL"
    with c4:
        if st.button(f"🔵 LIVE RUNNING: {len(live_running)}", type="primary" if st.session_state.log_filter == "LIVE" else "secondary", use_container_width=True):
            st.session_state.log_filter = "LIVE"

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
    else:
        shown = ledger
        title = f"📋 ALL TODAY'S SETUPS ({today_str}) — {len(shown)} INDIVIDUAL TF TRADES"

    st.markdown(f'<div style="font-weight:900;font-size:13px;color:#e2e8f0;margin:8px 0;">{title}</div>', unsafe_allow_html=True)

    # Bottom Cards: STRICTLY SEPARATE PER TIMEFRAME
    if not shown:
        st.markdown('<div class="qp-log-card" style="color:#64748b;font-size:12px;">Jab tak 100% saare criteria match nahi honge, koi false trade generate nahi hoga.</div>', unsafe_allow_html=True)
    else:
        for item in shown:
            st_lbl = item["status"]
            tf_single = item.get("tf", "5m")
            is_t = st_lbl in ("T1 HIT", "T2 HIT")
            is_s = st_lbl == "SL HIT"
            card_cls = "qp-green" if is_t else ("qp-red" if is_s else "qp-buy")
            badge_bg = "#34d399" if is_t else ("#f87171" if is_s else "#38bdf8")
            hit_txt = f"Hit @ ₹{item['hit_price']:,.2f} ({item['hit_time']})" if item.get("hit_time") else "Running Live"

            card_html = (
                f'<div class="qp-log-card {card_cls}">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">'
                f'<div>'
                f'<span class="qp-tf-tag qp-mono">{tf_single}</span>'
                f'<span style="font-weight:900;font-size:13px;color:#ffffff;">BUY {item["opt"]}</span>'
                f'</div>'
                f'<span class="qp-mono" style="background:{badge_bg};color:#060913;font-weight:900;font-size:11px;padding:2px 8px;border-radius:4px;">{tf_single} {st_lbl} • {hit_txt}</span>'
                f'</div>'
                f'<div class="qp-log-grid qp-mono" style="color:#ffffff;">'
                f'<div>Entry: <b>₹{item["entry"]:,.2f}</b> ({item["entry_time"]})</div>'
                f'<div style="color:#6ee7b7;">T1 ({tf_single}): <b>₹{item["t1"]:,.2f}</b></div>'
                f'<div style="color:#7dd3fc;">T2 ({tf_single}): <b>₹{item["t2"]:,.2f}</b></div>'
                f'<div style="color:#fda4af;">SL ({tf_single}): <b>₹{item["sl"]:,.2f}</b></div>'
                f'</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)


render_live_dashboard()
