import gzip, json, time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="QuantPulse Pro | Market Radar", page_icon="📊", layout="wide")
IST = ZoneInfo("Asia/Kolkata")
MASTER_URL = "https://assets.upstox.com/market-quote/instruments/exchange/complete.json.gz"
BASE = "https://api.upstox.com"

WATCHLIST = [
"RELIANCE","HDFCBANK","ICICIBANK","INFY","BHARTIARTL","TCS","ITC","SBIN","LICI","HINDUNILVR",
"BAJFINANCE","LT","HCLTECH","MARUTI","SUNPHARMA","KOTAKBANK","AXISBANK","ULTRACEMCO","TITAN",
"ONGC","NTPC","TATAMOTORS","ADANIENT","ADANIPORTS","POWERGRID","TATASTEEL","JSWSTEEL","M&M",
"COALINDIA","WIPRO","ASIANPAINT","BAJAJFINSV","NESTLEIND","GRASIM","TECHM","HINDALCO",
"INDUSINDBK","DIVISLAB","CIPLA","DRREDDY","EICHERMOT","APOLLOHOSP","BPCL","IOC","TATACONSUM",
"SBILIFE","HDFCLIFE","BRITANNIA","HEROMOTOCO","UPL","BEL","TRENT","PIDILITIND","DABUR",
"GODREJCP","AMBUJACEM","SHREECEM","DLF","INDIGO","IRCTC","NAUKRI","ADANIPOWER","VEDL",
"BANKBARODA","PNB","CANBK","IDFCFIRSTB","FEDERALBNK","BANDHANBNK","ZYDUSLIFE","TORNTPHARM",
"AUROPHARMA","LUPIN","BIOCON","HAVELLS","VOLTAS","SIEMENS","ABB","BOSCHLTD","CUMMINSIND",
"POLYCAB","PAGEIND","COLPAL","MARICO","MOTHERSON","TVSMOTOR","BAJAJ-AUTO","ASHOKLEY",
"BHEL","GAIL","PETRONET","CONCOR","JINDALSTEL","NMDC","SAIL","PERSISTENT","MPHASIS","COFORGE","LTIM","PAYTM"
]
SECTOR = {
"RELIANCE":"Energy","ONGC":"Energy","BPCL":"Energy","IOC":"Energy","GAIL":"Energy","PETRONET":"Energy",
"HDFCBANK":"Banking","ICICIBANK":"Banking","SBIN":"Banking","KOTAKBANK":"Banking","AXISBANK":"Banking",
"INDUSINDBK":"Banking","BANKBARODA":"Banking","PNB":"Banking","CANBK":"Banking","IDFCFIRSTB":"Banking",
"FEDERALBNK":"Banking","BANDHANBNK":"Banking","INFY":"IT","TCS":"IT","HCLTECH":"IT","WIPRO":"IT",
"TECHM":"IT","LTIM":"IT","PERSISTENT":"IT","MPHASIS":"IT","COFORGE":"IT","BHARTIARTL":"Telecom",
"ITC":"FMCG","HINDUNILVR":"FMCG","NESTLEIND":"FMCG","BRITANNIA":"FMCG","DABUR":"FMCG","GODREJCP":"FMCG",
"TATACONSUM":"FMCG","MARICO":"FMCG","COLPAL":"FMCG","ASIANPAINT":"Consumer","TITAN":"Consumer",
"TRENT":"Consumer","PAGEIND":"Consumer","MARUTI":"Auto","TATAMOTORS":"Auto","M&M":"Auto",
"EICHERMOT":"Auto","HEROMOTOCO":"Auto","TVSMOTOR":"Auto","BAJAJ-AUTO":"Auto","ASHOKLEY":"Auto",
"SUNPHARMA":"Pharma","CIPLA":"Pharma","DRREDDY":"Pharma","DIVISLAB":"Pharma","ZYDUSLIFE":"Pharma",
"TORNTPHARM":"Pharma","LUPIN":"Pharma","AUROPHARMA":"Pharma","BIOCON":"Pharma","LT":"Industrials",
"SIEMENS":"Industrials","ABB":"Industrials","BHEL":"Industrials","CUMMINSIND":"Industrials",
"POWERGRID":"Utilities","NTPC":"Utilities","COALINDIA":"Metals","TATASTEEL":"Metals","JSWSTEEL":"Metals",
"HINDALCO":"Metals","VEDL":"Metals","JINDALSTEL":"Metals","NMDC":"Metals","SAIL":"Metals",
"ULTRACEMCO":"Cement","GRASIM":"Cement","AMBUJACEM":"Cement","SHREECEM":"Cement","DLF":"Realty",
"INDIGO":"Travel","IRCTC":"Travel","ADANIENT":"Diversified","ADANIPORTS":"Logistics","CONCOR":"Logistics",
"POLYCAB":"Electrical","HAVELLS":"Electrical","VOLTAS":"Electrical","MOTHERSON":"Auto Ancillary",
"BAJFINANCE":"Finance","BAJAJFINSV":"Finance","SBILIFE":"Insurance","HDFCLIFE":"Insurance","LICI":"Insurance",
"ADANIPOWER":"Utilities","NAUKRI":"Internet","PAYTM":"Internet","BEL":"Defence"
}

