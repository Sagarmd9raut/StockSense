"""Experimental Random Forest forecast. Not investment advice."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from .indicators import add_indicators

HORIZONS = (1, 5, 10)


def build_features(frame):
    data = add_indicators(frame)
    close = data["Close"]
    return pd.DataFrame({
        "ret1": close.pct_change(1),
        "ret5": close.pct_change(5),
        "ret10": close.pct_change(10),
        "sma_gap": close / data["SMA20"] - 1,
        "ema_gap": close / data["EMA20"] - 1,
        "rsi": data["RSI"],
        "volatility": data["Volatility"],
    })


def new_model():
    return RandomForestRegressor(n_estimators=100, min_samples_leaf=10, random_state=42)


def predict(frame, horizon=5):
    if horizon not in HORIZONS:
        raise ValueError("Days must be 1, 5 or 10.")
    close = frame["Close"]
    features = build_features(frame).dropna()
    target = (close.shift(-horizon) / close - 1).reindex(features.index)
    x, y = features[target.notna()], target.dropna()
    if len(x) < 200:
        raise ValueError("Not enough history to train a model for this stock.")

    # Oldest 80% trains, newest 20% tests. The gap stops future prices leaking in.
    split = int(len(x) * 0.8)
    model = new_model().fit(x.iloc[:split - horizon], y.iloc[:split - horizon])
    base = close.reindex(x.index[split:])
    actual = base * (1 + y.iloc[split:])
    predicted = base * (1 + model.predict(x.iloc[split:]))

    final = new_model().fit(x, y)
    next_return = float(final.predict(features.iloc[[-1]])[0])
    return {
        "days_ahead": horizon,
        "last_close": round(float(close.iloc[-1]), 2),
        "predicted_price": round(float(close.iloc[-1]) * (1 + next_return), 2),
        "test_scores": {
            "MAE": round(float(mean_absolute_error(actual, predicted)), 2),
            "RMSE": round(float(np.sqrt(mean_squared_error(actual, predicted))), 2),
            "R2": round(float(r2_score(actual, predicted)), 3),
            "MAE_if_price_unchanged": round(float(mean_absolute_error(actual, base)), 2),
        },
        "actual_vs_predicted": [
            {"made_on": d.strftime("%Y-%m-%d"), "actual": round(float(a), 2),
             "predicted": round(float(p), 2)}
            for d, a, p in zip(base.index[-60:], actual.iloc[-60:], predicted.iloc[-60:])
        ],
        "warning": "Experimental estimate, not a guaranteed price or investment advice.",
    }
