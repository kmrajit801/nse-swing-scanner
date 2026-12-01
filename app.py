from datetime import datetime, timedelta
import io
import os
import sys
import time
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pytz
import requests
import streamlit as st
import yfinance as yf

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="NSE Mon-Fri Top 10 Profit & Loss Analyzer",
    page_icon="📈",
    layout="wide",
)

# --- REFINED WARM SANDSTONE, CHARCOAL & ORANGE THEME + GREEN/RED ENCODING ---
st.markdown(
    """
<style>
    .stApp {
        background-color: #F3EFEA;
        color: #1E293B;
    }
    header[data-testid="stHeader"] {
        background-color: #F3EFEA;
    }
    .main-header {
        background: linear-gradient(135deg, #1E242B 0%, #2D3642 65%, #FF6B00 100%);
        padding: 1.3rem 1.8rem;
        border-radius: 14px;
        color: #FFFFFF;
        margin-bottom: 1.2rem;
        border-bottom: 4px solid #FF6B00;
        box-shadow: 0 6px 20px rgba(30, 36, 43, 0.14);
    }
    .main-header h1 {
        color: #FFFFFF !important;
        margin: 0;
        font-size: 1.7rem;
        font-weight: 700;
        letter-spacing: -0.3px;
    }
    .main-header p {
        color: #E2E8F0;
        margin: 0.35rem 0 0 0;
        font-size: 0.92rem;
    }
    .kpi-card {
        background-color: #FCFBF9;
        border: 1px solid #E2DCD3;
        border-top: 4px solid #FF6B00;
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 3px 10px rgba(30, 36, 43, 0.05);
        height: 100%;
    }
    .kpi-title {
        font-size: 0.76rem;
        font-weight: 700;
        color: #5A6577;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .kpi-value {
        font-size: 1.34rem;
        font-weight: 800;
        color: #18202C;
        margin: 5px 0;
    }
    .badge-bull {
        display: inline-block;
        background-color: #E3F6EC;
        color: #007A3D;
        border: 1px solid #00A859;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .badge-bear {
        display: inline-block;
        background-color: #FDE8E8;
        color: #B91C1C;
        border: 1px solid #E53935;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .badge-neutral {
        display: inline-block;
        background-color: #FFF1E0;
        color: #C2410C;
        border: 1px solid #F97316;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .rec-box-buy {
        background-color: #EDF9F2;
        border: 1.5px solid #00A859;
        border-left: 7px solid #00A859;
        border-radius: 12px;
        padding: 16px 18px;
        margin-top: 12px;
        box-shadow: 0 3px 10px rgba(0, 168, 89, 0.08);
    }
    .rec-box-wait {
        background-color: #FFF6EC;
        border: 1.5px solid #FF6B00;
        border-left: 7px solid #FF6B00;
        border-radius: 12px;
        padding: 16px 18px;
        margin-top: 12px;
        box-shadow: 0 3px 10px rgba(255, 107, 0, 0.08);
    }
    .rec-box-avoid {
        background-color: #FDF0F0;
        border: 1.5px solid #E53935;
        border-left: 7px solid #E53935;
        border-radius: 12px;
        padding: 16px 18px;
        margin-top: 12px;
        box-shadow: 0 3px 10px rgba(229, 57, 53, 0.08);
    }
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
        background-color: #FCFBF9 !important;
        border-color: #D6CFC4 !important;
    }
    div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(135deg, #FF6B00 0%, #E65100 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 700;
        box-shadow: 0 2px 6px rgba(255, 107, 0, 0.25);
    }
    div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
        background: linear-gradient(135deg, #E65100 0%, #BF360C 100%);
        color: white;
    }
    hr {
        border-color: #DCD5CA !important;
    }
</style>
""",
    unsafe_allow_html=True,
)

CHART_PAPER_BG = "#FCFBF9"
CHART_PLOT_BG = "#F8F6F2"
CHART_GRID_COLOR = "#E6E0D6"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}

VARIETIES = {
    "Nifty 50": "https://nsearchives.nseindia.com/content/indices/ind_nifty50list.csv",
    "Nifty Next 50": (
        "https://nsearchives.nseindia.com/content/indices/ind_niftynext50list.csv"
    ),
    "Nifty Midcap 150": (
        "https://nsearchives.nseindia.com/content/indices/ind_niftymidcap150list.csv"
    ),
    "Nifty Smallcap 250": (
        "https://nsearchives.nseindia.com/content/indices/ind_niftysmallcap250list.csv"
    ),
    "Nifty Microcap 250": (
        "https://nsearchives.nseindia.com/content/indices/ind_niftymicrocap250_list.csv"
    ),
    "All Mainboard Equities (2,000+ Stocks)": (
        "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
    ),
    "SME Emerge Stocks": (
        "https://archives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv"
    ),
    "ETFs (Index, Gold, Silver, Sectoral)": (
        "https://archives.nseindia.com/content/equities/eq_etfseclist.csv"
    ),
}


def get_market_status():
  ist = pytz.timezone("Asia/Kolkata")
  now = datetime.now(ist)
  is_weekday = now.weekday() < 5
  market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
  market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
  if is_weekday and market_open <= now <= market_close:
    return "🟢 LIVE MARKET OPEN", now.strftime("%d %b %Y, %I:%M:%S %p IST")
  return "🔴 MARKET CLOSED", now.strftime("%d %b %Y, %I:%M:%S %p IST")


def get_monday_friday_bounds(week_choice):
  ist = pytz.timezone("Asia/Kolkata")
  today = datetime.now(ist).date()
  current_monday = today - timedelta(days=today.weekday())

  if week_choice == "Last Completed Week (Mon–Fri)":
    monday = current_monday - timedelta(days=7)
    friday = monday + timedelta(days=4)
  else:
    monday = current_monday
    friday = monday + timedelta(days=4)

  return monday, friday


