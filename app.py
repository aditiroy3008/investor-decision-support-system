import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

# -----------------------------------
# PAGE CONFIG
# -----------------------------------
st.set_page_config(
    page_title="ITC Investment Analytics Dashboard",
    page_icon="📈",
    layout="wide"
)
st.set_option("client.showErrorDetails", False)

# -----------------------------------
# CSS
# -----------------------------------
st.markdown("""
<style>
.main { padding-top: 1rem; }
h1, h2, h3 { color: #0B2E75; }
[data-testid="stMetric"] {
    border: 1px solid #D1D5DB;
    border-radius: 12px;
    padding: 15px;
    box-shadow: 0px 2px 8px rgba(0,0,0,0.08);
}
</style>
""", unsafe_allow_html=True)

# -----------------------------------
# HEADER
# -----------------------------------
col1, col2 = st.columns([1, 5])

with col1:
    st.image("itc_logo.png", width=80)

with col2:
    st.markdown("""
    <h1 style='color:#0B2E75;font-size:52px;font-weight:800;'>
    ITC Investment Analytics Dashboard
    </h1>
    <h2 style='color:#0B2E75;font-size:15px;font-weight:400;margin-top:-10px;'>
    "Explore ITC's stock performance, financial health, technical indicators and investment outlook."
    </h2>
    """, unsafe_allow_html=True)


# -----------------------------------
# DATA FUNCTIONS
# Errors are never cached, so failed requests are retried
# -----------------------------------
@st.cache_data(ttl=21600, show_spinner=False)
def get_history(symbol):
    history = yf.Ticker(symbol).history(period="1y", auto_adjust=True)
    if history.empty:
        raise ValueError("No price history returned. Try again later.")
    return history


@st.cache_data(ttl=21600, show_spinner=False)
def get_full_info(symbol):
    info = yf.Ticker(symbol).info
    if not info.get("marketCap"):
        raise ValueError("Company details missing")
    return info


@st.cache_data(ttl=21600, show_spinner=False)
def get_backup_market_cap(symbol):
    value = yf.Ticker(symbol).fast_info["marketCap"]
    if not value:
        raise ValueError("Market cap missing")
    return value


def load_company(symbol):
    history = get_history(symbol)
    try:
        info = get_full_info(symbol)
    except Exception:
        info = {}

    close = float(history["Close"].dropna().iloc[-1])
    price = info.get("currentPrice") or close

    market_cap = info.get("marketCap")
    if not market_cap:
        try:
            market_cap = get_backup_market_cap(symbol)
        except Exception:
            market_cap = None

    dividend = info.get("dividendYield")
    if dividend is None and "Dividends" in history:
        # Backup: dividends paid in the last year divided by price
        dividend = float(history["Dividends"].sum()) / price * 100

    return {
        "info": info,
        "history": history.copy(),
        "price": price,
        "market_cap_cr": market_cap / 10000000 if market_cap else None,
        "pe": info.get("trailingPE"),
        "dividend": dividend,
    }


def show(value, pattern):
    return "N/A" if value is None else pattern.format(value)


# -----------------------------------
# LOAD DATA
# -----------------------------------
try:
    with st.spinner("Loading ITC market data..."):
        itc = load_company("ITC.NS")
except Exception as e:
    st.error(f"Unable to load market data: {e}")
    st.stop()

info = itc["info"]
hist = itc["history"]
current_price = itc["price"]
market_cap_cr = itc["market_cap_cr"]
pe_ratio = itc["pe"]
dividend_yield = itc["dividend"]

if not info:
    st.warning("Yahoo Finance did not send full company details. Some values show N/A.")

# Moving average and latest values
hist["30DMA"] = hist["Close"].rolling(30).mean()
latest_price = float(hist["Close"].dropna().iloc[-1])
latest_dma = float(hist["30DMA"].dropna().iloc[-1])

# Scores (used by Financial Analysis and Recommendation)
pe_score = 0
if pe_ratio:
    pe_score = 20 if pe_ratio < 20 else 15 if pe_ratio < 30 else 5

dividend_score = 0
if dividend_yield:
    dividend_score = 20 if dividend_yield > 4 else 15 if dividend_yield > 2 else 5