st.markdown("""
<style>
.block-container{padding-top:1rem;max-width:1600px}
.stock-tile{border-radius:10px;padding:9px 10px;margin:3px 0;color:#fff;min-height:74px}
.tile-green{background:linear-gradient(135deg,#075b3d,#12a66a)}
.tile-red{background:linear-gradient(135deg,#741c2b,#d63c50)}
.tile-neutral{background:linear-gradient(135deg,#343b46,#596273)}
.tile-symbol{font-weight:800;font-size:14px}
.tile-price{font-size:12px;opacity:.95}
.tile-tag{font-size:10px;opacity:.9}
.detail{padding:12px;border-radius:12px;background:rgba(128,128,128,.10)}
</style>
""", unsafe_allow_html=True)

st.title("📊 QUANTPULSE PRO")
st.caption("Market Radar • Stock heatmap • Build-up scanner • Trade planning")
with st.sidebar:
    st.subheader("Upstox connection")
    token = st.text_input("Upstox token", type="password")
    st.caption("Paste your own read-only Analytics Token where supported. Never share your token.")
    st.divider()
    tf = st.selectbox("Chart timeframe", ["1","5","15","30"], index=2)
    limit = st.selectbox("Universe size", [25,50,75,100], index=3)
    score_min = st.slider("Minimum setup score", 50,90,65,5)
    run = st.button("⚡ RUN MARKET SCAN", use_container_width=True)

@st.cache_data(ttl=3600)
def master_data():
    r=requests.get(MASTER_URL,timeout=30); r.raise_for_status()
    return pd.DataFrame(json.loads(gzip.decompress(r.content)))

def api(path, token, params=None):
    r=requests.get(BASE+path,headers={"Accept":"application/json","Authorization":"Bearer "+token},params=params,timeout=25)
    if r.status_code==401: raise RuntimeError("Upstox token invalid/expired.")
    r.raise_for_status(); j=r.json()
    if j.get("status")!="success": raise RuntimeError(str(j))
    return j.get("data",{})

def get_candles(key, token, tf):
    d=api(f"/v3/historical-candle/intraday/{requests.utils.quote(key,safe='|')}/minutes/{tf}",token)
    rows=d.get("candles",[])
    if not rows:return pd.DataFrame()
    x=pd.DataFrame(rows,columns=["ts","open","high","low","close","volume","oi"])
    x["ts"]=pd.to_datetime(x.ts,errors="coerce")
    for c in ["open","high","low","close","volume"]:x[c]=pd.to_numeric(x[c],errors="coerce")
    return x.dropna(subset=["ts","close"]).sort_values("ts").reset_index(drop=True)

