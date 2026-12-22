import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="QuantPulse Pro | Live Pressure Radar",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

IST = ZoneInfo("Asia/Kolkata")

# Strictly NIFTY 50 + BANK NIFTY + SENSEX unique constituents
NIFTY50 = [
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BEL", "BHARTIARTL",
    "BPCL", "BRITANNIA", "CIPLA", "COALINDIA", "DRREDDY",
    "EICHERMOT", "GRASIM", "HCLTECH", "HDFCBANK", "HDFCLIFE",
    "HEROMOTOCO", "HINDALCO", "HINDUNILVR", "ICICIBANK", "INDUSINDBK",
    "INFY", "ITC", "JSWSTEEL", "KOTAKBANK", "LT",
    "M&M", "MARUTI", "NESTLEIND", "NTPC", "ONGC",
    "POWERGRID", "RELIANCE", "SBILIFE", "SBIN", "SHRIRAMFIN",
    "SUNPHARMA", "TATACONSUM", "TATAMOTORS", "TATASTEEL", "TCS",
    "TECHM", "TITAN", "TRENT", "ULTRACEMCO", "WIPRO",
]

BANKNIFTY = [
    "AXISBANK", "AUBANK", "BANDHANBNK", "BANKBARODA", "FEDERALBNK",
    "HDFCBANK", "ICICIBANK", "IDFCFIRSTB", "INDUSINDBK", "KOTAKBANK",
    "PNB", "SBIN",
]

SENSEX = [
    "ASIANPAINT", "AXISBANK", "BAJFINANCE", "BAJAJFINSV", "BHARTIARTL",
    "HCLTECH", "HDFCBANK", "HINDUNILVR", "ICICIBANK", "INDUSINDBK",
    "INFY", "ITC", "JSWSTEEL", "KOTAKBANK", "LT",
    "M&M", "MARUTI", "NESTLEIND", "NTPC", "POWERGRID",
    "RELIANCE", "SBIN", "SUNPHARMA", "TATAMOTORS", "TATASTEEL",
    "TCS", "TECHM", "TITAN", "ULTRACEMCO", "ZOMATO",
]

UNIVERSE = sorted(set(NIFTY50) | set(BANKNIFTY) | set(SENSEX))

# Approximate index weightage multipliers for more accurate Market Move bias
WEIGHTS = {
    "HDFCBANK": 12.0, "RELIANCE": 9.0, "ICICIBANK": 8.0, "INFY": 6.0, "TCS": 4.0,
    "ITC": 4.0, "LT": 4.0, "BHARTIARTL": 4.0, "SBIN": 3.5, "AXISBANK": 3.5,
    "KOTAKBANK": 3.0, "M&M": 2.5, "HINDUNILVR": 2.5, "BAJFINANCE": 2.2, "MARUTI": 2.0,
    "SUNPHARMA": 2.0, "NTPC": 1.8, "TATAMOTORS": 1.8, "HCLTECH": 1.8, "TITAN": 1.5,
    "POWERGRID": 1.5, "ULTRACEMCO": 1.4, "ASIANPAINT": 1.3, "TATASTEEL": 1.3, "BAJAJFINSV": 1.2,
    "TRENT": 1.2, "ONGC": 1.2, "COALINDIA": 1.2, "ADANIPORTS": 1.1, "ADANIENT": 1.1,
    "JSWSTEEL": 1.1, "GRASIM": 1.1, "TECHM": 1.0, "HINDALCO": 1.0, "CIPLA": 1.0,
    "INDUSINDBK": 1.0, "BEL": 1.0, "DRREDDY": 1.0, "WIPRO": 0.9, "EICHERMOT": 0.9,
    "BAJAJ-AUTO": 0.9, "APOLLOHOSP": 0.8, "BRITANNIA": 0.8, "NESTLEIND": 0.8,
    "BANKBARODA": 0.8, "PNB": 0.8, "FEDERALBNK": 0.7, "IDFCFIRSTB": 0.7, "AUBANK": 0.7,
}

