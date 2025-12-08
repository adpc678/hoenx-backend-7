from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd

app = FastAPI()

# -----------------------------------------------------
# CORS FOR FRONTEND ACCESS
# -----------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# -----------------------------------------------------
# OHLC Fetcher (Stable version)
# -----------------------------------------------------
def get_ohlc(ticker, interval):
    data = yf.download(
        tickers=ticker,
        period="5d",
        interval=interval,
        auto_adjust=False,
        progress=False
    )

    if data.empty:
        print("⚠ No OHLC returned from Yahoo Finance")
        return pd.DataFrame()

    # Remove rows missing core OHLC
    data = data.dropna(subset=["Open", "High", "Low", "Close"])

    data.reset_index(inplace=True)

    # Ensure correct columns (yfinance changes sometimes)
    rename_map = {}
    if "Datetime" in data.columns:
        rename_map["Datetime"] = "time"
    elif "Date" in data.columns:
        rename_map["Date"] = "time"

    rename_map.update({
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close"
    })

    data.rename(columns=rename_map, inplace=True)

    if "time" not in data.columns:
        print("⚠ No time column found!")
        return pd.DataFrame()

    # Convert timestamp → seconds
    data["time"] = data["time"].astype("int64") // 10**9

    # Sort data ascending by time to avoid chart assertion errors
    data = data.sort_values("time")

    return data[["time", "open", "high", "low", "close"]]


# -----------------------------------------------------
# Swing Structure Detection (HH / LL)
# -----------------------------------------------------
def detect_swings(df):
    swings = []

    if df.empty:
        return swings

    for i in range(2, len(df)-2):
        high = float(df.iloc[i]["high"])
        low = float(df.iloc[i]["low"])

        # HH swing
        if (high > float(df.iloc[i-1]["high"]) and
            high > float(df.iloc[i+1]["high"]) and
            high > float(df.iloc[i-2]["high"]) and
            high > float(df.iloc[i+2]["high"])):
            swings.append({
                "time": int(df.iloc[i]["time"]),
                "type": "HH",
                "price": high
            })

        # LL swing
        if (low < float(df.iloc[i-1]["low"]) and
            low < float(df.iloc[i+1]["low"]) and
            low < float(df.iloc[i-2]["low"]) and
            low < float(df.iloc[i+2]["low"])):
            swings.append({
                "time": int(df.iloc[i]["time"]),
                "type": "LL",
                "price": low
            })

    return swings


# -----------------------------------------------------
# HTF Bias Logic (Simple MSS version)
# -----------------------------------------------------
def get_bias(swings):
    if len(swings) < 3:
        return "Unknown"

    last = swings[-1]
    prev = swings[-3]

    if last["type"] == "HH" and prev["type"] == "HH" and last["price"] > prev["price"]:
        return "Bullish"

    if last["type"] == "LL" and prev["type"] == "LL" and last["price"] < prev["price"]:
        return "Bearish"

    return "Neutral"


# -----------------------------------------------------
# Liquidity Zones: Equal Highs/Lows (BSL/SSL)
# -----------------------------------------------------
def detect_liquidity(df):
    liq = []
    tolerance = 0.1  # small offset threshold

    for i in range(1, len(df)-1):
        hi_now = float(df.iloc[i]["high"])
        hi_prev = float(df.iloc[i-1]["high"])

        lo_now = float(df.iloc[i]["low"])
        lo_prev = float(df.iloc[i-1]["low"])

        # Equal High → Buy-Side Liquidity
        if abs(hi_now - hi_prev) <= tolerance:
            liq.append({
                "time": int(df.iloc[i]["time"]),
                "type": "BSL",
                "level": hi_now
            })

        # Equal Low → Sell-Side Liquidity
        if abs(lo_now - lo_prev) <= tolerance:
            liq.append({
                "time": int(df.iloc[i]["time"]),
                "type": "SSL",
                "level": lo_now
            })

    return liq


# -----------------------------------------------------
# ENDPOINTS
# -----------------------------------------------------

@app.get("/")
def root():
    return {"msg": "🔥 HOENX Backend V6 Running — Smart Money Engine Online 🔥"}


@app.get("/ohlc")
def ohlc(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")
    if df.empty:
        return {"error": "OHLC fetch failed"}
    return df.to_dict(orient="records")


@app.get("/analysis")
def analysis(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")
    swings = detect_swings(df)
    bias = get_bias(swings)
    liquidity = detect_liquidity(df)

    return {
        "ticker": ticker,
        "bias": bias,
        "swings": swings,
        "liquidity": liquidity
    }


