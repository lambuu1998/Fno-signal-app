import gzip
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="QuantPulse Pro | Live Pressure Radar",
    page_icon="⚡",
    layout="wide",
)

IST = ZoneInfo("Asia/Kolkata")
MASTER_URL = "https://assets.upstox.com/market-quote/instruments/exchange/complete.json.gz"
QUOTE_URL = "https://api.upstox.com/v2/market-quote/quotes"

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
.block-container { padding-top: 0.7rem; padding-bottom: 1rem; max-width: 1500px; }
div[data-testid="stVerticalBlock"] > div { gap: 0.45rem; }
.top-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 8px; }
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
.box-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.8; }
.box-val { font-size: 20px; font-weight: 800; line-height: 1.25; margin-top: 2px; }
.box-sub { font-size: 11.5px; opacity: 0.9; margin-top: 2px; }

.strip {
    display: grid;
    grid-template-columns: 1.25fr 0.95fr 0.75fr 0.9fr 0.9fr 0.65fr;
    align-items: center;
    padding: 6px 10px;
    margin-bottom: 4px;
    border-radius: 6px;
    font-size: 12.5px;
    font-variant-numeric: tabular-nums;
    border-left: 4px solid transparent;
}
.strip-buy { background: rgba(16, 185, 129, 0.13); border-left-color: #10b981; }
.strip-sell { background: rgba(239, 68, 68, 0.13); border-left-color: #ef4444; }
.strip-hdr {
    display: grid;
    grid-template-columns: 1.25fr 0.95fr 0.75fr 0.9fr 0.9fr 0.65fr;
    padding: 4px 10px;
    font-size: 11px;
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

with st.sidebar:
    st.subheader("Upstox Live Connection")
    token = st.text_input("Upstox Access Token", type="password", help="Read-only token paste karein.")
    refresh_sec = st.selectbox("Background refresh (sec)", [2, 3, 5], index=0)
    st.caption("Universe: Nifty 50 + Bank Nifty + Sensex (unique stocks only)")
    st.caption(f"Total tracked stocks: {len(UNIVERSE)}")


@st.cache_data(ttl=86400)
def load_instrument_keys(symbols: tuple[str, ...]) -> dict[str, str]:
    r = requests.get(MASTER_URL, timeout=30)
    r.raise_for_status()
    raw = json.loads(gzip.decompress(r.content))
    df = pd.DataFrame(raw)
    eq = df[(df["segment"] == "NSE_EQ") & (df["instrument_type"] == "EQ")]
    eq = eq.drop_duplicates("trading_symbol").set_index("trading_symbol")
    mapping = {}
    for sym in symbols:
        if sym in eq.index:
            val = eq.loc[sym, "instrument_key"]
            if isinstance(val, pd.Series):
                val = val.iloc[0]
            mapping[sym] = str(val)
    return mapping


def fmt_qty(n: float) -> str:
    n = float(n or 0)
    if n >= 10_000_000:
        return f"{n / 10_000_000:.2f}Cr"
    if n >= 100_000:
        return f"{n / 100_000:.2f}L"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{int(n)}"


def fetch_quotes(key_map: dict[str, str], access_token: str) -> pd.DataFrame:
    keys = list(key_map.values())
    inv = {v: k for k, v in key_map.items()}
    rows = []

    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token}",
    }

    # Upstox allows up to ~500 keys per call; chunk by 100 to stay safe
    for i in range(0, len(keys), 100):
        chunk = keys[i : i + 100]
        r = requests.get(
            QUOTE_URL,
            headers=headers,
            params={"instrument_key": ",".join(chunk)},
            timeout=10,
        )
        if r.status_code == 401:
            raise RuntimeError("Upstox token invalid ya expire ho gaya hai.")
        r.raise_for_status()
        payload = r.json()
        if payload.get("status") != "success":
            raise RuntimeError(f"API error: {payload}")
        data = payload.get("data", {})

        for k, v in data.items():
            inst_key = v.get("instrument_token") or k.replace(":", "|")
            sym = inv.get(inst_key) or v.get("symbol") or k.split(":")[-1]
            ltp = float(v.get("last_price") or 0)
            ohlc = v.get("ohlc") or {}
            prev_close = float(ohlc.get("close") or 0)
            net_chg = float(v.get("net_change") or 0)

            if prev_close > 0:
                pct = (net_chg / prev_close) * 100 if net_chg != 0 else ((ltp - prev_close) / prev_close) * 100
            else:
                pct = 0.0

            buy_q = float(v.get("total_buy_quantity") or 0)
            sell_q = float(v.get("total_sell_quantity") or 0)
            total_q = buy_q + sell_q
            buy_pct = (buy_q / total_q * 100) if total_q > 0 else 50.0
            sell_pct = (sell_q / total_q * 100) if total_q > 0 else 50.0
            ratio = (buy_q / sell_q) if sell_q > 0 else (9.99 if buy_q > 0 else 1.0)
            net_pressure = buy_q - sell_q

            rows.append({
                "symbol": sym,
                "ltp": ltp,
                "pct": pct,
                "buy_q": buy_q,
                "sell_q": sell_q,
                "buy_pct": buy_pct,
                "sell_pct": sell_pct,
                "ratio": ratio,
                "net_pressure": net_pressure,
                "volume": float(v.get("volume") or 0),
                "is_buying": (buy_q > sell_q) or (buy_q == sell_q and pct > 0),
            })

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


if not token:
    st.markdown("### ⚡ QUANTPULSE PRO — Live Buyers & Sellers Radar")
    st.warning("Sidebar mein apna Upstox Access Token paste karo. 9:00 AM se 3:30 PM tak live updates auto-start ho jayenge.")
    st.stop()

try:
    key_map = load_instrument_keys(tuple(UNIVERSE))
except Exception as e:
    st.error(f"Instrument master load error: {e}")
    st.stop()


@st.fragment(run_every=refresh_sec)
def live_board():
    now_ist = datetime.now(IST)
    try:
        df = fetch_quotes(key_map, token)
    except Exception as e:
        st.error(f"Live feed error: {e}")
        return

    if df.empty:
        st.warning("Abhi live quote data nahi mila.")
        return

    buy_stocks = df[df["buy_q"] > df["sell_q"]]
    sell_stocks = df[df["sell_q"] > df["buy_q"]]
    n_buy = len(buy_stocks)
    n_sell = len(sell_stocks)

    tot_buy_q = df["buy_q"].sum()
    tot_sell_q = df["sell_q"].sum()

    # Market direction based on breadth + total standing pressure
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

    # Top single stock with maximum standing buyers & maximum standing sellers
    max_buyer = df.loc[df["buy_q"].idxmax()]
    max_seller = df.loc[df["sell_q"].idxmax()]

    # Top 10 high buying pressure & top 10 high selling pressure
    top10_buy = df.sort_values(["net_pressure", "buy_pct"], ascending=[False, False]).head(10)
    top10_sell = df.sort_values(["net_pressure", "sell_pct"], ascending=[True, False]).head(10)

    # Compact header
    c_title, c_time = st.columns([3, 1])
    c_title.markdown("### ⚡ QUANTPULSE PRO · NIFTY 50 + BANK NIFTY + SENSEX")
    c_time.markdown(
        f"<div style='text-align:right;font-size:12.5px;opacity:0.85;padding-top:8px;'>"
        f"● LIVE · {now_ist.strftime('%H:%M:%S IST')}</div>",
        unsafe_allow_html=True,
    )

    # Main 4-box summary (Numbers only, ultra clean)
    st.markdown(
        f"""
        <div class="top-grid">
            <div class="box {bias_cls}">
                <div class="box-label">Market Move</div>
                <div class="box-val">{bias_text}</div>
                <div class="box-sub">Total B: {fmt_qty(tot_buy_q)} · S: {fmt_qty(tot_sell_q)}</div>
            </div>
            <div class="box">
                <div class="box-label">Stocks Count</div>
                <div class="box-val"><span class="pos">{n_buy} BUY</span> &nbsp;|&nbsp; <span class="neg">{n_sell} SELL</span></div>
                <div class="box-sub">Total tracked: {len(df)}</div>
            </div>
            <div class="box box-green">
                <div class="box-label">Max Buyers Stock</div>
                <div class="box-val">{max_buyer['symbol']} · {fmt_qty(max_buyer['buy_q'])}</div>
                <div class="box-sub">₹{max_buyer['ltp']:,.2f} ({max_buyer['pct']:+.2f}%) · S: {fmt_qty(max_buyer['sell_q'])}</div>
            </div>
            <div class="box box-red">
                <div class="box-label">Max Sellers Stock</div>
                <div class="box-val">{max_seller['symbol']} · {fmt_qty(max_seller['sell_q'])}</div>
                <div class="box-sub">₹{max_seller['ltp']:,.2f} ({max_seller['pct']:+.2f}%) · B: {fmt_qty(max_seller['buy_q'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top 10 Buy & Top 10 Sell side by side
    left, right = st.columns(2)
    with left:
        st.markdown("#### 🟢 TOP 10 HIGH BUYING PRESSURE")
        st.markdown(render_table(top10_buy, "BUY"), unsafe_allow_html=True)
    with right:
        st.markdown("#### 🔴 TOP 10 HIGH SELLING PRESSURE")
        st.markdown(render_table(top10_sell, "SELL"), unsafe_allow_html=True)


live_board()
