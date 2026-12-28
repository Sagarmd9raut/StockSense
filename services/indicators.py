"""Technical indicators calculated from daily closing prices."""
import numpy as np
import pandas as pd


def add_indicators(frame):
    data = frame.copy()
    close = data["Close"]
    data["SMA20"] = close.rolling(20).mean()
    data["EMA20"] = close.ewm(span=20, adjust=False).mean()
    change = close.diff()
    gain = change.clip(lower=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    loss = (-change.clip(upper=0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    data["RSI"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    data.loc[(loss == 0) & (gain > 0), "RSI"] = 100
    data["MACD"] = (close.ewm(span=12, adjust=False).mean()
                    - close.ewm(span=26, adjust=False).mean())
    data["Signal"] = data["MACD"].ewm(span=9, adjust=False).mean()
    data["DailyReturn"] = close.pct_change() * 100
    data["Volatility"] = data["DailyReturn"].rolling(20).std() * np.sqrt(252)
    return data


EXPLANATIONS = {
    "SMA20": "Average closing price of the last 20 trading days.",
    "EMA20": "Like the average, but recent days count more.",
    "RSI": "0 to 100. Above 70 often means bought heavily; below 30, sold heavily.",
    "MACD": "Compares short and long averages to show momentum.",
    "Signal": "A smoothed MACD line used for comparison.",
    "DailyReturn": "Percentage change from the previous day.",
    "Volatility": "How much the price swings, as a yearly percentage.",
}


def latest_values(frame):
    last = add_indicators(frame).iloc[-1]
    return {key: {"value": None if pd.isna(last[key]) else round(float(last[key]), 2),
                  "meaning": text}
            for key, text in EXPLANATIONS.items()}