# CSS: Kills Streamlit fade/flicker on refresh + responsive bigger dynamic cards
st.markdown("""
<style>
/* Completely remove light/dark dimming flicker during background rerun */
[data-stale="true"],
div[data-testid="stAppViewBlockContainer"][data-stale="true"],
div[data-testid="element-container"][data-stale="true"],
.stMarkdown, .stMarkdown > div {
    opacity: 1 !important;
    filter: none !important;
    transition: none !important;
    animation: none !important;
}
div[data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; }

.block-container { padding-top: 2.8rem !important; padding-bottom: 1.5rem; max-width: 1520px; }
@media (min-width: 768px) { .block-container { padding-top: 1.5rem !important; } }
div[data-testid="stVerticalBlock"] > div { gap: 0.4rem; }

/* Top 4 Summary Boxes */
.top-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 12px; }
@media (max-width: 900px) { .top-grid { grid-template-columns: repeat(2, 1fr); } }
.box {
    border-radius: 10px;
    padding: 13px 15px;
    background: #11161d;
    border: 1px solid #26303d;
    color: #f1f5f9;
}
.box-green { background: linear-gradient(135deg, #063d29, #0b5e3f); border-color: #16a34a; }
.box-red { background: linear-gradient(135deg, #4f121e, #7c1d2f); border-color: #ef4444; }
.box-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.6px; opacity: 0.85; }
.box-val { font-size: 20px; font-weight: 800; line-height: 1.25; margin-top: 3px; }
.box-sub { font-size: 11.5px; opacity: 0.9; margin-top: 3px; }

/* Dynamic Ranked Stock Cards (bigger at rank #1, tapering down to #10) */
.card {
    border-radius: 8px;
    margin-bottom: 6px;
    color: #f1f5f9;
    font-variant-numeric: tabular-nums;
    border-left: 4px solid transparent;
    background: #141a22;
}
.card-buy { background: linear-gradient(90deg, rgba(16, 185, 129, 0.22), rgba(16, 185, 129, 0.08)); border-left-color: #10b981; }
.card-sell { background: linear-gradient(90deg, rgba(239, 68, 68, 0.22), rgba(239, 68, 68, 0.08)); border-left-color: #ef4444; }

.card-row1 {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
}
.card-row2 {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 5px;
    opacity: 0.92;
    font-size: 11.5px;
    flex-wrap: wrap;
    gap: 6px;
}
.rank-badge {
    display: inline-block;
    min-width: 22px;
    padding: 1px 5px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 800;
    margin-right: 5px;
    text-align: center;
    background: rgba(255, 255, 255, 0.14);
}
.pos { color: #34d399; font-weight: 700; }
.neg { color: #f87171; font-weight: 700; }
.vol-tag { color: #93c5fd; font-weight: 700; }
.bar-wrap {
    width: 100%;
    height: 4px;
    background: rgba(255, 255, 255, 0.12);
    border-radius: 2px;
    margin-top: 5px;
    overflow: hidden;
    display: flex;
}
.bar-b { background: #10b981; height: 100%; }
.bar-s { background: #ef4444; height: 100%; }
</style>
""", unsafe_allow_html=True)


def fmt_qty(n: float) -> str:
    n = float(n or 0)
    if n >= 10_000_000:
        return f"{n / 10_000_000:.2f}Cr"
    if n >= 100_000:
        return f"{n / 100_000:.2f}L"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{int(n)}"