trend_score = 20 if latest_price > latest_dma else 10
cap_score = 20 if (market_cap_cr or 0) > 100000 else 10
score = pe_score + dividend_score + trend_score + cap_score
score_ready = None not in (pe_ratio, dividend_yield, market_cap_cr)

# -----------------------------------
# SIDEBAR
# -----------------------------------
st.sidebar.markdown("<br>", unsafe_allow_html=True)

col1, col2 = st.sidebar.columns([1, 2])

with col1:
    st.image("itc_logo.png", width=70)

with col2:
    st.markdown(
        "<h3 style='margin-top:15px;color:#0B2E75;'>ITC Limited</h3>",
        unsafe_allow_html=True
    )

page = st.sidebar.selectbox(
    "📊 Analysis Modules",
    [
        "🏠 Welcome",
        "🏢 Company Analysis",
        "📈 Technical Analysis",
        "💰 Financial Analysis",
        "🎯 Recommendation",
        "⚔️ Peer Comparison"
    ]
)
st.sidebar.markdown("---")
st.sidebar.success("""
📊 Market Data (updated every few hours)

Source: Yahoo Finance
""")

# -----------------------------------
# HOME PAGE
# -----------------------------------
if page == "🏠 Welcome":
    st.markdown("---")
    st.info("""
📊 Welcome to the ITC Investment Analytics Dashboard.

This platform provides:

• Company Analysis

• Technical Analysis

• Financial Analysis

• Investment Recommendation

• Peer Comparison

Use the Analysis Modules menu on the left to begin exploring the dashboard.
""")

# -----------------------------------
# COMPANY ANALYSIS
# -----------------------------------
elif page == "🏢 Company Analysis":
    st.header("ITC Limited")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Current Price", f"₹{current_price:.2f}")
    col2.metric("Market Cap", show(market_cap_cr, "₹{:,.0f} Cr"))
    col3.metric("PE Ratio", show(pe_ratio, "{:.2f}"))
    col4.metric("Dividend Yield", show(dividend_yield, "{:.2f}%"))

    st.markdown("---")
    st.subheader("Company Profile")

    col1, col2 = st.columns(2)

    with col1:
        st.write(f"**Sector:** {info.get('sector', 'N/A')}")
        st.write(f"**Industry:** {info.get('industry', 'N/A')}")
        st.write(f"**Country:** {info.get('country', 'N/A')}")

    with col2:
        st.write(f"**52 Week High:** ₹{round(float(hist['High'].max()), 2)}")
        st.write(f"**52 Week Low:** ₹{round(float(hist['Low'].min()), 2)}")
        st.write(f"**Website:** {info.get('website', 'N/A')}")

    st.markdown("---")
    st.subheader("Business Overview")
    st.write(info.get("longBusinessSummary", "Information unavailable."))

# -----------------------------------
# TECHNICAL ANALYSIS
# -----------------------------------
elif page == "📈 Technical Analysis":
    st.header("📈 Technical Analysis")

    volatility = hist["Close"].pct_change().std() * (252 ** 0.5) * 100

    col1, col2, col3 = st.columns(3)
    col1.metric("💰 Current Price", f"₹{latest_price:.2f}")
    col2.metric("📊 30 Day MA", f"₹{latest_dma:.2f}")
    col3.metric("⚡ Volatility", f"{volatility:.2f}%")

    st.markdown("---")
    st.subheader("📊 Price vs 30-Day Moving Average")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"],
                             mode="lines", name="Stock Price"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["30DMA"],
                             mode="lines", name="30 DMA"))
    fig.update_layout(template="plotly_white", height=550)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📉 Volatility Analysis")

    if volatility < 20:
        st.success("Low Volatility")
    elif volatility < 35:
        st.warning("Moderate Volatility")
    else:
        st.error("High Volatility")

    st.markdown("---")
    st.subheader("📌 Moving Average Interpretation")

    values = f"Current Price: ₹{latest_price:.2f}\n\n30 DMA: ₹{latest_dma:.2f}\n\n"

    if latest_price > latest_dma:
        st.success(values + "Bullish Signal: Price is trading above its 30-day "
                   "moving average, indicating positive momentum.")
    else:
        st.warning(values + "Bearish Signal: Price is trading at or below its 30-day "
                   "moving average, indicating weaker short-term momentum.")