@st.cache_data(ttl=1800, show_spinner=False)
def get_weekly_gainers_losers(variety_name, week_choice):
  url = VARIETIES[variety_name]
  res = requests.get(url, headers=HEADERS, timeout=20)
  res.raise_for_status()

  if "<html" in res.text.lower():
    st.error("NSE server temporarily blocked the CSV download. Retry shortly.")
    st.stop()

  df = pd.read_csv(io.StringIO(res.text))
  df.columns = [c.strip().upper() for c in df.columns]

  if "SERIES" in df.columns and "Mainboard" in variety_name:
    df = df[df["SERIES"].str.strip() == "EQ"]

  symbol_col = "SYMBOL" if "SYMBOL" in df.columns else df.columns[0]
  tickers = list(set([f"{str(s).strip()}.NS" for s in df[symbol_col].dropna()]))

  monday, friday = get_monday_friday_bounds(week_choice)
  fetch_start = (monday - timedelta(days=1)).strftime("%Y-%m-%d")
  fetch_end = (friday + timedelta(days=2)).strftime("%Y-%m-%d")

  all_opens = []
  all_closes = []
  batch_size = 300

  for i in range(0, len(tickers), batch_size):
    batch = tickers[i : i + batch_size]
    data = yf.download(
        batch,
        start=fetch_start,
        end=fetch_end,
        interval="1d",
        progress=False,
        auto_adjust=True,
        threads=True,
    )
    if not data.empty and "Close" in data and "Open" in data:
      mask = (data.index.date >= monday) & (data.index.date <= friday)
      week_data = data.loc[mask]
      if not week_data.empty:
        all_opens.append(week_data["Open"])
        all_closes.append(week_data["Close"])
    if len(tickers) > batch_size:
      time.sleep(0.5)

  if not all_closes:
    return (
        pd.DataFrame(columns=["Ticker", "Weekly Return (%)", "Symbol"]),
        pd.DataFrame(columns=["Ticker", "Weekly Return (%)", "Symbol"]),
        monday,
        friday,
    )

  open_df = pd.concat(all_opens, axis=1)
  close_df = pd.concat(all_closes, axis=1)

  mon_open = open_df.bfill().iloc[0]
  fri_close = close_df.ffill().iloc[-1]

  weekly_ret = ((fri_close - mon_open) / mon_open) * 100
  weekly_ret = weekly_ret[(weekly_ret < 150) & (weekly_ret > -90)].dropna()

  gainers = (
      weekly_ret[weekly_ret > 0]
      .sort_values(ascending=False)
      .head(10)
      .reset_index()
  )
  gainers.columns = ["Ticker", "Weekly Return (%)"]
  gainers["Symbol"] = gainers["Ticker"].str.replace(".NS", "", regex=False)

  losers = (
      weekly_ret[weekly_ret < 0]
      .sort_values(ascending=True)
      .head(10)
      .reset_index()
  )
  losers.columns = ["Ticker", "Weekly Return (%)"]
  losers["Symbol"] = losers["Ticker"].str.replace(".NS", "", regex=False)

  return gainers, losers, monday, friday


@st.cache_data(ttl=1800, show_spinner=False)
def get_weekly_ohlc_table(symbol, monday, friday):
  ticker = f"{symbol}.NS"
  fetch_start = (monday - timedelta(days=5)).strftime("%Y-%m-%d")
  fetch_end = (friday + timedelta(days=2)).strftime("%Y-%m-%d")

  df = yf.download(
      ticker,
      start=fetch_start,
      end=fetch_end,
      interval="1d",
      progress=False,
      auto_adjust=True,
  )
  if df.empty:
    return pd.DataFrame(), 0.0

  if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

  df["Prev Close"] = df["Close"].shift(1)
  df["Intraday Shift (%)"] = ((df["Close"] - df["Open"]) / df["Open"]) * 100
  df["Daily Change (%)"] = (
      (df["Close"] - df["Prev Close"]) / df["Prev Close"]
  ) * 100
  df["Day Range (₹)"] = df["High"] - df["Low"]

  week_df = df.loc[
      (df.index.date >= monday) & (df.index.date <= friday)
  ].copy()
  if week_df.empty:
    return pd.DataFrame(), 0.0

  net_week_shift = (
      (week_df["Close"].iloc[-1] - week_df["Open"].iloc[0])
      / week_df["Open"].iloc[0]
  ) * 100

  table_df = pd.DataFrame({
      "Day": week_df.index.strftime("%A"),
      "Date": week_df.index.strftime("%d %b %Y"),
      "Open (₹)": week_df["Open"].round(2),
      "High (₹)": week_df["High"].round(2),
      "Low (₹)": week_df["Low"].round(2),
      "Close (₹)": week_df["Close"].round(2),
      "Intraday Shift (%)": week_df["Intraday Shift (%)"].round(2),
      "Daily Change (%)": week_df["Daily Change (%)"].round(2),
      "Day Range (₹)": week_df["Day Range (₹)"].round(2),
      "Volume": week_df["Volume"].fillna(0).astype(int),
  })

  return table_df, float(net_week_shift)


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_nse_delivery_pct(symbol):
  try:
    session = requests.Session()
    session.get("https://www.nseindia.com", headers=HEADERS, timeout=4)
    api_url = f"https://www.nseindia.com/api/quote-equity?symbol={symbol}&section=trade_info"
    r = session.get(api_url, headers=HEADERS, timeout=4)
    if r.status_code == 200:
      data = r.json()
      deliv = data.get("securityWiseDP", {}).get("deliveryToTradedQuantity")
      if deliv is not None:
        return float(deliv)
  except Exception:
    pass
  return None