def fetch_all() -> pd.DataFrame:
    tickers = [f"{s}.NS" for s in UNIVERSE]
    try:
        # Single parallel batch call (much faster than per-stock Ticker.history loop)
        raw = yf.download(
            tickers=tickers,
            period="2d",
            interval="5m",
            group_by="ticker",
            prepost=True,
            threads=True,
            progress=False,
        )
    except Exception:
        return pd.DataFrame()

    if raw is None or raw.empty:
        return pd.DataFrame()

    rows = []
    for sym in UNIVERSE:
        tkr = f"{sym}.NS"
        try:
            hist = raw[tkr].dropna(subset=["Close"])
            if hist.empty:
                continue

            dates = hist.index.tz_convert(IST).date if hist.index.tz is not None else hist.index.date
            latest_date = dates[-1]
            today_df = hist[dates == latest_date]
            prev_df = hist[dates < latest_date]

            prev_close = float(prev_df["Close"].iloc[-1]) if not prev_df.empty else float(today_df["Open"].iloc[0])
            ltp = float(today_df["Close"].iloc[-1])
            pct = ((ltp - prev_close) / prev_close) * 100 if prev_close > 0 else 0.0

            high = today_df["High"].astype(float)
            low = today_df["Low"].astype(float)
            close = today_df["Close"].astype(float)
            vol = today_df["Volume"].astype(float).fillna(0)

            rng = (high - low).replace(0, float("nan"))
            buy_share = ((close - low) / rng).clip(0.0, 1.0).fillna(0.5)
            sell_share = 1.0 - buy_share

            buy_vol = float((vol * buy_share).sum())
            sell_vol = float((vol * sell_share).sum())
            total_vol = buy_vol + sell_vol

            if total_vol > 0:
                buy_pct = (buy_vol / total_vol) * 100
                sell_pct = (sell_vol / total_vol) * 100
            else:
                buy_pct = 50.0 + max(-40.0, min(40.0, pct * 10))
                sell_pct = 100.0 - buy_pct

            net_pressure = buy_vol - sell_vol
            wt = WEIGHTS.get(sym, 0.7)
            rows.append({
                "symbol": sym,
                "ltp": ltp,
                "pct": pct,
                "buy_q": buy_vol,
                "sell_q": sell_vol,
                "total_vol": total_vol,
                "buy_pct": buy_pct,
                "sell_pct": sell_pct,
                "net_pressure": net_pressure,
                "weighted_score": (buy_pct - 50.0) * wt,
            })
        except Exception:
            continue

    return pd.DataFrame(rows)


# Background daemon thread + immediate initial load so app opens fast without reload loop
@st.cache_resource
def get_live_store():
    initial_df = fetch_all()
    store = {
        "df": initial_df,
        "updated_at": datetime.now(IST) if not initial_df.empty else None,
        "started": True,
    }

    def worker():
        while True:
            time.sleep(5)
            try:
                new_df = fetch_all()
                if not new_df.empty:
                    store["df"] = new_df
                    store["updated_at"] = datetime.now(IST)
            except Exception:
                pass

    th = threading.Thread(target=worker, daemon=True)
    th.start()
    return store


def render_ranked_cards(df_subset: pd.DataFrame, side: str) -> str:
    cls = "card-buy" if side == "BUY" else "card-sell"
    out = []
    for idx, r in enumerate(df_subset.itertuples(index=False)):
        # Rank 0 (highest pressure) = biggest card; tapers smoothly down to Rank 9
        pad_v = max(8, 22 - idx * 1.5)
        pad_h = max(10, 16 - idx * 0.5)
        sym_size = max(13.0, 19.0 - idx * 0.65)
        price_size = max(12.5, 17.5 - idx * 0.55)
        meta_size = max(10.5, 12.5 - idx * 0.2)

        p_cls = "pos" if r.pct >= 0 else "neg"
        b_w = max(0.0, min(100.0, r.buy_pct))
        s_w = 100.0 - b_w

        out.append(
            f'<div class="card {cls}" style="padding:{pad_v:.1f}px {pad_h:.1f}px;">'
            f'  <div class="card-row1">'
            f'    <div style="font-size:{sym_size:.1f}px;font-weight:800;">'
            f'      <span class="rank-badge">#{idx + 1}</span>{r.symbol}'
            f'    </div>'
            f'    <div style="font-size:{price_size:.1f}px;font-weight:700;">'
            f'      ₹{r.ltp:,.2f} &nbsp;<span class="{p_cls}">{r.pct:+.2f}%</span>'
            f'    </div>'
            f'  </div>'
            f'  <div class="card-row2" style="font-size:{meta_size:.1f}px;">'
            f'    <span>Buyers: <b class="pos">{fmt_qty(r.buy_q)}</b> ({r.buy_pct:.0f}%)</span>'
            f'    <span>Sellers: <b class="neg">{fmt_qty(r.sell_q)}</b> ({r.sell_pct:.0f}%)</span>'
            f'    <span>Vol: <b class="vol-tag">{fmt_qty(r.total_vol)}</b></span>'
            f'  </div>'
            f'  <div class="bar-wrap">'
            f'    <div class="bar-b" style="width:{b_w:.1f}%;"></div>'
            f'    <div class="bar-s" style="width:{s_w:.1f}%;"></div>'
            f'  </div>'
            f'</div>'
        )
    return "\n".join(out)