# -----------------------------------
# FINANCIAL ANALYSIS
# -----------------------------------
elif page == "💰 Financial Analysis":
    st.header("💰 Financial Analysis")

    roe = info.get("returnOnEquity")

    col1, col2, col3 = st.columns(3)
    col1.metric("ROE", f"{roe * 100:.2f}%" if roe is not None else "N/A")
    col2.metric("EPS", info.get("trailingEps", "N/A"))
    col3.metric("Debt / Equity", info.get("debtToEquity", "N/A"))

    st.markdown("---")
    st.metric("Financial Health Score", f"{score}/80" if score_ready else "N/A")

    st.subheader("📌 Financial Interpretation")

    if roe is not None and roe > 0.15:
        st.success("Strong Return on Equity indicates efficient use of shareholder capital.")

# -----------------------------------
# RECOMMENDATION
# -----------------------------------
elif page == "🎯 Recommendation":
    st.header("🎯 Investment Recommendation")

    col1, col2, col3 = st.columns(3)
    col1.metric("Current Price", f"₹{current_price:.2f}")
    col2.metric("PE Ratio", show(pe_ratio, "{:.2f}"))
    col3.metric("Dividend Yield", show(dividend_yield, "{:.2f}%"))

    st.divider()

    if not score_ready:
        st.info("Recommendation unavailable because some data is missing. Try again later.")
        st.stop()

    if score >= 60:
        st.success(f"""
### 🟢 BUY

**Score:** {score}/80

The combined valuation, dividend, size and trend indicators are favourable.
""")
    elif score >= 40:
        st.warning(f"""
### 🟡 HOLD

**Score:** {score}/80

The indicators are mixed.
""")
    else:
        st.error(f"""
### 🔴 SELL

**Score:** {score}/80

The indicators suggest caution.
""")

    st.caption("A simple rule-based score for learning purposes, not financial advice.")

    st.divider()
    st.subheader("📊 Score Breakdown")
    st.bar_chart(pd.DataFrame(
        {"Score": [pe_score, dividend_score, cap_score, trend_score]},
        index=["PE Ratio", "Dividend Yield", "Market Cap", "Technical Trend"]
    ))

# -----------------------------------
# PEER COMPARISON
# -----------------------------------
elif page == "⚔️ Peer Comparison":
    st.header("⚔️ Peer Comparison")

    peers = {
        "HUL": "HINDUNILVR.NS",
        "Nestle India": "NESTLEIND.NS",
        "Britannia": "BRITANNIA.NS",
        "Dabur": "DABUR.NS"
    }

    peer = st.selectbox("Select Competitor", list(peers.keys()))

    try:
        other = load_company(peers[peer])
    except Exception as e:
        st.error(f"Unable to load {peer} data: {e}")
        st.stop()

    peer_price = other["price"]
    peer_pe = other["pe"]
    peer_dividend = other["dividend"]
    peer_market_cap = other["market_cap_cr"]

    st.subheader("📋 Fundamental Comparison")

    def column(price, pe, dividend, cap):
        return [show(price, "{:.2f}"), show(pe, "{:.2f}"),
                show(dividend, "{:.2f}"), show(cap, "{:,.0f}")]

    compare_df = pd.DataFrame({
        "Metric": ["Current Price", "PE Ratio", "Dividend Yield (%)", "Market Cap (Cr)"],
        "ITC": column(current_price, pe_ratio, dividend_yield, market_cap_cr),
        peer: column(peer_price, peer_pe, peer_dividend, peer_market_cap)
    })
    st.dataframe(compare_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("📊 Visual Comparison")

    fig = go.Figure()
    fig.add_trace(go.Bar(name="ITC", x=["PE Ratio", "Dividend Yield"],
                         y=[pe_ratio, dividend_yield]))
    fig.add_trace(go.Bar(name=peer, x=["PE Ratio", "Dividend Yield"],
                         y=[peer_pe, peer_dividend]))
    fig.update_layout(title=f"ITC vs {peer}", barmode="group",
                      template="plotly_white", height=500)
    st.plotly_chart(fig, use_container_width=True)

# -----------------------------------
# FOOTER
# -----------------------------------
st.markdown("---")
st.caption(
    "Investor Decision Support System | Developed by Aditi Prakash | Powered by Yahoo Finance"
)
