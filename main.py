from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd

app = FastAPI()

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------
# 📈 Smart Money Engine v2 — Structure + Bias
# ---------------------------------------------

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

    # rename columns for consistency
    data.rename(columns={
        'Datetime': 'time',
        'Open': 'open',
        'High': 'high',
        'Low': 'low',
        'Close': 'close'
    }, inplace=True)

    data['time'] = data['time'].astype('int64') // 10**9

    return data[['time', 'open', 'high', 'low', 'close']]


def detect_swings(df):
    swings = []
    if df.empty:
        return swings

    for i in range(2, len(df) - 2):
        high = df.iloc[i]['high']
        low = df.iloc[i]['low']

        # Swing High (HH)
        if (high > df.iloc[i-1]['high'] and high > df.iloc[i+1]['high'] and
            high > df.iloc[i-2]['high'] and high > df.iloc[i+2]['high']):
            swings.append({
                "time": int(df.iloc[i]['time']),
                "type": "HH",
                "price": float(high)
            })

        # Swing Low (LL)
        if (low < df.iloc[i-1]['low'] and low < df.iloc[i+1]['low'] and
            low < df.iloc[i-2]['low'] and low < df.iloc[i+2]['low']):
            swings.append({
                "time": int(df.iloc[i]['time']),
                "type": "LL",
                "price": float(low)
            })

    return swings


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


@app.get("/")
def home():
    return {"status": "HOENX Backend V2 Running 🚀"}


@app.get("/analysis")
def analysis(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")

    swings = detect_swings(df)
    bias = get_bias(swings)

    return {
        "ticker": ticker,
        "bias": bias,
        "swings": swings
    }