store = get_live_store()


@st.fragment(run_every=1)
def live_board():
    now_ist = datetime.now(IST)
    df = store["df"]
    updated_at = store["updated_at"]

    if df.empty:
        st.markdown("### ⚡ QUANTPULSE PRO")
        st.info("Live market data load ho raha hai...")
        return

    n_buy = len(df[df["buy_q"] > df["sell_q"]])
    n_sell = len(df[df["sell_q"] > df["buy_q"]])
    tot_buy_q = df["buy_q"].sum()
    tot_sell_q = df["sell_q"].sum()
    wt_score = df["weighted_score"].sum()

    # Weightage-adjusted Market Move bias
    if wt_score > 15 and n_buy >= n_sell:
        bias_text, bias_cls = "UPSIDE ▲", "box-green"
    elif wt_score < -15 and n_sell >= n_buy:
        bias_text, bias_cls = "DOWNSIDE ▼", "box-red"
    elif wt_score > 0:
        bias_text, bias_cls = "MILD UPSIDE ▲", "box-green"
    elif wt_score < 0:
        bias_text, bias_cls = "MILD DOWNSIDE ▼", "box-red"
    else:
        bias_text, bias_cls = "SIDEWAYS ◆", "box"

    max_buyer = df.loc[df["buy_q"].idxmax()]
    max_seller = df.loc[df["sell_q"].idxmax()]

    top10_buy = df.sort_values(["net_pressure", "buy_pct"], ascending=[False, False]).head(10)
    top10_sell = df.sort_values(["net_pressure", "sell_pct"], ascending=[True, False]).head(10)

    sync_str = updated_at.strftime("%H:%M:%S") if updated_at else "--:--:--"

    c_title, c_time = st.columns([3, 1])
    c_title.markdown("### ⚡ QUANTPULSE PRO")
    c_time.markdown(
        f"<div style='text-align:right;font-size:12px;opacity:0.9;padding-top:10px;'>"
        f"<span style='color:#34d399;'>● LIVE</span> · {now_ist.strftime('%H:%M:%S')} "
        f"<span style='opacity:0.65;'>(Sync {sync_str})</span></div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="top-grid">
            <div class="box {bias_cls}">
                <div class="box-label">Market Move (Wt)</div>
                <div class="box-val">{bias_text}</div>
                <div class="box-sub">B: {fmt_qty(tot_buy_q)} · S: {fmt_qty(tot_sell_q)}</div>
            </div>
            <div class="box">
                <div class="box-label">Stocks Count</div>
                <div class="box-val"><span class="pos">{n_buy} BUY</span> | <span class="neg">{n_sell} SELL</span></div>
                <div class="box-sub">Tracked: {len(df)} (Nifty/BN/Sensex)</div>
            </div>
            <div class="box box-green">
                <div class="box-label">Max Buyers</div>
                <div class="box-val">{max_buyer['symbol']} · {fmt_qty(max_buyer['buy_q'])}</div>
                <div class="box-sub">₹{max_buyer['ltp']:,.2f} ({max_buyer['pct']:+.2f}%) · Vol: {fmt_qty(max_buyer['total_vol'])}</div>
            </div>
            <div class="box box-red">
                <div class="box-label">Max Sellers</div>
                <div class="box-val">{max_seller['symbol']} · {fmt_qty(max_seller['sell_q'])}</div>
                <div class="box-sub">₹{max_seller['ltp']:,.2f} ({max_seller['pct']:+.2f}%) · Vol: {fmt_qty(max_seller['total_vol'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        st.markdown("#### 🟢 TOP 10 HIGH BUYING PRESSURE")
        st.markdown(render_ranked_cards(top10_buy, "BUY"), unsafe_allow_html=True)
    with right:
        st.markdown("#### 🔴 TOP 10 HIGH SELLING PRESSURE")
        st.markdown(render_ranked_cards(top10_sell, "SELL"), unsafe_allow_html=True)


live_board()
