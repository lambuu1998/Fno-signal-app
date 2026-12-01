import time
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="ARVANO F&O + Gold/Silver + Active Stocks",
    page_icon="🎯",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0b0e;
        color: #f6f1e7;
    }
    .main-box {
        background: #141318;
        border: 1px solid #3d3325;
        border-radius: 12px;
        padding: 10px 10px 12px 10px;
        margin-bottom: 14px;
        overflow-x: auto;
    }
    .sec-hdr {
        font-size: 0.95rem;
        font-weight: 800;
        padding: 7px 10px;
        border-radius: 8px;
        margin: 6px 0 8px 0;
        letter-spacing: 0.3px;
    }
    .hdr-buy {
        background: rgba(34, 197, 94, 0.16);
        color: #4ade80;
        border-left: 4px solid #22c55e;
    }
    .hdr-sell {
        background: rgba(239, 68, 68, 0.16);
        color: #f87171;
        border-left: 4px solid #ef4444;
    }
    table.sig-tbl {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.80rem;
        white-space: nowrap;
    }
    table.sig-tbl th {
        background: #1e1b16;
        color: #e6c88a;
        font-weight: 800;
        text-align: left;
        padding: 7px 8px;
        border-bottom: 1px solid #3d3325;
        position: sticky;
        top: 0;
    }
    table.sig-tbl td.main-cell {
        padding: 7px 8px 4px 8px;
        color: #f6f1e7;
        font-weight: 600;
    }
    table.sig-tbl td.reason-cell {
        padding: 0px 8px 8px 8px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        color: #d6cbb7;
        font-size: 0.75rem;
        font-weight: 500;
        white-space: normal;
    }
    table.sig-tbl tr.reason-row:last-child td.reason-cell {
        border-bottom: none;
    }
    .col-name {
        font-weight: 800;
        color: #fff8ea;
    }
    .tf-badge {
        display: inline-block;
        background: rgba(230, 200, 138, 0.16);
        color: #e6c88a;
        border: 1px solid rgba(230, 200, 138, 0.45);
        border-radius: 5px;
        padding: 1px 6px;
        font-size: 0.70rem;
        font-weight: 800;
        margin-left: 5px;
    }
    .col-t {
        color: #86efac;
        font-weight: 700;
    }
    .col-sl {
        color: #fca5a5;
        font-weight: 700;
    }
    .t-hit-cell {
        background: rgba(22, 163, 74, 0.35) !important;
        color: #4ade80 !important;
        font-weight: 900 !important;
        border: 1px solid #22c55e;
        border-radius: 5px;
    }
    .sl-hit-cell {
        background: rgba(220, 38, 38, 0.38) !important;
        color: #ff8080 !important;
        font-weight: 900 !important;
        border: 1px solid #ef4444;
        border-radius: 5px;
    }
    .reason-tag {
        color: #e6c88a;
        font-weight: 700;
    }
    .st-hit {
        background: #16a34a;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 5px;
        font-size: 0.72rem;
        font-weight: 800;
    }
    .st-sl {
        background: #dc2626;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 5px;
        font-size: 0.72rem;
        font-weight: 800;
    }
    .st-live {
        background: rgba(255, 255, 255, 0.1);
        color: #e8decb;
        padding: 2px 7px;
        border-radius: 5px;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .empty-msg {
        font-size: 0.82rem;
        color: #b8ad99;
        padding: 6px 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

FNO_AND_METALS = {
    "NIFTY 50": {"ticker": "^NSEI", "step": 50, "is_index": True},
    "BANK NIFTY": {"ticker": "^NSEBANK", "step": 100, "is_index": True},
    "SENSEX": {"ticker": "^BSESN", "step": 100, "is_index": True},
    "GOLD": {"ticker": "GC=F", "step": None, "is_index": True},
    "SILVER": {"ticker": "SI=F", "step": None, "is_index": True},
}

TOP_100_NSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "BHARTIARTL.NS",
    "SBIN.NS", "INFY.NS", "ITC.NS", "LT.NS", "HINDUNILVR.NS",
    "AXISBANK.NS", "KOTAKBANK.NS", "BAJFINANCE.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "M&M.NS", "HCLTECH.NS", "TITAN.NS", "ULTRACEMCO.NS", "NTPC.NS",
    "POWERGRID.NS", "ADANIENT.NS", "ADANIPORTS.NS", "ONGC.NS", "COALINDIA.NS",
    "TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ASIANPAINT.NS", "BAJAJFINSV.NS",
    "WIPRO.NS", "TECHM.NS", "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS",
    "CANBK.NS", "IDFCFIRSTB.NS", "FEDERALBNK.NS", "AUBANK.NS", "CHOLAFIN.NS",
    "SHRIRAMFIN.NS", "MUTHOOTFIN.NS", "RECLTD.NS", "PFC.NS", "IRCTC.NS",
    "HAL.NS", "BEL.NS", "MAZDOCK.NS", "TRENT.NS", "ZOMATO.NS",
    "DMART.NS", "HAVELLS.NS", "VOLTAS.NS", "PIDILITIND.NS", "BERGEPAINT.NS",
    "DABUR.NS", "GODREJCP.NS", "MARICO.NS", "BRITANNIA.NS", "NESTLEIND.NS",
    "TATACONSUM.NS", "VBL.NS", "JUBLFOOD.NS", "INDIGO.NS", "DLF.NS",
    "GODREJPROP.NS", "OBEROIRLTY.NS", "LODHA.NS", "PHOENIXLTD.NS", "SIEMENS.NS",
    "ABB.NS", "CGPOWER.NS", "CUMMINSIND.NS", "BHEL.NS", "SUZLON.NS",
    "TATAPOWER.NS", "IOC.NS", "BPCL.NS", "HINDPETRO.NS", "GAIL.NS",
    "VEDL.NS", "NMDC.NS", "JINDALSTEL.NS", "SAIL.NS", "CIPLA.NS",
    "DRREDDY.NS", "DIVISLAB.NS", "LUPIN.NS", "AUROPHARMA.NS", "APOLLOHOSP.NS",
    "MAXHEALTH.NS", "FORTIS.NS", "SBILIFE.NS", "HDFCLIFE.NS", "ICICIPRULI.NS",
    "ICICIGI.NS", "SBICARD.NS", "TVSMOTOR.NS", "EICHERMOT.NS",
]
TOP_100_NSE = list(dict.fromkeys(TOP_100_NSE))


def pick_strike(price: float, step: int, side: str) -> str:
    atm = int(round(price / step) * step)
    return f"{atm} CE" if side == "BUY" else f"{atm} PE"


def add_indicators(df: pd.DataFrame, is_daily: bool = False) -> pd.DataFrame:
    d = df.copy()
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)

    d = d.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(d) < 55:
        return pd.DataFrame()

    close = d["Close"].astype(float)
    high = d["High"].astype(float)
    low = d["Low"].astype(float)
    vol = d["Volume"].fillna(0).astype(float) if "Volume" in d.columns else pd.Series(0.0, index=d.index)

    d["ema9"] = close.ewm(span=9, adjust=False).mean()
    d["ema20"] = close.ewm(span=20, adjust=False).mean()
    d["ema50"] = close.ewm(span=50, adjust=False).mean()

    if not is_daily and vol.sum() > 0:
        tp = (high + low + close) / 3.0
        day_key = d.index.date
        pv_cum = (tp * vol).groupby(day_key).cumsum()
        v_cum = vol.groupby(day_key).cumsum().replace(0, np.nan)
        d["ref_line"] = (pv_cum / v_cum).ffill().fillna(d["ema20"])
        d["vol_ma15"] = vol.rolling(15).mean().fillna(0.0)
    else:
        d["ref_line"] = d["ema20"]
        d["vol_ma15"] = vol.rolling(15).mean().fillna(0.0) if vol.sum() > 0 else 0.0

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    d["rsi14"] = (100 - (100 / (1 + rs))).fillna(50.0)

    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low).abs(), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    d["atr14"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    d["atr_pct"] = (d["atr14"] / close.replace(0, np.nan)) * 100.0

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    atr_safe = d["atr14"].replace(0, np.nan)
    plus_di = 100 * pd.Series(plus_dm, index=d.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_safe
    minus_di = 100 * pd.Series(minus_dm, index=d.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_safe
    dx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)).fillna(0.0)
    d["adx14"] = dx.ewm(alpha=1 / 14, adjust=False).mean()

    d["hh10"] = high.shift(1).rolling(10).max()
    d["ll10"] = low.shift(1).rolling(10).min()
    d["swing_low_prev"] = low.shift(4).rolling(5).min()
    d["swing_low_curr"] = low.rolling(4).min()
    d["swing_high_prev"] = high.shift(4).rolling(5).max()
    d["swing_high_curr"] = high.rolling(4).max()

    return d.dropna(subset=["ema50", "atr14", "hh10", "ll10"])


def detect_setup(d: pd.DataFrame, is_daily: bool = False) -> tuple[str | None, str | None]:
    last = d.iloc[-1]
    prev = d.iloc[-2]

    o = float(last["Open"])
    h = float(last["High"])
    l = float(last["Low"])
    c = float(last["Close"])
    e9 = float(last["ema9"])
    e20 = float(last["ema20"])
    e50 = float(last["ema50"])
    ref_line = float(last["ref_line"])
    hh10 = float(last["hh10"])
    ll10 = float(last["ll10"])

    body = abs(c - o)
    lower_wick = min(o, c) - l
    upper_wick = h - max(o, c)

    if is_daily:
        bull_trend = (c > e20) and (e20 >= e50 * 0.995) and (c > o)
        bear_trend = (c < e20) and (e20 <= e50 * 1.005) and (c < o)
    else:
        bull_trend = (c > e9) and (e9 >= e20 * 0.999) and (c > ref_line) and (c > o)
        bear_trend = (c < e9) and (e9 <= e20 * 1.001) and (c < ref_line) and (c < o)

    if bull_trend:
        if (l <= e20 * 1.003 or l <= ref_line * 1.003) and lower_wick >= body * 0.5:
            return "BUY", "Pullback Bounce"
        if float(last["swing_low_curr"]) > float(last["swing_low_prev"]) and c > float(prev["High"]):
            return "BUY", "Higher-Low Breakout"
        if c > hh10:
            return "BUY", f"Breakout >{hh10:.2f}"

    if bear_trend:
        if (h >= e20 * 0.997 or h >= ref_line * 0.997) and upper_wick >= body * 0.5:
            return "SELL", "Pullback Rejection"
        if float(last["swing_high_curr"]) < float(last["swing_high_prev"]) and c < float(prev["Low"]):
            return "SELL", "Lower-High Breakdown"
        if c < ll10:
            return "SELL", f"Breakdown <{ll10:.2f}"

    return None, None


def evaluate_hit_flags(
    d: pd.DataFrame, start_pos: int, side: str, sl: float, t1: float, t2: float, t3: float
) -> dict:
    sub = d.iloc[start_pos:]
    if sub.empty:
        sub = d.tail(1)
    max_h = float(sub["High"].max())
    min_l = float(sub["Low"].min())
    last_c = float(d["Close"].iloc[-1])

    if side == "BUY":
        t1_hit = (max_h >= t1) or (last_c >= t1)
        t2_hit = (max_h >= t2) or (last_c >= t2)
        t3_hit = (max_h >= t3) or (last_c >= t3)
        sl_hit = (not t1_hit) and ((min_l <= sl) or (last_c <= sl))
    else:
        t1_hit = (min_l <= t1) or (last_c <= t1)
        t2_hit = (min_l <= t2) or (last_c <= t2)
        t3_hit = (min_l <= t3) or (last_c <= t3)
        sl_hit = (not t1_hit) and ((max_h >= sl) or (last_c >= sl))

    if t3_hit:
        status_txt, status_cls = "T3 HIT", "st-hit"
    elif t2_hit:
        status_txt, status_cls = "T2 HIT", "st-hit"
    elif t1_hit:
        status_txt, status_cls = "T1 HIT", "st-hit"
    elif sl_hit:
        status_txt, status_cls = "SL HIT", "st-sl"
    else:
        status_txt, status_cls = "LIVE", "st-live"

    return {
        "t1_hit": t1_hit,
        "t2_hit": t2_hit,
        "t3_hit": t3_hit,
        "sl_hit": sl_hit,
        "status_txt": status_txt,
        "status_cls": status_cls,
    }


def evaluate_signal(
    d: pd.DataFrame,
    name: str,
    tf_tag: str,
    strike_step: int | None = None,
    is_index: bool = False,
    is_daily: bool = False,
) -> dict | None:
    last = d.iloc[-1]
    price = float(last["Close"])
    ref_line = float(last["ref_line"])
    rsi = float(last["rsi14"])
    adx = float(last["adx14"])
    atr = float(last["atr14"])
    atr_pct = float(last["atr_pct"])

    setup_side, setup_name = detect_setup(d, is_daily=is_daily)
    if not setup_side:
        return None

    vol_ratio = 1.0
    if not is_index and float(last["vol_ma15"]) > 0 and "Volume" in d.columns:
        vol_ratio = float(last["Volume"]) / float(last["vol_ma15"])
        if vol_ratio < 0.85:
            return None

    if setup_side == "BUY":
        if not (48 <= rsi <= 74 and adx >= 18):
            return None
        sl_mult = 1.15 if tf_tag == "1-5m" else (1.35 if tf_tag in ("5m", "15m") else 1.60)
        t1_mult = sl_mult * 1.0
        t2_mult = sl_mult * 1.85
        t3_mult = sl_mult * 2.80
        entry = price
        sl = max(0.0, entry - sl_mult * atr)
        t1 = entry + t1_mult * atr
        t2 = entry + t2_mult * atr
        t3 = entry + t3_mult * atr
        label = f"{name} ({pick_strike(price, strike_step, 'BUY')})" if strike_step else name
    else:
        if not (26 <= rsi <= 52 and adx >= 18):
            return None
        sl_mult = 1.15 if tf_tag == "1-5m" else (1.35 if tf_tag in ("5m", "15m") else 1.60)
        t1_mult = sl_mult * 1.0
        t2_mult = sl_mult * 1.85
        t3_mult = sl_mult * 2.80
        entry = price
        sl = entry + sl_mult * atr
        t1 = max(0.0, entry - t1_mult * atr)
        t2 = max(0.0, entry - t2_mult * atr)
        t3 = max(0.0, entry - t3_mult * atr)
        label = f"{name} ({pick_strike(price, strike_step, 'SELL')})" if strike_step else name

    lock_key = f"arvano_lock_{name}_{tf_tag}"
    if lock_key not in st.session_state or st.session_state[lock_key]["side"] != setup_side:
        st.session_state[lock_key] = {
            "side": setup_side,
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "t1": round(t1, 2),
            "t2": round(t2, 2),
            "t3": round(t3, 2),
            "pos": len(d) - 1,
        }

    locked = st.session_state[lock_key]
    hits = evaluate_hit_flags(
        d=d,
        start_pos=locked["pos"],
        side=setup_side,
        sl=locked["sl"],
        t1=locked["t1"],
        t2=locked["t2"],
        t3=locked["t3"],
    )

    line_txt = f"EMA20 {ref_line:.2f}" if is_daily else f"VWAP {ref_line:.2f}"
    vol_txt = f" | Vol {vol_ratio:.1f}x" if not is_index else ""
    reason = f"[{tf_tag}] {setup_name} | {line_txt}, RSI {rsi:.1f}, ADX {adx:.1f}{vol_txt}"

    return {
        "name": name,
        "label": label,
        "tf_tag": tf_tag,
        "side": setup_side,
        "cmp": round(price, 2),
        "entry": locked["entry"],
        "sl": locked["sl"],
        "t1": locked["t1"],
        "t2": locked["t2"],
        "t3": locked["t3"],
        "reason": reason,
        "hits": hits,
        "score": (adx * 0.8) + (atr_pct * 2.0),
    }


@st.cache_data(ttl=25, show_spinner=False)
def load_bars(ticker: str, period: str, interval: str, is_daily: bool = False) -> pd.DataFrame:
    try:
        raw = yf.download(ticker, period=period, interval=interval, progress=False, threads=False)
        if raw is None or raw.empty:
            return pd.DataFrame()
        return add_indicators(raw, is_daily=is_daily)
    except Exception:
        return pd.DataFrame()


def build_table_html(items: list[dict], col_title: str, entry_title: str) -> str:
    rows_html = ""
    for it in items:
        h = it["hits"]
        t1_cls = "main-cell t-hit-cell" if h["t1_hit"] else "main-cell col-t"
        t2_cls = "main-cell t-hit-cell" if h["t2_hit"] else "main-cell col-t"
        t3_cls = "main-cell t-hit-cell" if h["t3_hit"] else "main-cell col-t"
        sl_cls = "main-cell sl-hit-cell" if h["sl_hit"] else "main-cell col-sl"

        rows_html += (
            f"<tr>"
            f"<td class='main-cell col-name'>{it['label']} <span class='tf-badge'>{it['tf_tag']}</span></td>"
            f"<td class='main-cell'>{it['entry']:.2f}</td>"
            f"<td class='main-cell'>{it['cmp']:.2f}</td>"
            f"<td class='{t1_cls}'>{it['t1']:.2f}</td>"
            f"<td class='{t2_cls}'>{it['t2']:.2f}</td>"
            f"<td class='{t3_cls}'>{it['t3']:.2f}</td>"
            f"<td class='{sl_cls}'>{it['sl']:.2f}</td>"
            f"<td class='main-cell'><span class='{h['status_cls']}'>{h['status_txt']}</span></td>"
            f"</tr>"
            f"<tr class='reason-row'>"
            f"<td class='reason-cell' colspan='8'><span class='reason-tag'>Time ({it['tf_tag']}) & Reason ({it['side']}):</span> {it['reason']}</td>"
            f"</tr>"
        )
    return f"""
    <table class="sig-tbl">
        <thead>
            <tr>
                <th>{col_title}</th>
                <th>{entry_title}</th>
                <th>CMP</th>
                <th>T1</th>
                <th>T2</th>
                <th>T3</th>
                <th>SL</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """


st.sidebar.header("Scanner Controls")
refresh_sec = st.sidebar.slider("Auto-Refresh (sec)", min_value=30, max_value=60, value=30, step=5)
auto_refresh = st.sidebar.checkbox("Auto-Refresh ON", value=True)
stock_tf_filter = st.sidebar.selectbox("Stock Timeframe Filter", ["ALL (5m, 15m, 1D)", "5m", "15m", "1D"], index=0)

if st.sidebar.button("Refresh Now"):
    st.cache_data.clear()

st.title("🎯 ARVANO F&O + Gold/Silver + Active Stocks")
st.caption(f"F&O/Metals: 1-5m Only • Stocks: 5m / 15m / 1D • Auto-Refresh {refresh_sec}s • T1/T2/T3 = Green, SL = Red")

# 1. F&O + GOLD & SILVER (ONLY 1-5 MIN TRADES)
fno_buy, fno_sell = [], []
for idx_name, cfg in FNO_AND_METALS.items():
    picked = None
    for interval_try, period_try in [("1m", "2d"), ("5m", "5d")]:
        df_i = load_bars(cfg["ticker"], period=period_try, interval=interval_try, is_daily=False)
        if not df_i.empty:
            sig_i = evaluate_signal(
                df_i,
                idx_name,
                tf_tag="1-5m",
                strike_step=cfg["step"],
                is_index=cfg["is_index"],
                is_daily=False,
            )
            if sig_i:
                picked = sig_i
                break
    if picked:
        if picked["side"] == "BUY":
            fno_buy.append(picked)
        else:
            fno_sell.append(picked)

st.subheader("1. F&O & Gold/Silver — 1 to 5 Min Only (Nifty • Bank Nifty • Sensex • Gold • Silver)")
fno_html = '<div class="main-box">'
fno_html += '<div class="sec-hdr hdr-buy">▲ BUY (CALL / LONG • 1-5m)</div>'
if fno_buy:
    fno_html += build_table_html(fno_buy, "Asset / Strike", "Buy At")
else:
    fno_html += '<div class="empty-msg">Abhi 1-5m BUY side mein koi confirmed setup nahi hai.</div>'

fno_html += '<div class="sec-hdr hdr-sell">▼ SELL (PUT / SHORT • 1-5m)</div>'
if fno_sell:
    fno_html += build_table_html(fno_sell, "Asset / Strike", "Sell At")
else:
    fno_html += '<div class="empty-msg">Abhi 1-5m SELL side mein koi confirmed setup nahi hai.</div>'
fno_html += "</div>"
st.markdown(fno_html, unsafe_allow_html=True)

# 2. ACTIVE STOCKS (5m, 15m, AND 1D WITH TIME TAG)
stock_buy, stock_sell = [], []
prog = st.progress(0, text="Scanning Top 100 NSE (5m / 15m / 1D)...")

tf_specs = []
if stock_tf_filter in ("ALL (5m, 15m, 1D)", "5m"):
    tf_specs.append(("5m", "5d", "5m", False))
if stock_tf_filter in ("ALL (5m, 15m, 1D)", "15m"):
    tf_specs.append(("15m", "10d", "15m", False))
if stock_tf_filter in ("ALL (5m, 15m, 1D)", "1D"):
    tf_specs.append(("1d", "6mo", "1D", True))

for idx, sym in enumerate(TOP_100_NSE):
    s_name = sym.replace(".NS", "")
    best_sig = None
    for interval_s, period_s, tag_s, daily_flag in tf_specs:
        df_s = load_bars(sym, period=period_s, interval=interval_s, is_daily=daily_flag)
        if not df_s.empty:
            sig_s = evaluate_signal(
                df_s,
                s_name,
                tf_tag=tag_s,
                strike_step=None,
                is_index=False,
                is_daily=daily_flag,
            )
            if sig_s and (best_sig is None or sig_s["score"] > best_sig["score"]):
                best_sig = sig_s
    if best_sig:
        if best_sig["side"] == "BUY":
            stock_buy.append(best_sig)
        else:
            stock_sell.append(best_sig)
    prog.progress((idx + 1) / len(TOP_100_NSE), text=f"Scanning ({idx + 1}/{len(TOP_100_NSE)})...")
prog.empty()

stock_buy.sort(key=lambda x: x["score"], reverse=True)
stock_sell.sort(key=lambda x: x["score"], reverse=True)

st.subheader("2. Active Stocks — 5m / 15m / 1D (Pehle BUY • Neeche SELL)")
stk_html = '<div class="main-box">'
stk_html += f'<div class="sec-hdr hdr-buy">▲ BUY STOCKS — LENA HAI ({len(stock_buy)})</div>'
if stock_buy:
    stk_html += build_table_html(stock_buy, "Stock", "Buy At")
else:
    stk_html += '<div class="empty-msg">Abhi BUY side mein koi active stock nahi hai.</div>'

stk_html += f'<div class="sec-hdr hdr-sell">▼ SELL STOCKS — BECHNA HAI ({len(stock_sell)})</div>'
if stock_sell:
    stk_html += build_table_html(stock_sell, "Stock", "Sell At")
else:
    stk_html += '<div class="empty-msg">Abhi SELL side mein koi active stock nahi hai.</div>'
stk_html += "</div>"
st.markdown(stk_html, unsafe_allow_html=True)

if auto_refresh:
    time.sleep(refresh_sec)
    st.rerun()
