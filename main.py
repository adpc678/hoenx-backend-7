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
        high = float(df.iloc[i]['high'])
        low = float(df.iloc[i]['low'])
        h1 = float(df.iloc[i-1]['high'])
        h2 = float(df.iloc[i+1]['high'])
        h3 = float(df.iloc[i-2]['high'])
        h4 = float(df.iloc[i+2]['high'])
        l1 = float(df.iloc[i-1]['low'])
        l2 = float(df.iloc[i+1]['low'])
        l3 = float(df.iloc[i-2]['low'])
        l4 = float(df.iloc[i+2]['low'])

        # Swing High (HH)
        if high > h1 and high > h2 and high > h3 and high > h4:
            swings.append({
                "time": int(df.iloc[i]['time']),
                "type": "HH",
                "price": high
            })

        # Swing Low (LL)
        if low < l1 and low < l2 and low < l3 and low < l4:
            swings.append({
                "time": int(df.iloc[i]['time']),
                "type": "LL",
                "price": low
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
    return {"status": "HOENX Smart Engine V3 Running 🚀"}


@app.get("/analysis")
@app.get("/ohlc")
def ohlc(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")
    if df.empty:
        return []
    return df.to_dict(orient="records")

def analysis(ticker: str = "RELIANCE.NS"):
    df = get_ohlc(ticker, "1h")
    swings = detect_swings(df)
    bias = get_bias(swings)

    return {
        "ticker": ticker,
        "bias": bias,
        "swings": swings
    }