@st.cache_data(ttl=900, show_spinner=False)
def analyze_stock_full(symbol, fast_scan=False):
  ticker = f"{symbol}.NS"
  try:
    hist = yf.download(
        ticker, period="6mo", interval="1d", progress=False, auto_adjust=True
    )
    if hist is None or hist.empty or len(hist) < 20:
      return None

    if isinstance(hist.columns, pd.MultiIndex):
      hist.columns = hist.columns.get_level_values(0)

    hist = hist.dropna(subset=["Close", "Open", "High", "Low"]).copy()
    if len(hist) < 20:
      return None

    live_price = float(hist["Close"].iloc[-1])
    prev_close = (
        float(hist["Close"].iloc[-2]) if len(hist) >= 2 else live_price
    )
    day_high = float(hist["High"].iloc[-1])
    day_low = float(hist["Low"].iloc[-1])
    info_dict = {}
    delivery_pct = None

    if not fast_scan:
      try:
        tk = yf.Ticker(ticker)
        fast = tk.fast_info
        if fast.get("lastPrice"):
          live_price = float(fast["lastPrice"])
        if fast.get("previousClose"):
          prev_close = float(fast["previousClose"])
        if fast.get("dayHigh"):
          day_high = float(fast["dayHigh"])
        if fast.get("dayLow"):
          day_low = float(fast["dayLow"])
        info_dict = tk.info or {}
      except Exception:
        pass
      delivery_pct = fetch_nse_delivery_pct(symbol)

    day_chg = live_price - prev_close
    day_chg_pct = (day_chg / prev_close) * 100 if prev_close else 0.0

    # 1. Trend: 20 EMA & 50 EMA
    hist["EMA_20"] = hist["Close"].ewm(span=20, adjust=False).mean()
    hist["EMA_50"] = hist["Close"].ewm(span=50, adjust=False).mean()

    # 2. Momentum: RSI (14-period)
    delta = hist["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    hist["RSI"] = (100 - (100 / (1 + rs))).fillna(50.0)

    # 3. Trend Shift: MACD (12, 26, 9)
    ema_12 = hist["Close"].ewm(span=12, adjust=False).mean()
    ema_26 = hist["Close"].ewm(span=26, adjust=False).mean()
    hist["MACD"] = ema_12 - ema_26
    hist["MACD_Signal"] = hist["MACD"].ewm(span=9, adjust=False).mean()
    hist["MACD_Hist"] = hist["MACD"] - hist["MACD_Signal"]

    # 4. Conviction: Volume & 20-day Volume SMA
    hist["Vol_SMA_20"] = hist["Volume"].rolling(window=20).mean()
    vol_sma_now = hist["Vol_SMA_20"].iloc[-1]
    vol_ratio = (
        float(hist["Volume"].iloc[-1] / vol_sma_now)
        if pd.notna(vol_sma_now) and vol_sma_now > 0
        else 1.0
    )

    # 5. Volatility & Risk: ATR (14) & Bollinger Bands (20, 2)
    high_low = hist["High"] - hist["Low"]
    high_close = (hist["High"] - hist["Close"].shift()).abs()
    low_close = (hist["Low"] - hist["Close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    hist["ATR_14"] = tr.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()

    hist["BB_Mid"] = hist["Close"].rolling(window=20).mean()
    bb_std = hist["Close"].rolling(window=20).std()
    hist["BB_Upper"] = hist["BB_Mid"] + (2 * bb_std)
    hist["BB_Lower"] = hist["BB_Mid"] - (2 * bb_std)
    hist["BB_Width"] = (hist["BB_Upper"] - hist["BB_Lower"]) / hist["BB_Mid"]

    # Auto Trendline (Linear Regression over last 30 trading days)
    recent_len = min(30, len(hist))
    recent_slice = hist.tail(recent_len)
    x_idx = np.arange(recent_len)
    slope, intercept = np.polyfit(x_idx, recent_slice["Close"].values, 1)
    hist["Trendline"] = np.nan
    hist.iloc[-recent_len:, hist.columns.get_loc("Trendline")] = (
        slope * x_idx + intercept
    )

    ema20_now = float(hist["EMA_20"].iloc[-1])
    ema50_now = float(hist["EMA_50"].iloc[-1])
    rsi_now = float(hist["RSI"].iloc[-1])
    macd_now = float(hist["MACD"].iloc[-1])
    sig_now = float(hist["MACD_Signal"].iloc[-1])
    macd_hist_now = float(hist["MACD_Hist"].iloc[-1])
    macd_hist_prev = (
        float(hist["MACD_Hist"].iloc[-2])
        if len(hist) >= 2
        else macd_hist_now
    )
    atr_now = (
        float(hist["ATR_14"].iloc[-1])
        if pd.notna(hist["ATR_14"].iloc[-1])
        else live_price * 0.02
    )
    bb_width_now = (
        float(hist["BB_Width"].iloc[-1])
        if pd.notna(hist["BB_Width"].iloc[-1])
        else 0.05
    )
    bb_width_avg = (
        float(hist["BB_Width"].tail(60).mean())
        if pd.notna(hist["BB_Width"].tail(60).mean())
        else bb_width_now
    )

    rule_1_trend = (live_price > ema20_now) and (ema20_now > ema50_now)
    rule_2_rsi = 55 <= rsi_now <= 68
    rule_3_macd = (macd_now > sig_now) and (macd_hist_now >= macd_hist_prev)
    rule_4_vol = vol_ratio >= 1.5 and (
        delivery_pct is None or delivery_pct >= 45.0
    )
    rule_5_bb_squeeze = bb_width_now <= bb_width_avg * 1.15

    score = int(
        sum(
            [rule_1_trend, rule_2_rsi, rule_3_macd, rule_4_vol, rule_5_bb_squeeze]
        )
    )

    stop_loss = live_price - (1.5 * atr_now)
    risk_per_share = max(live_price - stop_loss, 0.01)
    target_1 = live_price + (2.0 * risk_per_share)

    if rsi_now < 35 and live_price < ema20_now:
      verdict = "BEARISH DOWNTREND (AVOID)"
      verdict_type = "avoid"
      reason = (
          f"RSI is weak at {rsi_now:.1f} and price is below 20 EMA"
          f" (₹{ema20_now:,.2f}). Wait for a confirmed reversal above 20 EMA."
      )
    elif rsi_now > 72:
      verdict = "AVOID CHASING (OVERBOUGHT)"
      verdict_type = "avoid"
      reason = (
          f"RSI is {rsi_now:.1f} (>70). Overextended after weekly rally—wait"
          f" for pullback near 20 EMA (₹{ema20_now:,.2f})."
      )
    elif score >= 4 and rule_1_trend and rule_2_rsi:
      verdict = "STRONG BUY FOR 1-WEEK SWING"
      verdict_type = "buy"
      reason = (
          f"Passed {score}/5 strategy checks: Price > 20 EMA > 50 EMA, RSI in"
          f" sweet spot ({rsi_now:.1f}), and bullish MACD momentum."
      )
    elif score >= 3 and rule_1_trend:
      verdict = "MODERATE BUY / WATCHLIST"
      verdict_type = "wait"
      reason = (
          f"Passed {score}/5 checks. Uptrend is intact above 20 EMA, but wait"
          " for stronger volume (>1.5x) or RSI alignment (55–68)."
      )
    else:
      verdict = "HOLD / DO NOT ENTER"
      verdict_type = "avoid"
      reason = (
          f"Only {score}/5 criteria met. Lacks clean trend alignment or"
          " institutional volume conviction."
      )

    return {
        "hist": hist,
        "info": info_dict,
        "live_price": live_price,
        "day_chg": day_chg,
        "day_chg_pct": day_chg_pct,
        "day_high": day_high,
        "day_low": day_low,
        "ema20": ema20_now,
        "ema50": ema50_now,
        "rsi": rsi_now,
        "macd": macd_now,
        "macd_sig": sig_now,
        "macd_hist": macd_hist_now,
        "vol_ratio": vol_ratio,
        "delivery_pct": delivery_pct,
        "atr": atr_now,
        "bb_squeeze": rule_5_bb_squeeze,
        "slope": float(slope),
        "rules": {
            "1. Trend (Price > 20 EMA > 50 EMA)": rule_1_trend,
            "2. Momentum (RSI 55 - 68)": rule_2_rsi,
            "3. Trend Shift (Bullish MACD)": rule_3_macd,
            "4. Conviction (Vol >= 1.5x / Deliv > 45%)": rule_4_vol,
            "5. Volatility (BB Squeeze / Controlled)": rule_5_bb_squeeze,
        },
        "score": score,
        "verdict": verdict,
        "verdict_type": verdict_type,
        "reason": reason,
        "stop_loss": stop_loss,
        "target_1": target_1,
    }
  except Exception:
    return None


# --- HEADER BANNER ---
mkt_status, ist_time = get_market_status()
st.markdown(
    f"""
<div class="main-header">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
        <div>
            <h1>🟠 NSE Monday–Friday Top 10 Profit & Loss Command Center</h1>
            <p>Strict Mon Open → Fri Close Performance • Custom Stock Search • Daily OHLC Shift • 20/50 EMA • RSI • MACD • Bollinger & ATR</p>
        </div>
        <div style="text-align:right; background:rgba(255,255,255,0.14); padding:8px 14px; border-radius:10px; border:1px solid rgba(255,255,255,0.25);">
            <div style="font-weight:700; font-size:0.95rem;">{mkt_status}</div>
            <div style="font-size:0.8rem; color:#F8FAFC;">{ist_time}</div>
        </div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# --- TOP CONTROLS: VARIETY, WEEK, & CUSTOM STOCK SEARCH ---
ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.8, 1.5, 0.85, 0.85])
with ctrl1:
  selected_variety = st.selectbox(
      "Select Market Variety:", list(VARIETIES.keys())
  )
with ctrl2:
  week_choice = st.selectbox(
      "Select Monday–Friday Window:",
      ["Current Week (Mon–Fri)", "Last Completed Week (Mon–Fri)"],
  )
with ctrl3:
  st.write("")
  st.write("")
  if st.button("🔄 Refresh Live", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
with ctrl4:
  st.write("")
  st.write("")
  auto_refresh = st.checkbox("Auto (60s)", value=False)

# --- FAVORITE STOCK SEARCH BAR ---
with st.form(key="stock_search_form", clear_on_submit=False):
  s_col1, s_col2, s_col3 = st.columns([3.2, 1, 0.9])
  with s_col1:
    search_input = st.text_input(
        "Search Any Favorite NSE Stock Symbol:",
        placeholder="e.g., RELIANCE, TATAMOTORS, IRCTC, SUZLON, ZOMATO, HAL",
        label_visibility="collapsed",
    )
  with s_col2:
    search_submitted = st.form_submit_button(
        "🔍 Search Stock", use_container_width=True
    )
  with s_col3:
    clear_search = st.form_submit_button(
        "✖ Reset Top 10", use_container_width=True
    )

if search_submitted and search_input.strip():
  cleaned_sym = (
      search_input.strip().upper().replace(".NS", "").replace(".BO", "")
  )
  st.session_state.custom_search_symbol = cleaned_sym
  st.session_state.selected_symbol = cleaned_sym

if clear_search:
  st.session_state.custom_search_symbol = None

with st.spinner(
    f"Calculating Mon–Fri Profit & Loss movers for {selected_variety}..."
):
  top_10_profit, top_10_loss, mon_date, fri_date = get_weekly_gainers_losers(
      selected_variety, week_choice
  )

st.info(
    f"📅 **Evaluation Window:** Monday **{mon_date.strftime('%d %b %Y')}**"
    f" (Market Open) → Friday **{fri_date.strftime('%d %b %Y')}** (Latest /"
    " Friday Close). Click **any bar** in either chart below or use the"
    " **Search Stock** bar above to inspect any NSE stock."
)

if top_10_profit.empty and top_10_loss.empty:
  st.warning(
      "No trading data found for the selected Monday–Friday window yet. Switch"
      " to **Last Completed Week (Mon–Fri)** above."
  )
  st.stop()

# --- SIDE-BY-SIDE TOP 10 PROFIT (GREEN) & TOP 10 LOSS (RED) CHARTS ---
if "selected_symbol" not in st.session_state:
  st.session_state.selected_symbol = (
      top_10_profit.iloc[0]["Symbol"]
      if not top_10_profit.empty
      else top_10_loss.iloc[0]["Symbol"]
  )

chart_profit_col, chart_loss_col = st.columns(2)

with chart_profit_col:
  if not top_10_profit.empty:
    fig_profit = px.bar(
        top_10_profit.iloc[::-1],
        x="Weekly Return (%)",
        y="Symbol",
        orientation="h",
        text=top_10_profit.iloc[::-1]["Weekly Return (%)"].apply(
            lambda x: f"+{x:.2f}%"
        ),
        color="Weekly Return (%)",
        color_continuous_scale=["#81C784", "#00A859", "#00695C"],
        title="🟢 Top 10 Weekly PROFIT Stocks (Mon–Fri)",
    )
    fig_profit.update_traces(textposition="outside")
    fig_profit.update_layout(
        height=400,
        plot_bgcolor=CHART_PLOT_BG,
        paper_bgcolor=CHART_PAPER_BG,
        yaxis_title="",
        xaxis_title="Weekly Profit (%)",
        coloraxis_showscale=False,
        margin=dict(l=14, r=48, t=48, b=14),
    )
    fig_profit.update_xaxes(showgrid=True, gridcolor=CHART_GRID_COLOR)
    event_profit = st.plotly_chart(
        fig_profit,
        key="profit_chart",
        on_select="rerun",
        selection_mode="points",
        use_container_width=True,
    )
    if (
        event_profit
        and event_profit.selection
        and event_profit.selection.points
    ):
      st.session_state.custom_search_symbol = None
      st.session_state.selected_symbol = event_profit.selection.points[0]["y"]
  else:
    st.info("No stocks in profit for this window.")

with chart_loss_col:
  if not top_10_loss.empty:
    loss_plot_df = top_10_loss.iloc[::-1]
    fig_loss = px.bar(
        loss_plot_df,
        x="Weekly Return (%)",
        y="Symbol",
        orientation="h",
        text=loss_plot_df["Weekly Return (%)"].apply(lambda x: f"{x:.2f}%"),
        color="Weekly Return (%)",
        color_continuous_scale=["#B71C1C", "#E53935", "#FF8A80"],
        title="🔴 Top 10 Weekly LOSS Stocks (Mon–Fri)",
    )
    fig_loss.update_traces(textposition="outside")
    fig_loss.update_layout(
        height=400,
        plot_bgcolor=CHART_PLOT_BG,
        paper_bgcolor=CHART_PAPER_BG,
        yaxis_title="",
        xaxis_title="Weekly Loss (%)",
        coloraxis_showscale=False,
        margin=dict(l=48, r=14, t=48, b=14),
    )
    fig_loss.update_xaxes(showgrid=True, gridcolor=CHART_GRID_COLOR)
    event_loss = st.plotly_chart(
        fig_loss,
        key="loss_chart",
        on_select="rerun",
        selection_mode="points",
        use_container_width=True,
    )
    if event_loss and event_loss.selection and event_loss.selection.points:
      st.session_state.custom_search_symbol = None
      st.session_state.selected_symbol = event_loss.selection.points[0]["y"]
  else:
    st.info("No stocks in loss for this window.")

# Keep custom searched symbol active if user searched for one; otherwise validate against Top 20
valid_symbols = list(top_10_profit["Symbol"]) + list(top_10_loss["Symbol"])
if st.session_state.get("custom_search_symbol"):
  clicked_symbol = st.session_state.custom_search_symbol
else:
  if st.session_state.selected_symbol not in valid_symbols and valid_symbols:
    st.session_state.selected_symbol = valid_symbols[0]
  clicked_symbol = st.session_state.selected_symbol

# --- RUN FULL ANALYSIS ON SELECTED OR SEARCHED STOCK ---
res = analyze_stock_full(clicked_symbol, fast_scan=False)
if res is None:
  st.error(
      f"❌ Could not find NSE data for symbol **'{clicked_symbol}'**. Please"
      " verify the exact NSE ticker symbol (e.g., `TATAMOTORS`, `SBIN`,"
      " `INFY`, `HAL`) and try again."
  )
  st.stop()

hist_df = res["hist"]
info = res["info"]

st.markdown("---")

# --- REAL-TIME STATUS & KPI ROW ---
source_tag = (
    "🔎 Custom Searched Stock"
    if st.session_state.get("custom_search_symbol")
    else "📊 Selected from Top 10"
)
st.subheader(
    f"⚡ Real-Time Status & Strategy KPIs: {clicked_symbol} ({source_tag})"
)

is_day_bull = res["day_chg"] >= 0
day_badge_cls = "badge-bull" if is_day_bull else "badge-bear"
day_sign = "+" if is_day_bull else ""

k1, k2, k3, k4, k5, k6 = st.columns(6)

with k1:
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">Live Price (CMP)</div>
        <div class="kpi-value">₹{res['live_price']:,.2f}</div>
        <span class="{day_badge_cls}">{day_sign}₹{res['day_chg']:.2f} ({day_sign}{res['day_chg_pct']:.2f}%)</span>
    </div>""",
      unsafe_allow_html=True,
  )

with k2:
  trend_bull = res["rules"]["1. Trend (Price > 20 EMA > 50 EMA)"]
  t_cls = "badge-bull" if trend_bull else "badge-bear"
  t_txt = "BULLISH ALIGNED" if trend_bull else "BEARISH / MIXED"
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">1. EMA Trend</div>
        <div class="kpi-value">₹{res['ema20']:,.1f}</div>
        <span class="{t_cls}">{t_txt}</span>
    </div>""",
      unsafe_allow_html=True,
  )

with k3:
  rsi_val = res["rsi"]
  if 55 <= rsi_val <= 68:
    r_cls, r_txt = "badge-bull", "SWEET SPOT (55-68)"
  elif rsi_val > 68:
    r_cls, r_txt = "badge-bear", "OVERBOUGHT (>68)"
  else:
    r_cls, r_txt = "badge-neutral", "WEAK / OVERSOLD (<55)"
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">2. RSI (14-Day)</div>
        <div class="kpi-value">{rsi_val:.1f}</div>
        <span class="{r_cls}">{r_txt}</span>
    </div>""",
      unsafe_allow_html=True,
  )

with k4:
  macd_bull = res["rules"]["3. Trend Shift (Bullish MACD)"]
  m_cls = "badge-bull" if macd_bull else "badge-bear"
  m_txt = "BULLISH CROSS" if macd_bull else "BEARISH / FADING"
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">3. MACD (12,26,9)</div>
        <div class="kpi-value">{res['macd']:.2f}</div>
        <span class="{m_cls}">{m_txt}</span>
    </div>""",
      unsafe_allow_html=True,
  )

with k5:
  vol_bull = res["vol_ratio"] >= 1.5
  v_cls = "badge-bull" if vol_bull else "badge-neutral"
  deliv_str = (
      f" | Del: {res['delivery_pct']:.1f}%" if res["delivery_pct"] else ""
  )
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">4. Vol & Delivery</div>
        <div class="kpi-value">{res['vol_ratio']:.2f}x Avg</div>
        <span class="{v_cls}">{'HIGH CONVICTION' if vol_bull else 'NORMAL VOL'}{deliv_str}</span>
    </div>""",
      unsafe_allow_html=True,
  )

with k6:
  st.markdown(
      f"""
    <div class="kpi-card">
        <div class="kpi-title">5. ATR Risk & Target</div>
        <div class="kpi-value" style="font-size:1.1rem;">SL: ₹{res['stop_loss']:,.1f}</div>
        <span class="badge-bull">TGT: ₹{res['target_1']:,.1f}</span>
    </div>""",
      unsafe_allow_html=True,
  )

# --- STRATEGY VERDICT BOX ---
box_class = f"rec-box-{res['verdict_type']}"
verdict_color = (
    "#007A3D"
    if res["verdict_type"] == "buy"
    else ("#C2410C" if res["verdict_type"] == "wait" else "#B91C1C")
)

st.markdown(
    f"""
<div class="{box_class}">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
        <h3 style="margin:0; color:{verdict_color};">🎯 Strategy Verdict: {res['verdict']} (Score: {res['score']}/5)</h3>
        <span style="font-weight:700; color:#334155;">Intraday Range: ₹{res['day_low']:,.2f} – ₹{res['day_high']:,.2f} | 14-ATR: ₹{res['atr']:,.2f}</span>
    </div>
    <p style="margin:8px 0 0 0; font-size:0.98rem; color:#1E293B;"><b>Analysis:</b> {res['reason']}</p>
</div>
""",
    unsafe_allow_html=True,
)

# --- MONDAY-TO-FRIDAY DAILY SHIFT TABLE ---
st.write("")
st.subheader(
    f"📅 Day-by-Day Weekly Shift Breakdown: {clicked_symbol}"
    f" ({mon_date.strftime('%d %b')} – {fri_date.strftime('%d %b %Y')})"
)

weekly_ohlc_df, net_shift_pct = get_weekly_ohlc_table(
    clicked_symbol, mon_date, fri_date
)

if not weekly_ohlc_df.empty:
  shift_badge = "badge-bull" if net_shift_pct >= 0 else "badge-bear"
  shift_sign = "+" if net_shift_pct >= 0 else ""
  st.markdown(
      f"**Net Mon Open → Fri/Latest Close Shift:** "
      f"<span class='{shift_badge}'>{shift_sign}{net_shift_pct:.2f}%</span> "
      f"&nbsp;|&nbsp; **Mon Open:** ₹{weekly_ohlc_df['Open (₹)'].iloc[0]:,.2f} "
      f"&nbsp;→&nbsp; **Latest Close:**"
      f" ₹{weekly_ohlc_df['Close (₹)'].iloc[-1]:,.2f}",
      unsafe_allow_html=True,
  )

  def color_shift_cells(val):
    if isinstance(val, (int, float)):
      if val > 0:
        return "background-color: #E3F6EC; color: #007A3D; font-weight: 700;"
      elif val < 0:
        return "background-color: #FDE8E8; color: #B91C1C; font-weight: 700;"
    return ""

  styled_ohlc = (
      weekly_ohlc_df.style.format({
          "Open (₹)": "₹{:,.2f}",
          "High (₹)": "₹{:,.2f}",
          "Low (₹)": "₹{:,.2f}",
          "Close (₹)": "₹{:,.2f}",
          "Intraday Shift (%)": "{:+.2f}%",
          "Daily Change (%)": "{:+.2f}%",
          "Day Range (₹)": "₹{:,.2f}",
          "Volume": "{:,}",
      }).map(
          color_shift_cells,
          subset=["Intraday Shift (%)", "Daily Change (%)"],
      )
  )

  st.dataframe(styled_ohlc, hide_index=True, use_container_width=True)
else:
  st.info("Daily breakdown not available for the selected date range.")

st.write("")

# --- 4-PANEL TECHNICAL CHART & FUNDAMENTAL SNAPSHOT ---
chart_col, fund_col = st.columns([1.85, 1])

with chart_col:
  st.subheader(
      "📊 Multi-Indicator Technical Chart (Bollinger Bands, EMA, Trendline,"
      " RSI, MACD)"
  )
  plot_df = hist_df.tail(75)

  fig_tech = make_subplots(
      rows=4,
      cols=1,
      shared_xaxes=True,
      vertical_spacing=0.04,
      row_heights=[0.50, 0.14, 0.18, 0.18],
      subplot_titles=(
          f"{clicked_symbol} Price + 20/50 EMA + Bollinger Bands (20,2) +"
          " Trendline & 1.5x ATR Stop-Loss",
          "Volume vs 20-Day Volume SMA",
          "RSI (14) — Shaded Green Zone = Optimal Momentum (55–68)",
          "MACD (12, 26, 9) — Green/Red Histogram & Signal Crossover",
      ),
  )

  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["BB_Upper"],
          line=dict(color="rgba(255, 107, 0, 0.50)", width=1.1, dash="dot"),
          name="BB Upper",
      ),
      row=1,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["BB_Lower"],
          line=dict(color="rgba(255, 107, 0, 0.50)", width=1.1, dash="dot"),
          fill="tonexty",
          fillcolor="rgba(255, 107, 0, 0.08)",
          name="BB Lower",
      ),
      row=1,
      col=1,
  )
  fig_tech.add_trace(
      go.Candlestick(
          x=plot_df.index,
          open=plot_df["Open"],
          high=plot_df["High"],
          low=plot_df["Low"],
          close=plot_df["Close"],
          increasing_line_color="#00A859",
          decreasing_line_color="#E53935",
          name="Price",
      ),
      row=1,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["EMA_20"],
          line=dict(color="#0284C7", width=2),
          name="20 EMA",
      ),
      row=1,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["EMA_50"],
          line=dict(color="#7C3AED", width=2),
          name="50 EMA",
      ),
      row=1,
      col=1,
  )

  trend_color = "#00A859" if res["slope"] >= 0 else "#E53935"
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["Trendline"],
          line=dict(color=trend_color, width=2.5, dash="dash"),
          name="30D Trendline",
      ),
      row=1,
      col=1,
  )

  fig_tech.add_hline(
      y=res["stop_loss"],
      line_dash="dash",
      line_color="#E53935",
      annotation_text=f"1.5x ATR Stop-Loss (₹{res['stop_loss']:,.1f})",
      annotation_position="bottom left",
      row=1,
      col=1,
  )

  vol_colors = [
      "#00A859" if c >= o else "#E53935"
      for c, o in zip(plot_df["Close"], plot_df["Open"])
  ]
  fig_tech.add_trace(
      go.Bar(
          x=plot_df.index,
          y=plot_df["Volume"],
          marker_color=vol_colors,
          name="Volume",
      ),
      row=2,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["Vol_SMA_20"],
          line=dict(color="#FF6B00", width=1.8),
          name="20D Vol SMA",
      ),
      row=2,
      col=1,
  )

  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["RSI"],
          line=dict(color="#FF6B00", width=2),
          name="RSI (14)",
      ),
      row=3,
      col=1,
  )
  fig_tech.add_hrect(
      y0=55,
      y1=68,
      fillcolor="rgba(0, 168, 89, 0.16)",
      line_width=0,
      row=3,
      col=1,
  )
  fig_tech.add_hline(
      y=70, line_dash="dot", line_color="#E53935", row=3, col=1
  )
  fig_tech.add_hline(
      y=30, line_dash="dot", line_color="#64748B", row=3, col=1
  )

  hist_colors = [
      "#00A859" if val >= 0 else "#E53935" for val in plot_df["MACD_Hist"]
  ]
  fig_tech.add_trace(
      go.Bar(
          x=plot_df.index,
          y=plot_df["MACD_Hist"],
          marker_color=hist_colors,
          name="MACD Hist",
      ),
      row=4,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["MACD"],
          line=dict(color="#00A859", width=1.8),
          name="MACD Line",
      ),
      row=4,
      col=1,
  )
  fig_tech.add_trace(
      go.Scatter(
          x=plot_df.index,
          y=plot_df["MACD_Signal"],
          line=dict(color="#E53935", width=1.5),
          name="Signal Line",
      ),
      row=4,
      col=1,
  )

  fig_tech.update_layout(
      height=820,
      plot_bgcolor=CHART_PLOT_BG,
      paper_bgcolor=CHART_PAPER_BG,
      xaxis_rangeslider_visible=False,
      showlegend=True,
      legend=dict(
          orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
      ),
      margin=dict(l=14, r=14, t=58, b=14),
  )
  fig_tech.update_xaxes(showgrid=True, gridcolor=CHART_GRID_COLOR)
  fig_tech.update_yaxes(showgrid=True, gridcolor=CHART_GRID_COLOR)
  st.plotly_chart(fig_tech, use_container_width=True)

