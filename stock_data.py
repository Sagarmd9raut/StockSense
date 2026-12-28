"""Fetch and clean market data from Yahoo Finance (via yfinance)."""
import logging
import re
import time

import yfinance as yf

PERIODS = {"1mo", "3mo", "6mo", "1y", "5y"}
SYMBOL_RE = re.compile(r"^[A-Z0-9^][A-Z0-9.\-=&^]{0,14}$")
CACHE_SECONDS = 600
_cache = {}


class DataUnavailable(Exception):
    pass


def validate_symbol(symbol):
    symbol = (symbol or "").strip().upper()
    if not SYMBOL_RE.match(symbol):
        raise ValueError("Enter a valid ticker, for example AAPL or TCS.NS.")
    return symbol


def _cached(key, loader):
    """Reuse recent results so we don't hit Yahoo's rate limits."""
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    try:
        value = loader()
    except Exception as error:
        logging.warning("Data request failed for %s: %s", key, error)
        raise DataUnavailable("The data provider is unavailable. Try again later.")
    if len(_cache) >= 200:
        _cache.clear()
    _cache[key] = (time.time(), value)
    return value


def search_stocks(query):
    query = (query or "").strip()
    if not 1 <= len(query) <= 60:
        raise ValueError("Search text must be 1 to 60 characters.")

    def load():
        quotes = yf.Search(query, max_results=8).quotes
        return [
            {
                "symbol": q["symbol"],
                "name": q.get("longname") or q.get("shortname") or q["symbol"],
                "exchange": q.get("exchDisp", ""),
            }
            for q in quotes if q.get("symbol")
        ]

    return _cached(("search", query.lower()), load)


def clean_history(frame):
    """Drop incomplete price rows and fill missing volume with zero."""
    frame = frame[["Open", "High", "Low", "Close", "Volume"]].copy()
    frame = frame.dropna(subset=["Open", "High", "Low", "Close"])
    frame["Volume"] = frame["Volume"].fillna(0).astype("int64")
    return frame[~frame.index.duplicated()].sort_index()


def get_history(symbol, period="6mo"):
    symbol = validate_symbol(symbol)
    if period not in PERIODS:
        raise ValueError("Period must be one of: " + ", ".join(sorted(PERIODS)))

    def load():
        frame = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=True)
        if not frame.empty:
            frame = clean_history(frame)
        if frame.empty:
            raise DataUnavailable("No data returned")
        return frame

    return _cached(("history", symbol, period), load)


def get_info(symbol):
    symbol = validate_symbol(symbol)

    def load():
        info = yf.Ticker(symbol).info
        return {"name": info.get("longName") or symbol,
                "sector": info.get("sector"), "industry": info.get("industry"),
                "country": info.get("country"), "currency": info.get("currency"),
                "summary": (info.get("longBusinessSummary") or "")[:600]}

    return _cached(("info", symbol), load)
