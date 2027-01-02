from fastapi import APIRouter, HTTPException

from app.providers.news import get_news
from app.search import load_stocks

router = APIRouter()


def find_stock(ticker: str) -> dict:
    try:
        stock = next((s for s in load_stocks() if s["ticker"] == ticker.upper()), None)
    except FileNotFoundError:
        raise HTTPException(503, "Run: python -m jobs.refresh_symbols")
    if not stock:
        raise HTTPException(404, "Unknown ticker, use /search first")
    return stock


def fetch_news(stock: dict) -> dict:
    result = get_news(stock["ticker"], stock["name"], stock["symbol"])
    if not result["articles"] and result["failed_sources"]:
        raise HTTPException(502, "News sources unavailable, try again")
    return result


@router.get("/stocks/{ticker}/news")
def news(ticker: str) -> dict:
    stock = find_stock(ticker)
    return {"ticker": stock["ticker"], "name": stock["name"], **fetch_news(stock)}
