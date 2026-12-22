from concurrent.futures import ThreadPoolExecutor, as_completed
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

st.markdown("""
<style>
.block-container { padding-top: 3.2rem !important; padding-bottom: 1.5rem; max-width: 1500px; }
@media (min-width: 768px) { .block-container { padding-top: 1.8rem !important; } }

div[data-testid="stVerticalBlock"] > div { gap: 0.45rem; }
.top-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 10px; }
@media (max-width: 900px) { .top-grid { grid-template-columns: repeat(2, 1fr); } }
.box {
    border-radius: 8px;
    padding: 10px 12px;
    background: #11161d;
    border: 1px solid #26303d;
    color: #f1f5f9;
}
.box-green { background: linear-gradient(135deg, #063d29, #0b5e3f); border-color: #16a34a; }
.box-red { background: linear-gradient(135deg, #4f121e, #7c1d2f); border-color: #ef4444; }
.box-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.85; }
.box-val { font-size: 18px; font-weight: 800; line-height: 1.25; margin-top: 2px; }
.box-sub { font-size: 11px; opacity: 0.9; margin-top: 2px; }

.strip {
    display: grid;
    grid-template-columns: 1.25fr 0.95fr 0.75fr 0.9fr 0.9fr 0.65fr;
    align-items: center;
    padding: 6px 8px;
    margin-bottom: 4px;
    border-radius: 6px;
    font-size: 12px;
    font-variant-numeric: tabular-nums;
    border-left: 4px solid transparent;
}
.strip-buy { background: rgba(16, 185, 129, 0.13); border-left-color: #10b981; }
.strip-sell { background: rgba(239, 68, 68, 0.13); border-left-color: #ef4444; }
.strip-hdr {
    display: grid;
    grid-template-columns: 1.25fr 0.95fr 0.75fr 0.9fr 0.9fr 0.65fr;
    padding: 4px 8px;
    font-size: 10.5px;
    font-weight: 700;
    opacity: 0.7;
    text-transform: uppercase;
}
.sym { font-weight: 800; }
.num-r { text-align: right; }
.pos { color: #34d399; font-weight: 700; }
.neg { color: #f87171; font-weight: 700; }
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


def fetch_one(sym: str) -> dict | None:
    try:
        t = yf.Ticker(f"{sym}.NS")
        hist = t.history(period="2d", interval="5m", prepost=True)
        if hist is None or hist.empty:
            hist = t.history(period="5d", interval="15m")
        if hist is None or hist.empty:
            return None

        # Separate today's candles vs previous close
        dates = hist.index.tz_convert(IST).date if hist.index.tz is not None else hist.index.date
        latest_date = dates[-1]
        today_df = hist[dates == latest_date]
        prev_df = hist[dates < latest_date]

        if not prev_df.empty:
            prev_close = float(prev_df["Close"].iloc[-1])
        else:
            prev_close = float(today_df["Open"].iloc[0])

        ltp = float(today_df["Close"].iloc[-1])
        pct = ((ltp - prev_close) / prev_close) * 100 if prev_close > 0 else 0.0

        # Estimate buying vs selling pressure from intraday candle position & volume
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
        return {
            "symbol": sym,
            "ltp": ltp,
            "pct": pct,
            "buy_q": buy_vol,
            "sell_q": sell_vol,
            "buy_pct": buy_pct,
            "sell_pct": sell_pct,
            "net_pressure": net_pressure,
        }
    except Exception:
        return None


def fetch_all() -> pd.DataFrame:
    rows = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(fetch_one, s) for s in UNIVERSE]
        for fut in as_completed(futures):
            res = fut.result()
            if res is not None:
                rows.append(res)
    return pd.DataFrame(rows)


def render_table(df_subset: pd.DataFrame, side: str) -> str:
    cls = "strip-buy" if side == "BUY" else "strip-sell"
    lines = [
        '<div class="strip-hdr">'
        '<div>Stock</div>'
        '<div class="num-r">LTP</div>'
        '<div class="num-r">% Chg</div>'
        '<div class="num-r">Buyers</div>'
        '<div class="num-r">Sellers</div>'
        '<div class="num-r">B% / S%</div>'
        '</div>'
    ]
    for r in df_subset.itertuples(index=False):
        p_cls = "pos" if r.pct >= 0 else "neg"
        bs = f"{r.buy_pct:.0f}/{r.sell_pct:.0f}" if side == "BUY" else f"{r.sell_pct:.0f}/{r.buy_pct:.0f}"
        lines.append(
            f'<div class="strip {cls}">'
            f'<div class="sym">{r.symbol}</div>'
            f'<div class="num-r">₹{r.ltp:,.2f}</div>'
            f'<div class="num-r {p_cls}">{r.pct:+.2f}%</div>'
            f'<div class="num-r pos">{fmt_qty(r.buy_q)}</div>'
            f'<div class="num-r neg">{fmt_qty(r.sell_q)}</div>'
            f'<div class="num-r"><b>{bs}%</b></div>'
            f'</div>'
        )
    return "\n".join(lines)


@st.fragment(run_every=10)
def live_board():
    now_ist = datetime.now(IST)
    df = fetch_all()

    if df.empty:
        st.warning("Market data abhi load nahi hua, 10 second mein retry hoga...")
        return

    n_buy = len(df[df["buy_q"] > df["sell_q"]])
    n_sell = len(df[df["sell_q"] > df["buy_q"]])
    tot_buy_q = df["buy_q"].sum()
    tot_sell_q = df["sell_q"].sum()

    if n_buy > n_sell and tot_buy_q >= tot_sell_q:
        bias_text, bias_cls = "UPSIDE ▲", "box-green"
    elif n_sell > n_buy and tot_sell_q >= tot_buy_q:
        bias_text, bias_cls = "DOWNSIDE ▼", "box-red"
    elif n_buy > n_sell:
        bias_text, bias_cls = "MILD UPSIDE ▲", "box-green"
    elif n_sell > n_buy:
        bias_text, bias_cls = "MILD DOWNSIDE ▼", "box-red"
    else:
        bias_text, bias_cls = "SIDEWAYS ◆", "box"

    max_buyer = df.loc[df["buy_q"].idxmax()]
    max_seller = df.loc[df["sell_q"].idxmax()]

    top10_buy = df.sort_values(["net_pressure", "buy_pct"], ascending=[False, False]).head(10)
    top10_sell = df.sort_values(["net_pressure", "sell_pct"], ascending=[True, False]).head(10)

    c_title, c_time = st.columns([3, 1])
    c_title.markdown("### ⚡ QUANTPULSE PRO")
    c_time.markdown(
        f"<div style='text-align:right;font-size:12px;opacity:0.85;padding-top:10px;'>"
        f"● LIVE · {now_ist.strftime('%H:%M:%S')}</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="top-grid">
            <div class="box {bias_cls}">
                <div class="box-label">Market Move</div>
                <div class="box-val">{bias_text}</div>
                <div class="box-sub">B: {fmt_qty(tot_buy_q)} · S: {fmt_qty(tot_sell_q)}</div>
            </div>
            <div class="box">
                <div class="box-label">Stocks Count</div>
                <div class="box-val"><span class="pos">{n_buy} BUY</span> | <span class="neg">{n_sell} SELL</span></div>
                <div class="box-sub">Tracked: {len(df)}</div>
            </div>
            <div class="box box-green">
                <div class="box-label">Max Buyers</div>
                <div class="box-val">{max_buyer['symbol']} · {fmt_qty(max_buyer['buy_q'])}</div>
                <div class="box-sub">₹{max_buyer['ltp']:,.2f} ({max_buyer['pct']:+.2f}%) · S: {fmt_qty(max_buyer['sell_q'])}</div>
            </div>
            <div class="box box-red">
                <div class="box-label">Max Sellers</div>
                <div class="box-val">{max_seller['symbol']} · {fmt_qty(max_seller['sell_q'])}</div>
                <div class="box-sub">₹{max_seller['ltp']:,.2f} ({max_seller['pct']:+.2f}%) · B: {fmt_qty(max_seller['buy_q'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        st.markdown("#### 🟢 TOP 10 BUYING PRESSURE")
        st.markdown(render_table(top10_buy, "BUY"), unsafe_allow_html=True)
    with right:
        st.markdown("#### 🔴 TOP 10 SELLING PRESSURE")
        st.markdown(render_table(top10_sell, "SELL"), unsafe_allow_html=True)


live_board()
