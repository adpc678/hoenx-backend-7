from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd
import numpy as np

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def safe_yahoo(ticker, interval="1d", period="5d"):
    data = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=False,
        progress=False
    )

    if data.empty:
        print("⚠ Empty Download Returned")
        return None
    
    data = data.reset_index()
    # Ensure column naming consistency
    data.columns = [col.capitalize() for col in data.columns]
    # We only need OHLC
    if not all(col in data.columns for col in ["Open", "High", "Low", "Close"]):
        print("⚠ Missing OHLC Columns")
        return None

    data["time"] = data["Datetime"].astype(int) // 10**9 if "Datetime" in data.columns else data["Date"].astype(int) // 10**9
    return data

@app.get("/")
def home():
    return {"status": "HOENX Backend Running 🔥"}

@app.get("/ohlc")
def ohlc(ticker: str):
    df = safe_yahoo(ticker, interval="5m", period="5d")
    if df is None:
        return []

    return [
        {
            "time": int(row["time"]),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
        }
        for _, row in df.iterrows()
    ]

def detect_swings(df):
    swings = []
    df = df.reset_index(drop=True)

    for i in range(2, len(df)-2):
        h = df.at[i, "High"]
        l = df.at[i, "Low"]

        # HH Logic
        if h > df.at[i-1, "High"] and h > df.at[i+1, "High"]:
            swings.append({
                "time": int(df.at[i, "time"]),
                "type": "HH",
                "price": float(h)
            })

        # LL Logic
        if l < df.at[i-1, "Low"] and l < df.at[i+1, "Low"]:
            swings.append({
                "time": int(df.at[i, "time"]),
                "type": "LL",
                "price": float(l)
            })

    return swings

def detect_liquidity(swings):
    liq = []
    for i in range(2, len(swings)):
        prev = swings[i-1]
        curr = swings[i]

        # Bearish Swing Liquidity
        if prev["type"] == "HH" and curr["type"] == "HH" and curr["price"] < prev["price"]:
            liq.append({
                "time": curr["time"],
                "type": "BSL",
                "level": float(curr["price"])
            })

        # Bullish Swing Liquidity
        if prev["type"] == "LL" and curr["type"] == "LL" and curr["price"] > prev["price"]:
            liq.append({
                "time": curr["time"],
                "type": "SSL",
                "level": float(curr["price"])
            })
    return liq


@app.get("/analysis")
def analysis(ticker: str):
    df = safe_yahoo(ticker, interval="1h", period="20d")
    if df is None:
        return {"error": "No data found"}

    swings = detect_swings(df)
    liquidity = detect_liquidity(swings)

    # Market Bias: Simple HH LL logic
    bias = "Neutral"
    if len(swings) > 3:
        if swings[-1]["type"] == "HH":
            bias = "Bullish"
        elif swings[-1]["type"] == "LL":
            bias = "Bearish"

    return {
        "ticker": ticker,
        "bias": bias,
        "swings": swings,
        "liquidity": liquidity
    }
