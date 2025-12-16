# import streamlit as st
# import requests
# import pandas as pd
# import numpy as np
# import altair as alt
# from streamlit_autorefresh import st_autorefresh

# # ---------------- PAGE CONFIG ----------------
# st.set_page_config(page_title="Quant Trading Dashboard", layout="wide")
# st.title("📊 Real-Time Quant Trading Analytics Dashboard")

# # ---------------- SIDEBAR CONTROLS ----------------
# st.sidebar.header("Controls")
# window = st.sidebar.slider("Z-Score Window", 10, 100, 30)
# z_threshold = st.sidebar.slider("Z-Score Alert Threshold", 1.0, 3.0, 2.0)

# st.sidebar.divider()
# st.sidebar.subheader("📥 Export Data")

# # ---------------- SESSION STATE ----------------
# for key in ["btc", "eth", "spread", "zscore"]:
#     if key not in st.session_state:
#         st.session_state[key] = []

# # ---------------- AUTO REFRESH ----------------
# st_autorefresh(interval=1000, key="refresh")

# # ---------------- FUNCTIONS ----------------
# def get_price(symbol):
#     url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
#     return float(requests.get(url, timeout=5).json()["price"])

# def compute_zscore(series, window):
#     if len(series) < window:
#         return None
#     arr = np.array(series[-window:])
#     std = arr.std()
#     if std == 0:
#         return 0.0
#     return (arr[-1] - arr.mean()) / std

# # ---------------- FETCH DATA ----------------
# btc_price = get_price("BTCUSDT")
# eth_price = get_price("ETHUSDT")

# st.session_state.btc.append(btc_price)
# st.session_state.eth.append(eth_price)

# spread = btc_price - eth_price
# st.session_state.spread.append(spread)

# z = compute_zscore(st.session_state.spread, window)
# st.session_state.zscore.append(z)

# # ---------------- DATAFRAME ----------------
# df = pd.DataFrame({
#     "Time": range(len(st.session_state.btc)),
#     "BTC": st.session_state.btc,
#     "ETH": st.session_state.eth,
#     "Spread": st.session_state.spread,
#     "ZScore": st.session_state.zscore
# })

# # ---------------- SIDEBAR DOWNLOAD ----------------
# st.sidebar.download_button(
#     "⬇️ Download CSV",
#     data=df.to_csv(index=False),
#     file_name="quant_dashboard_data.csv",
#     mime="text/csv",
#     key="download_csv"
# )

# # ---------------- METRICS ----------------
# col1, col2 = st.columns(2)
# col1.metric("BTCUSDT Price", round(btc_price, 2))
# col2.metric("ETHUSDT Price", round(eth_price, 2))

# st.divider()

# # ---------------- PRICE CHARTS ----------------
# col1, col2 = st.columns(2)

# btc_chart = alt.Chart(df).mark_line(strokeWidth=2).encode(
#     x="Time",
#     y="BTC"
# ).properties(height=250)

# eth_chart = alt.Chart(df).mark_line(strokeWidth=2).encode(
#     x="Time",
#     y="ETH"
# ).properties(height=250)

# col1.altair_chart(btc_chart, use_container_width=True)
# col2.altair_chart(eth_chart, use_container_width=True)

# st.divider()

# # ---------------- SPREAD CHART ----------------
# st.subheader("Spread (BTC − ETH)")

# spread_chart = alt.Chart(df).mark_line(strokeWidth=2).encode(
#     x="Time",
#     y="Spread"
# ).properties(height=260)

# st.altair_chart(spread_chart, use_container_width=True)

# # ---------------- Z-SCORE CHART WITH ALERTS ----------------
# st.subheader("Z-Score (Alerts Marked in Red)")

# z_df = df.dropna(subset=["ZScore"]).copy()

# if not z_df.empty:
#     z_df["Alert"] = abs(z_df["ZScore"]) > z_threshold

#     z_line = alt.Chart(z_df).mark_line(strokeWidth=2).encode(
#         x="Time",
#         y="ZScore"
#     )

#     alert_points = alt.Chart(z_df[z_df["Alert"]]).mark_point(
#         size=80,
#         color="red"
#     ).encode(
#         x="Time",
#         y="ZScore"
#     )

#     st.altair_chart(z_line + alert_points, use_container_width=True)