def indicators(x):
    if len(x)<25:return None
    x=x.copy()
    x["ema20"]=x.close.ewm(span=20,adjust=False).mean()
    x["ema50"]=x.close.ewm(span=50,adjust=False).mean()
    delta=x.close.diff()
    gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    x["rsi"]=100-(100/(1+(gain/loss.replace(0,pd.NA))))
    tp=(x.high+x.low+x.close)/3
    x["vwap"]=(tp*x.volume).cumsum()/x.volume.replace(0,pd.NA).cumsum()
    x["volavg"]=x.volume.rolling(20).mean()
    x["ha_close"]=(x.open+x.high+x.low+x.close)/4
    ho=[(x.open.iloc[0]+x.close.iloc[0])/2]
    for i in range(1,len(x)):ho.append((ho[-1]+x.ha_close.iloc[i-1])/2)
    x["ha_open"]=ho
    return x

def evaluate(x):
    z=indicators(x)
    if z is None:return None
    a,b=z.iloc[-1],z.iloc[-2]
    bull=bear=0; br=[]; sr=[]
    if a.close>a.ema20>a.ema50:bull+=20;br.append("Price above EMA20 and EMA50")
    if a.close<a.ema20<a.ema50:bear+=20;sr.append("Price below EMA20 and EMA50")
    if a.close>a.vwap:bull+=15;br.append("Above VWAP")
    if a.close<a.vwap:bear+=15;sr.append("Below VWAP")
    if a.ha_close>a.ha_open and b.ha_close>b.ha_open:bull+=15;br.append("2 green Heikin-Ashi candles")
    if a.ha_close<a.ha_open and b.ha_close<b.ha_open:bear+=15;sr.append("2 red Heikin-Ashi candles")
    if pd.notna(a.volavg) and a.volavg>0 and a.volume>1.4*a.volavg:
        if a.close>a.open:bull+=20;br.append("Volume expansion on green candle")
        elif a.close<a.open:bear+=20;sr.append("Volume expansion on red candle")
    if a.close>z.high.iloc[-6:-1].max():bull+=20;br.append("5-candle high breakout")
    if a.close<z.low.iloc[-6:-1].min():bear+=20;sr.append("5-candle low breakdown")
    if bull>=65 and bull>bear:side="BULLISH";score=bull;why=br
    elif bear>=65 and bear>bull:side="BEARISH";score=bear;why=sr
    else:side="NEUTRAL";score=max(bull,bear);why=["No fully confirmed setup"]
    # Build-up label is a cash-stock price/volume proxy, not derivatives OI classification.
    if a.close>b.close and a.volume>(a.volavg if pd.notna(a.volavg) else float("inf")): buildup="LONG BUILD-UP (proxy)"
    elif a.close<b.close and a.volume>(a.volavg if pd.notna(a.volavg) else float("inf")): buildup="SHORT BUILD-UP (proxy)"
    elif a.close>b.close:buildup="BUYING BIAS"
    elif a.close<b.close:buildup="SELLING BIAS"
    else:buildup="FLAT"
    entry=float(a.close)
    if side=="BULLISH":
        sl=float(min(a.low,b.low)); risk=max(entry-sl,entry*.002); t1=entry+risk;t2=entry+2*risk
    elif side=="BEARISH":
        sl=float(max(a.high,b.high));risk=max(sl-entry,entry*.002);t1=entry-risk;t2=entry-2*risk
    else:sl=t1=t2=None
    support=float(z.low.iloc[-20:].min()); resistance=float(z.high.iloc[-20:].max())
    prevclose=float(z.close.iloc[0])
    pct=(entry/prevclose-1)*100 if prevclose else 0
    return {"side":side,"score":min(int(score),100),"buildup":buildup,"ltp":entry,"pct":pct,
            "rsi":float(a.rsi) if pd.notna(a.rsi) else None,"vwap":float(a.vwap),
            "ema20":float(a.ema20),"ema50":float(a.ema50),"support":support,"resistance":resistance,
            "entry":entry if side!="NEUTRAL" else None,"sl":sl,"t1":t1,"t2":t2,
            "reasons":why,"chart":z}