with fund_col:
  st.subheader("✅ 5-Point Strategy Checklist")
  for rule_name, passed in res["rules"].items():
    icon = "🟢 PASS" if passed else "🔴 FAIL"
    bg = "#EDF9F2" if passed else "#FDF0F0"
    border = "#00A859" if passed else "#E53935"
    st.markdown(
        f"""
        <div style="background:{bg}; border-left:5px solid {border}; padding:9px 12px; border-radius:8px; margin-bottom:7px; display:flex; justify-content:space-between; box-shadow:0 1px 4px rgba(0,0,0,0.04);">
            <span style="font-size:0.88rem; font-weight:600; color:#1E293B;">{rule_name}</span>
            <span style="font-size:0.85rem; font-weight:700;">{icon}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

  st.write("")
  st.subheader("🏛️ Fundamental Health Check")
  mcap_cr = info.get("marketCap", 0) / 1e7 if info.get("marketCap") else 0
  pe_ratio = info.get("trailingPE", "N/A")
  pb_ratio = info.get("priceToBook", "N/A")
  roe = (
      f"{info.get('returnOnEquity', 0) * 100:.2f}%"
      if info.get("returnOnEquity")
      else "N/A"
  )
  debt_eq = info.get("debtToEquity", "N/A")
  profit_margin = (
      f"{info.get('profitMargins', 0) * 100:.2f}%"
      if info.get("profitMargins")
      else "N/A"
  )

  fund_df = pd.DataFrame({
      "Metric": [
          "Sector",
          "Market Cap",
          "Trailing P/E",
          "Price to Book (P/B)",
          "Return on Equity (ROE)",
          "Debt to Equity",
          "Profit Margin",
          "52-Week High",
          "52-Week Low",
          "NSE Delivery %",
      ],
      "Value": [
          info.get("sector", "N/A"),
          f"₹{mcap_cr:,.0f} Cr" if mcap_cr else "N/A",
          f"{pe_ratio:.2f}" if isinstance(pe_ratio, (int, float)) else "N/A",
          f"{pb_ratio:.2f}" if isinstance(pb_ratio, (int, float)) else "N/A",
          roe,
          f"{debt_eq:.2f}" if isinstance(debt_eq, (int, float)) else "N/A",
          profit_margin,
          f"₹{info.get('fiftyTwoWeekHigh', 'N/A')}",
          f"₹{info.get('fiftyTwoWeekLow', 'N/A')}",
          (
              f"{res['delivery_pct']:.2f}%"
              if res["delivery_pct"] is not None
              else "Check NSE Quote"
          ),
      ],
  })
  st.dataframe(fund_df, hide_index=True, use_container_width=True)

# --- CRASH-PROOF AUTO-RANK ALL 20 STOCKS (PROFIT + LOSS) ---
st.markdown("---")
st.subheader(
    f"🏆 Automated Recommendation Scanner Across Top 10 Profit & Top 10 Loss ({selected_variety})"
)
st.caption(
    "Scans all 20 movers rapidly using cached batch indicators so it never"
    " times out or crashes."
)

scan_key = f"{selected_variety}_{week_choice}"
if st.session_state.get("last_scan_key") != scan_key:
  st.session_state.rank_df = None

if st.button("🚀 Scan & Rank All 20 Stocks Now"):
  combined_df = pd.concat(
      [
          top_10_profit.assign(Category="🟢 Weekly Profit"),
          top_10_loss.assign(Category="🔴 Weekly Loss"),
      ],
      ignore_index=True,
  )
  ranking_rows = []
  prog = st.progress(0)
  total_items = max(len(combined_df), 1)

  for idx, row in combined_df.iterrows():
    sym = row["Symbol"]
    r = analyze_stock_full(sym, fast_scan=True)
    if r is not None:
      ranking_rows.append({
          "Category": row["Category"],
          "Symbol": sym,
          "Mon–Fri Return (%)": round(float(row["Weekly Return (%)"]), 2),
          "Close Price (₹)": round(r["live_price"], 2),
          "RSI (14)": round(r["rsi"], 1),
          "Vol Surge": f"{r['vol_ratio']:.2f}x",
          "Score": r["score"],
          "Strategy Score": f"{r['score']} / 5",
          "Stop-Loss (1.5x ATR)": f"₹{r['stop_loss']:,.2f}",
          "Target (1:2 RR)": f"₹{r['target_1']:,.2f}",
          "Recommendation": r["verdict"],
      })
    prog.progress((idx + 1) / total_items)
    time.sleep(0.15)

  if ranking_rows:
    rank_df = (
        pd.DataFrame(ranking_rows)
        .sort_values(
            by=["Score", "Mon–Fri Return (%)"], ascending=[False, False]
        )
        .drop(columns=["Score"])
    )
    st.session_state.rank_df = rank_df
    st.session_state.last_scan_key = scan_key
  else:
    st.warning("Could not retrieve indicator data right now. Please try again.")

if st.session_state.get("rank_df") is not None:

  def highlight_verdict(val):
    if "STRONG BUY" in str(val):
      return "background-color: #E3F6EC; color: #007A3D; font-weight: bold;"
    elif "MODERATE" in str(val):
      return "background-color: #FFF1E0; color: #C2410C; font-weight: bold;"
    elif "AVOID" in str(val) or "HOLD" in str(val):
      return "background-color: #FDE8E8; color: #B91C1C; font-weight: bold;"
    return ""

  st.dataframe(
      st.session_state.rank_df.style.map(
          highlight_verdict, subset=["Recommendation"]
      ),
      hide_index=True,
      use_container_width=True,
  )

if auto_refresh:
  time.sleep(60)
  st.rerun()

if __name__ == "__main__":
  from streamlit.web import cli as stcli

  if not os.environ.get("STREAMLIT_RUNNING"):
    os.environ["STREAMLIT_RUNNING"] = "1"
    sys.argv = ["streamlit", "run", os.path.abspath(__file__)]
    sys.exit(stcli.main())