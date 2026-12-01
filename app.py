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


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)

    d = d.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(d) < 60:
        return pd.DataFrame()

    close = d["Close"].astype(float)
    high = d["High"].astype(float)
    low = d["Low"].astype(float)
    vol = d["Volume"].fillna(0).astype(float) if "Volume" in d.columns else pd.Series(0.0, index=d.index)

    d["ema20"] = close.ewm(span=20, adjust=False).mean()
    d["ema50"] = close.ewm(span=50, adjust=False).mean()

    tp = (high + low + close) / 3.0
    if vol.sum() > 0:
        day_key = d.index.date
        pv_cum = (tp * vol).groupby(day_key).cumsum()
        v_cum = vol.groupby(day_key).cumsum().replace(0, np.nan)
        d["vwap"] = (pv_cum / v_cum).ffill().fillna(close.ewm(span=20, adjust=False).mean())
        d["vol_ma15"] = vol.rolling(15).mean().fillna(0.0)
    else:
        d["vwap"] = close.ewm(span=20, adjust=False).mean()
        d["vol_ma15"] = 0.0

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

    d["swing_low_prev"] = low.shift(4).rolling(5).min()
    d["swing_low_curr"] = low.rolling(4).min()
    d["swing_high_prev"] = high.shift(4).rolling(5).max()
    d["swing_high_curr"] = high.rolling(4).max()
    d["hh12"] = high.shift(1).rolling(12).max()
    d["ll12"] = low.shift(1).rolling(12).min()

    return d.dropna(subset=["ema50", "atr14", "hh12", "ll12"])


def get_htf_bias(d: pd.DataFrame) -> str:
    # 15m / 1h equivalent trend filter using slower EMA & VWAP slope
    last = d.iloc[-1]
    c = float(last["Close"])
    e20 = float(last["ema20"])
    e50 = float(last["ema50"])
    vwap = float(last["vwap"])
    if c > vwap and e20 >= e50 * 0.998:
        return "BUY"
    if c < vwap and e20 <= e50 * 1.002:
        return "SELL"
    return "NEUTRAL"


def detect_high_prob_setup(d: pd.DataFrame) -> tuple[str | None, str | None]:
    last = d.iloc[-1]
    prev = d.iloc[-2]

    o = float(last["Open"])
    h = float(last["High"])
    l = float(last["Low"])
    c = float(last["Close"])
    e20 = float(last["ema20"])
    vwap = float(last["vwap"])
    hh12 = float(last["hh12"])
    ll12 = float(last["ll12"])

    body = abs(c - o)
    lower_wick = min(o, c) - l
    upper_wick = h - max(o, c)

    # Pullback & Rejection on EMA20 / VWAP (high win-rate entry, false breakout se bachav)
    touched_bull_zone = (l <= e20 * 1.002) or (l <= vwap * 1.002)
    bull_rejection = (c > o) and (lower_wick >= body * 0.6) and (c > e20) and (c > vwap)
    bull_hl = float(last["swing_low_curr"]) > float(last["swing_low_prev"]) and c > float(prev["High"]) and c > vwap
    bull_retest = (c > hh12) and (c > o) and (c > vwap)

    if touched_bull_zone and bull_rejection:
        return "BUY", "EMA20/VWAP Pullback Hammer"
    if bull_hl:
        return "BUY", "Higher-Low Trend Continuation"
    if bull_retest:
        return "BUY", f"Confirmed Breakout (>{hh12:.2f})"

    touched_bear_zone = (h >= e20 * 0.998) or (h >= vwap * 0.998)
    bear_rejection = (c < o) and (upper_wick >= body * 0.6) and (c < e20) and (c < vwap)
    bear_lh = float(last["swing_high_curr"]) < float(last["swing_high_prev"]) and c < float(prev["Low"]) and c < vwap
    bear_retest = (c < ll12) and (c < o) and (c < vwap)

    if touched_bear_zone and bear_rejection:
        return "SELL", "EMA20/VWAP Rejection Shooting Star"
    if bear_lh:
        return "SELL", "Lower-High Downtrend Continuation"
    if bear_retest:
        return "SELL", f"Confirmed Breakdown (<{ll12:.2f})"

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


