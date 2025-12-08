from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd

app = FastAPI()

# CORS enable
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------
# 🧠 Smart Money Structure + Bias Engine (V2)
# ---------------------------------------------

def get_ohlc(ticker, interval):
    data = yf.download(tickers=ticker, period="5d", interval=interval)
    data.reset_index(inplace=True)
    data['time'] = (data['Datetime'].astype('int64') // 10**9)
    return data[['time', 'Open', 'High', 'Low', 'Close']]


def detect_swings(df):
    swings = []
    for i in range(2, len(df) - 2):
        high = df['High'][i]
        low = df['Low'][i]

        # Swing High Detection
        if high > df['High'][i-1] and high > df['High'][i+1]:
            if high > df['High'][i-2] and high > df['High'][i+2]:
                swings.append({"time": int(df['time'][i]), "type": "HH", "price": float(high)})

        # Swing Low Detection
        if low < df['Low'][i-1] and low < df['Low'][i+1]:
            if low < df['Low'][i-2] and low < df['Low'][i+2]:
                swings.append({"time": int(df['time'][i]), "type": "LL", "price": float(low)})

    return swings


def get_bias(swings):
    if len(swings) < 4:
        return "Unknown"

    last = swings[-1]
    prev = swings[-3]

    if last["type"] == "HH" and prev["type"] == "HH" and last["price"] > prev["price"]:
        return "Bullish"
    if last["type"] == "LL" and prev["type"] == "LL" and last["price"] < prev["price"]:
        return "Bearish"

    return "Neutral"


@app.get("/")
def home():
    return {"status": "HOENX Backend V2 Running 🚀"}


@app.get("/analysis")
def analysis(ticker="RELIANCE.NS"):
    df_1h = get_ohlc(ticker, "1h")
    swings = detect_swings(df_1h)
    bias = get_bias(swings)

    return {
        "ticker": ticker,
        "bias": bias,
        "swings": swings
    }