if not token:
    st.warning("Sidebar mein Upstox token paste karo, phir RUN MARKET SCAN dabao.")
    st.markdown("**Is dashboard mein video jaisa stock heatmap, sector strength, stock detail cards aur trade plan aayega.**")
    st.stop()

try:
    with st.spinner("Upstox instrument master load ho raha hai..."):
        m=master_data()
    eq=m[(m.segment=="NSE_EQ")&(m.instrument_type=="EQ")].drop_duplicates("trading_symbol").set_index("trading_symbol")
    universe=[]
    for sym in WATCHLIST[:limit]:
        if sym in eq.index:
            row=eq.loc[sym]
            if isinstance(row,pd.DataFrame):row=row.iloc[0]
            universe.append((sym,row.instrument_key))
    if not universe:st.error("NSE symbols resolve nahi hue.");st.stop()
    if run or "radar" not in st.session_state:
        radar=[]; charts={}; errors=[]
        bar=st.progress(0); msg=st.empty()
        for i,(sym,key) in enumerate(universe):
            msg.caption(f"Analysing {sym} • {i+1}/{len(universe)}")
            try:
                candles=get_candles(key,token,tf)
                result=evaluate(candles)
                if result:
                    charts[sym]=result.pop("chart")
                    radar.append({"symbol":sym,"sector":SECTOR.get(sym,"Other"),**result})
            except Exception as e:errors.append(f"{sym}: {e}")
            bar.progress((i+1)/len(universe))
            time.sleep(.025)
        bar.empty();msg.empty()
        st.session_state.radar=radar;st.session_state.charts=charts;st.session_state.errors=errors
    data=pd.DataFrame(st.session_state.radar)
    if data.empty:st.warning("Candles nahi mile. Market hours mein refresh karo aur token/API access check karo.");st.stop()

    bulls=data[data.side=="BULLISH"].sort_values("score",ascending=False)
    bears=data[data.side=="BEARISH"].sort_values("score",ascending=False)
    neutral=data[data.side=="NEUTRAL"]
    a,b,c,d=st.columns(4)
    a.metric("🟢 Bullish",len(bulls));b.metric("🔴 Bearish",len(bears));c.metric("⚪ Neutral",len(neutral));d.metric("Scanned",len(data))
    st.caption("Scan time: "+datetime.now(IST).strftime("%d %b %Y, %I:%M:%S %p IST"))

    st.subheader("🌡️ MARKET HEATMAP — Stock selection")
    st.caption("Green = bullish conditions • Red = bearish conditions • Grey = no clear setup. Tap a stock below to inspect.")
    sectors=data.groupby("sector").agg(avg_change=("pct","mean"),bullish=("side",lambda s:(s=="BULLISH").sum()),bearish=("side",lambda s:(s=="BEARISH").sum()),count=("symbol","count")).reset_index().sort_values("avg_change",ascending=False)
    st.markdown("**Sector pulse**")
    sc=st.columns(4)
    for i,(_,r) in enumerate(sectors.iterrows()):
        with sc[i%4]:
            col="🟢" if r.avg_change>0 else "🔴"
            st.markdown(f"{col} **{r.sector}**  \n{r.avg_change:+.2f}% · {int(r.bullish)} bullish / {int(r.bearish)} bearish")
    st.divider()

    st.markdown("**Stock tiles**")
    tiles=st.columns(4)
    for i,(_,r) in enumerate(data.sort_values("pct",ascending=False).iterrows()):
        cls="tile-green" if r.side=="BULLISH" else "tile-red" if r.side=="BEARISH" else "tile-neutral"
        with tiles[i%4]:
            st.markdown(f"""<div class="stock-tile {cls}">
            <div class="tile-symbol">{r.symbol} &nbsp; {r.pct:+.2f}%</div>
            <div class="tile-price">₹{r.ltp:,.2f} · Score {r.score}/100</div>
            <div class="tile-tag">{r.buildup}</div></div>""",unsafe_allow_html=True)
    st.divider()

    l,r=st.columns(2)
    with l:
        st.subheader("🟢 Bullish watchlist")
        st.dataframe(bulls[["symbol","pct","ltp","score","buildup"]].rename(columns={"symbol":"Stock","pct":"Change %","ltp":"LTP","score":"Score","buildup":"Build-up"}),hide_index=True,use_container_width=True)
    with r:
        st.subheader("🔴 Bearish watchlist")
        st.dataframe(bears[["symbol","pct","ltp","score","buildup"]].rename(columns={"symbol":"Stock","pct":"Change %","ltp":"LTP","score":"Score","buildup":"Build-up"}),hide_index=True,use_container_width=True)

    st.subheader("🔍 Stock analysis card")
    selected=st.selectbox("Stock choose karo",data.symbol.tolist(),index=0)
    q=data[data.symbol==selected].iloc[0]
    z=st.session_state.charts[selected]
    color="green" if q.side=="BULLISH" else "red" if q.side=="BEARISH" else "gray"
    st.markdown(f"### {selected} · {q.side} · Setup score {q.score}/100")
    m1,m2,m3,m4=st.columns(4)
    m1.metric("LTP",f"₹{q.ltp:,.2f}",f"{q.pct:+.2f}%")
    m2.metric("RSI (14)",f"{q.rsi:.1f}" if pd.notna(q.rsi) else "—")
    m3.metric("VWAP",f"₹{q.vwap:,.2f}")
    m4.metric("Build-up",q.buildup)
    fig=go.Figure()
    fig.add_trace(go.Candlestick(x=z.ts,open=z.open,high=z.high,low=z.low,close=z.close,name="Candles"))
    fig.add_trace(go.Scatter(x=z.ts,y=z.ema20,name="EMA 20",line=dict(width=1.5)))
    fig.add_trace(go.Scatter(x=z.ts,y=z.ema50,name="EMA 50",line=dict(width=1.5)))
    fig.add_trace(go.Scatter(x=z.ts,y=z.vwap,name="VWAP",line=dict(width=1.5,dash="dot")))
    fig.update_layout(height=400,xaxis_rangeslider_visible=False,margin=dict(l=5,r=5,t=25,b=5))
    st.plotly_chart(fig,use_container_width=True)
    p1,p2,p3=st.columns(3)
    p1.metric("Support (20 bars)",f"₹{q.support:,.2f}")
    p2.metric("Resistance (20 bars)",f"₹{q.resistance:,.2f}")
    p3.metric("Trend",q.side)
    if q.side!="NEUTRAL":
        e1,e2,e3,e4=st.columns(4)
        e1.metric("Reference entry",f"₹{q.entry:,.2f}")
        e2.metric("Stop loss",f"₹{q.sl:,.2f}")
        e3.metric("Target 1",f"₹{q.t1:,.2f}")
        e4.metric("Target 2",f"₹{q.t2:,.2f}")
    st.markdown("**Signal explanation**")
    for reason in q.reasons:st.write("• "+reason)
    st.warning("Important: Cash-stock LONG/SHORT BUILD-UP labels here are price + volume proxies, not true futures open-interest build-up. A bearish stock signal does not automatically mean buy a PUT; check the option contract, premium, expiry, spread and risk separately. Levels are provisional, not guaranteed.")
    with st.expander("How to use this dashboard"):
        st.write("1. Heatmap se strong green/red stocks shortlist karo. 2. Stock card kholo. 3. Candle close ke baad trend, VWAP, RSI aur volume reason check karo. 4. Entry/SL/targets ko chart par manually verify karo. 5. Pehle paper trade karo; app orders place nahi karta.")
    if st.session_state.errors:
        with st.expander(f"API errors / skipped symbols ({len(st.session_state.errors)})"):
            st.write(st.session_state.errors[:30])
except Exception as e:
    st.error(str(e))
    st.caption("Token, internet, Upstox API permissions aur market-data access check karo.")
