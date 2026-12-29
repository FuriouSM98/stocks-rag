"""Daily price history from Yahoo Finance, cached in memory."""
import time

import yfinance as yf

TTL = 300  # seconds
_cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}


def get_history(ticker: str, period: str) -> list[dict]:
    key = (ticker, period)
    cached = _cache.get(key)
    if cached and time.time() - cached[0] < TTL:
        return cached[1]

    frame = yf.Ticker(ticker).history(period=period, interval="1d")
    rows = []
    if not frame.empty:
        rows = [{"time": date.strftime("%Y-%m-%d"), "close": round(float(close), 2)}
                for date, close in frame["Close"].dropna().items()]
    if rows:
        if len(_cache) >= 200:  # keep memory small on the free host
            _cache.pop(next(iter(_cache)))
        _cache[key] = (time.time(), rows)
    return rows