def evaluate_trade(
    d: pd.DataFrame, name: str, tf: str, strike_step: int | None = None, is_index: bool = False
) -> dict | None:
    last = d.iloc[-1]
    price = float(last["Close"])
    vwap = float(last["vwap"])
    rsi = float(last["rsi14"])
    adx = float(last["adx14"])
    atr = float(last["atr14"])
    atr_pct = float(last["atr_pct"])

    bias = get_htf_bias(d)
    setup_side, setup_name = detect_high_prob_setup(d)

    vol_ratio = 1.0
    vol_ok = True
    if not is_index and float(last["vol_ma15"]) > 0 and "Volume" in d.columns:
        vol_ratio = float(last["Volume"]) / float(last["vol_ma15"])
        vol_ok = vol_ratio >= 0.9

    buy_ok = (
        (bias == "BUY")
        and (setup_side == "BUY")
        and (48 <= rsi <= 70)
        and (adx >= 20)
        and vol_ok
    )
    sell_ok = (
        (bias == "SELL")
        and (setup_side == "SELL")
        and (30 <= rsi <= 52)
        and (adx >= 20)
        and vol_ok
    )

    # Profit-favorable SL & Targets (1:1 T1, 1:2 T2, 1:3 T3 with 1.4x ATR SL cushion)
    sl_mult = 1.35 if tf == "5m" else 1.45
    t1_mult = sl_mult * 1.0
    t2_mult = sl_mult * 2.0
    t3_mult = sl_mult * 3.0

    if buy_ok:
        side = "BUY"
        label = f"{name} ({pick_strike(price, strike_step, 'BUY')})" if strike_step else name
        entry = price
        sl = max(0.0, entry - sl_mult * atr)
        t1 = entry + t1_mult * atr
        t2 = entry + t2_mult * atr
        t3 = entry + t3_mult * atr
        vol_part = f" | Vol {vol_ratio:.1f}x" if not is_index else ""
        reason = f"{setup_name} | VWAP {vwap:.2f}, RSI {rsi:.1f}, ADX {adx:.1f}{vol_part}"
    elif sell_ok:
        side = "SELL"
        label = f"{name} ({pick_strike(price, strike_step, 'SELL')})" if strike_step else name
        entry = price
        sl = entry + sl_mult * atr
        t1 = max(0.0, entry - t1_mult * atr)
        t2 = max(0.0, entry - t2_mult * atr)
        t3 = max(0.0, entry - t3_mult * atr)
        vol_part = f" | Vol {vol_ratio:.1f}x" if not is_index else ""
        reason = f"{setup_name} | VWAP {vwap:.2f}, RSI {rsi:.1f}, ADX {adx:.1f}{vol_part}"
    else:
        return None

    lock_key = f"profit_lock_{tf}_{name}"
    if lock_key not in st.session_state or st.session_state[lock_key]["side"] != side:
        st.session_state[lock_key] = {
            "side": side,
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
        side=side,
        sl=locked["sl"],
        t1=locked["t1"],
        t2=locked["t2"],
        t3=locked["t3"],
    )

    return {
        "name": name,
        "label": label,
        "is_index": is_index,
        "side": side,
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
def load_data(ticker: str, period: str = "5d", interval: str = "15m") -> pd.DataFrame:
    try:
        raw = yf.download(ticker, period=period, interval=interval, progress=False, threads=False)
        if raw is None or raw.empty:
            return pd.DataFrame()
        return add_indicators(raw)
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
            f"<td class='main-cell col-name'>{it['label']}</td>"
            f"<td class='main-cell'>{it['entry']:.2f}</td>"
            f"<td class='main-cell'>{it['cmp']:.2f}</td>"
            f"<td class='{t1_cls}'>{it['t1']:.2f}</td>"
            f"<td class='{t2_cls}'>{it['t2']:.2f}</td>"
            f"<td class='{t3_cls}'>{it['t3']:.2f}</td>"
            f"<td class='{sl_cls}'>{it['sl']:.2f}</td>"
            f"<td class='main-cell'><span class='{h['status_cls']}'>{h['status_txt']}</span></td>"
            f"</tr>"
            f"<tr class='reason-row'>"
            f"<td class='reason-cell' colspan='8'><span class='reason-tag'>Kyun chala ({it['side']}):</span> {it['reason']}</td>"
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
tf = st.sidebar.selectbox("Timeframe", ["5m", "15m"], index=1)
period_map = {"5m": "5d", "15m": "10d"}

if st.sidebar.button("Refresh Now"):
    st.cache_data.clear()

st.title("🎯 ARVANO F&O + Gold/Silver + Active Stocks")
st.caption(f"{tf} • Auto-Refresh {refresh_sec}s • T1/T2/T3 Hit = Green, SL Hit = Red • Pullback + 1:2/1:3 RR")

# 1. F&O + GOLD & SILVER SINGLE BOX
fno_buy, fno_sell = [], []
for idx_name, cfg in FNO_AND_METALS.items():
    df_i = load_data(cfg["ticker"], period=period_map[tf], interval=tf)
    if not df_i.empty:
        sig_i = evaluate_trade(df_i, idx_name, tf=tf, strike_step=cfg["step"], is_index=cfg["is_index"])
        if sig_i:
            if sig_i["side"] == "BUY":
                fno_buy.append(sig_i)
            else:
                fno_sell.append(sig_i)

st.subheader("1. F&O & Gold/Silver (Nifty • Bank Nifty • Sensex • Gold • Silver)")
fno_html = '<div class="main-box">'
fno_html += '<div class="sec-hdr hdr-buy">▲ BUY (CALL / LONG)</div>'
if fno_buy:
    fno_html += build_table_html(fno_buy, "Asset / Strike", "Buy At")
else:
    fno_html += '<div class="empty-msg">Abhi BUY side mein koi active setup nahi hai.</div>'

fno_html += '<div class="sec-hdr hdr-sell">▼ SELL (PUT / SHORT)</div>'
if fno_sell:
    fno_html += build_table_html(fno_sell, "Asset / Strike", "Sell At")
else:
    fno_html += '<div class="empty-msg">Abhi SELL side mein koi active setup nahi hai.</div>'
fno_html += "</div>"
st.markdown(fno_html, unsafe_allow_html=True)

# 2. ACTIVE STOCKS SINGLE BOX (PEHLE BUY, NEECHE SELL)
stock_buy, stock_sell = [], []
prog = st.progress(0, text="Scanning Top 100 NSE...")
for idx, sym in enumerate(TOP_100_NSE):
    df_s = load_data(sym, period=period_map[tf], interval=tf)
    if not df_s.empty:
        s_name = sym.replace(".NS", "")
        sig_s = evaluate_trade(df_s, s_name, tf=tf, strike_step=None, is_index=False)
        if sig_s:
            if sig_s["side"] == "BUY":
                stock_buy.append(sig_s)
            else:
                stock_sell.append(sig_s)
    prog.progress((idx + 1) / len(TOP_100_NSE), text=f"Scanning ({idx + 1}/{len(TOP_100_NSE)})...")
prog.empty()

stock_buy.sort(key=lambda x: x["score"], reverse=True)
stock_sell.sort(key=lambda x: x["score"], reverse=True)

st.subheader("2. Active Stocks (Pehle BUY • Neeche SELL)")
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
    
