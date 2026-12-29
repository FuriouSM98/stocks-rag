from fastapi import APIRouter, HTTPException

from app.providers.news import get_news
from app.search import load_stocks

router = APIRouter()


@router.get("/stocks/{ticker}/news")
def news(ticker: str) -> dict:
    ticker = ticker.upper()
    try:
        stock = next((s for s in load_stocks() if s["ticker"] == ticker), None)
    except FileNotFoundError:
        raise HTTPException(503, "Run: python -m jobs.refresh_symbols")
    if not stock:
        raise HTTPException(404, "Unknown ticker, use /search first")

    result = get_news(ticker, stock["name"], stock["symbol"])
    if len(result["failed_sources"]) == 2:
        raise HTTPException(502, "News sources unavailable, try again")
    return {"ticker": ticker, "name": stock["name"], **result}