#     latest_z = z_df["ZScore"].iloc[-1]
#     if abs(latest_z) > z_threshold:
#         st.error(f" Z-Score Alert: {latest_z:.2f}")
#     else:
#         st.success(f"Z-Score Normal: {latest_z:.2f}")

# else:
#     st.info("Waiting for enough data to compute Z-Score...")

# st.caption("Z-Score appears after rolling window is filled • Charts rendered with Altair (SVG)")





import streamlit as st
import requests
import pandas as pd
import numpy as np
from pykalman import KalmanFilter
from streamlit_autorefresh import st_autorefresh
import altair as alt
from statsmodels.tsa.stattools import adfuller
import io

# ---------------- Page Config ----------------
st.set_page_config(page_title="Live Crypto Dashboard", layout="wide")
st.title("Live Crypto Dashboard with Kalman Hedge Ratio & Z-Score Alerts")

# ---------------- User Controls (Step 7) ----------------
st.sidebar.header("User Controls")
rolling_window = st.sidebar.slider("Rolling Window Size", min_value=5, max_value=100, value=20, step=1)
high_alert = st.sidebar.number_input("High Alert Z-Score", value=2.0, step=0.1)
low_alert = st.sidebar.number_input("Low Alert Z-Score", value=-2.0, step=0.1)
btc_symbol = st.sidebar.text_input("BTC Symbol", value="BTCUSDT")
eth_symbol = st.sidebar.text_input("ETH Symbol", value="ETHUSDT")
low_corr_threshold = st.sidebar.slider("Low Correlation Threshold", min_value=0.0, max_value=1.0, value=0.5, step=0.05)

# ---------------- Initialize session state ----------------
for key in ["BTCUSDT", "ETHUSDT", "SPREAD", "HEDGE"]:
    if key not in st.session_state:
        st.session_state[key] = []

if "kf" not in st.session_state:
    st.session_state.kf = KalmanFilter(
        transition_matrices=np.array([[1]]),
        observation_matrices=np.array([[1]]),
        initial_state_mean=np.array([0]),
        initial_state_covariance=np.array([[1]]),
        observation_covariance=np.array([[1]]),
        transition_covariance=np.array([[0.001]])
    )
    st.session_state.state_mean = np.array([0])
    st.session_state.state_cov = np.array([[1]])

if "adf_result" not in st.session_state:
    st.session_state.adf_result = None

# ---------------- Auto-refresh ----------------
st_autorefresh(interval=1000, limit=None, key="crypto_refresh")

# ---------------- Fetch latest prices ----------------
def get_price(symbol):
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    return float(requests.get(url).json()["price"])

btc_price = get_price(btc_symbol)
eth_price = get_price(eth_symbol)

st.session_state.BTCUSDT.append(btc_price)
st.session_state.ETHUSDT.append(eth_price)

# ---------------- Kalman Filter Hedge Ratio ----------------
obs_matrix = np.array([[eth_price]])
state_mean, state_cov = st.session_state.kf.filter_update(
    filtered_state_mean=st.session_state.state_mean,
    filtered_state_covariance=st.session_state.state_cov,
    observation=btc_price,
    observation_matrix=obs_matrix
)
st.session_state.state_mean = state_mean
st.session_state.state_cov = state_cov

hedge_ratio = state_mean[0]
st.session_state.HEDGE.append(hedge_ratio)

# ---------------- Spread Calculation ----------------
spread = btc_price - hedge_ratio * eth_price
st.session_state.SPREAD.append(spread)

# ---------------- Layout: Metrics + Charts ----------------
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(btc_symbol, btc_price)
    st.line_chart(pd.DataFrame(st.session_state.BTCUSDT, columns=["BTC Price"]))

with col2:
    st.metric(eth_symbol, eth_price)
    st.line_chart(pd.DataFrame(st.session_state.ETHUSDT, columns=["ETH Price"]))

with col3:
    st.metric("Spread BTC-ETH", round(spread, 2))
    st.line_chart(pd.DataFrame(st.session_state.SPREAD, columns=["Spread"]))

st.write(f"Dynamic Hedge ratio (Kalman, sequential) = {hedge_ratio:.4f}")

# ---------------- Rolling Z-Score ----------------
spread_series = pd.Series(st.session_state.SPREAD)
def rolling_z_score(spread_series, window):
    if len(spread_series) < window:
        return pd.Series([0]*len(spread_series))
    rolling_mean = spread_series.rolling(window).mean()
    rolling_std = spread_series.rolling(window).std()
    z_score_series = (spread_series - rolling_mean) / rolling_std
    z_score_series = z_score_series.fillna(0)
    return z_score_series

