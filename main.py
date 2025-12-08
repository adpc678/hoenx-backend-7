from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------
# Fetch OHLC Data
# ---------------------------------------
def get_ohlc(ticker, interval):
    data = yf.download(
        tickers=ticker,
        period="7d",
        interval=interval,
        progress=False
    )
    
    if data.empty:
        return pd.DataFrame()

    data.reset_index(inplace=True)

    data.rename(columns={
        "Datetime": "time",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close"
    }, inplace=True)

    data["time"] = data["time"].astype("int64") // 10**9

    return data[["time", "open", "high", "low", "close"]]


# ---------------------------------------
# Swing Structure Detection
# ---------------------------------------
def detect_swings(df):
    swings = []
    if df.empty:
        return swings

    for i in range(2, len(df) - 2):
        high = float(df.iloc[i]["high"])
        low = float(df.iloc[i]["low"])

        if (high > float(df.iloc[i-1]["high"]) and high > float(df.iloc[i+1]["high"]) and
            high > float(df.iloc[i-2]["high"]) and high > float(df.iloc[i+2]["high"])):
            swings.append({
                "time": int(df.iloc[i]["time"]),
                "type": "HH",
                "price": high
            })

        if (low < float(df.iloc[i-1]["low"]) and low < float(df.iloc[i+1]["low"]) and
            low < float(df.iloc[i-2]["low"]) and low < float(df.iloc[i+2]["low"])):
            swings.append({
                "time": int(df.iloc[i]["time"]),
                "type": "LL",
                "price": low
            })

    return swings


# ---------------------------------------
# Higher Timeframe Bias
# ---------------------------------------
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


# ---------------------------------------
# Liquidity Zones (Equal Highs/Lows)
# ---------------------------------------
def detect_liquidity(df):
    liquidity = []
    if df.empty:
        return liquidity

    tolerance = 0.1  # difference allowed for equal levels

    for i in range(1, len(df) - 1):
        # Buy-side Liquidity → Equal Highs
        if abs(float(df.iloc[i]["high"]) - float(df.iloc[i-1]["high"])) <= tolerance:
            liquidity.append({
                "time": int(df.iloc[i]["time"]),
                "type": "BSL",
                "level": float(df.iloc[i]["high"])
            })

        # Sell-side Liquidity → Equal Lows
        if abs(float(df.iloc[i]["low"]) - float(df.iloc[i-1]["low"])) <= tolerance:
            liquidity.append({
                "time": int(df.iloc[i]["time"]),
                "type": "SSL",
                "level": float(df.iloc[i]["low"])
            })

    return liquidity


@app.get("/")
def home():
    return {"msg": "HOENX Backend V5 Online 🚀"}


@app.get("/ohlc")
def ohlc(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")
    return df.to_dict(orient="records") if not df.empty else []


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
