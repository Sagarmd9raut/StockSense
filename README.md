# StockSense

A Flask web app for exploring Indian and US share prices, with technical indicators and an experimental price forecast. For learning only, not investment advice.

**Live demo:** add your Render link here

## Features
- Stock search, price and volume charts (1 month to 5 years)
- SMA, EMA, RSI, MACD, daily return and volatility
- Random Forest forecast, tested on newer data and compared with a "no change" guess
- Watchlist, CSV export, text report and chart download

## Built with
Python, Flask, SQLAlchemy, SQLite, Pandas, NumPy, scikit-learn, Matplotlib, Bootstrap 5, Chart.js, yfinance

## Screenshots
Add your dashboard and prediction screenshots here.

## Run on Windows
    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env
    venv\Scripts\python app.py

Open http://127.0.0.1:5000

## Deploy on Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --timeout 120`
- Environment variable: `SECRET_KEY`

## Limitations
- yfinance is unofficial; data can be delayed, limited or unavailable.
- On Render's free plan the app sleeps when idle and SQLite data is lost.
- Forecasts ignore news and company results.

## Developer
Sagar Raut