z_score_series = rolling_z_score(spread_series, rolling_window)

# ---------------- Alerts ----------------
if len(z_score_series) > 0:
    current_z = z_score_series.iloc[-1]
    if current_z > high_alert:
        st.markdown(f"<h3 style='color:red'>High Spread Alert! Z-Score = {current_z:.2f}</h3>", unsafe_allow_html=True)
    elif current_z < low_alert:
        st.markdown(f"<h3 style='color:orange'>Low Spread Alert! Z-Score = {current_z:.2f}</h3>", unsafe_allow_html=True)
    else:
        st.markdown(f"<h4 style='color:green'>Z-Score = {current_z:.2f}</h4>", unsafe_allow_html=True)

# ---------------- Z-Score Chart with Alert Dots ----------------
df = pd.DataFrame({
    "Z-Score": z_score_series,
    "Alert": ["Normal"]*len(z_score_series)
})
df.loc[df["Z-Score"] > high_alert, "Alert"] = "High"
df.loc[df["Z-Score"] < low_alert, "Alert"] = "Low"
df["Index"] = df.index
df["Color"] = np.where(df["Alert"] == "High", "red",
                       np.where(df["Alert"] == "Low", "orange", "green"))

line = alt.Chart(df).mark_line(color="green").encode(
    x="Index",
    y="Z-Score"
)
points = alt.Chart(df).mark_point(size=80).encode(
    x="Index",
    y="Z-Score",
    color=alt.Color("Color:N", scale=None)
)
st.altair_chart(line + points, use_container_width=True)

# ---------------- Rolling Correlation ----------------
btc_series = pd.Series(st.session_state.BTCUSDT)
eth_series = pd.Series(st.session_state.ETHUSDT)
if len(btc_series) >= rolling_window:
    rolling_corr = btc_series.rolling(rolling_window).corr(eth_series)
else:
    rolling_corr = pd.Series([np.nan]*len(btc_series))

st.subheader("Rolling Correlation BTC vs ETH")
st.line_chart(pd.DataFrame(rolling_corr, columns=["Rolling Corr"]))

alerts_corr = rolling_corr < low_corr_threshold
df_corr = pd.DataFrame({
    "Rolling Corr": rolling_corr,
    "Alert": alerts_corr,
    "Index": rolling_corr.index
})

line_corr = alt.Chart(df_corr).mark_line(color="blue").encode(
    x="Index",
    y="Rolling Corr"
)
points_corr = alt.Chart(df_corr).mark_point(size=80).encode(
    x="Index",
    y="Rolling Corr",
    color=alt.Color("Alert:N", scale=None)
)
st.altair_chart(line_corr + points_corr, use_container_width=True)

# ---------------- ADF Test ----------------
st.subheader("ADF Test for Spread")
if st.button("Run ADF Test"):
    spread_series = pd.Series(st.session_state.SPREAD)
    if len(spread_series) < rolling_window:
        st.warning("Not enough data for ADF test")
        st.session_state.adf_result = None
    else:
        result = adfuller(spread_series)
        st.session_state.adf_result = {
            "ADF Statistic": result[0],
            "p-value": result[1],
            "Critical Values": result[4]
        }

if st.session_state.adf_result:
    res = st.session_state.adf_result
    st.write(f"ADF Statistic: {res['ADF Statistic']:.4f}")
    st.write(f"p-value: {res['p-value']:.4f}")
    st.write("Critical Values:")
    st.json(res["Critical Values"])
    if res['p-value'] < 0.05:
        st.success("Spread is likely stationary → mean-reverting ✅")
    else:
        st.error("Spread is likely non-stationary → not mean-reverting ❌")

# ---------------- CSV Download (Step 8) ----------------
st.subheader("Download Data as CSV")
df_export = pd.DataFrame({
    "BTC": st.session_state.BTCUSDT,
    "ETH": st.session_state.ETHUSDT,
    "Hedge Ratio": st.session_state.HEDGE,
    "Spread": st.session_state.SPREAD,
    "Z-Score": z_score_series
})
csv = df_export.to_csv(index=False).encode('utf-8')
st.download_button(
    label="Download CSV",
    data=csv,
    file_name="crypto_dashboard_data.csv",
    mime="text/csv"
)