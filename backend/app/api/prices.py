from typing import Literal

from fastapi import APIRouter, HTTPException

from app.providers.prices import get_history
from app.search import load_stocks

router = APIRouter()


@router.get("/stocks/{ticker}/prices")
def prices(ticker: str, range: Literal["1mo", "6mo", "1y", "5y"] = "1y") -> dict:
    ticker = ticker.upper()
    try:
        stock = next((s for s in load_stocks() if s["ticker"] == ticker), None)
    except FileNotFoundError:
        raise HTTPException(503, "Run: python -m jobs.refresh_symbols")
    if not stock:
        raise HTTPException(404, "Unknown ticker, use /search first")

    try:
        history = get_history(ticker, range)
    except Exception:
        raise HTTPException(502, "Price source unavailable, try again")
    if not history:
        raise HTTPException(404, "No price data for this stock")

    return {"ticker": ticker, "name": stock["name"],
            "currency": "INR" if ticker.endswith((".NS", ".BO")) else "USD",
            "latest": history[-1], "history": history}
