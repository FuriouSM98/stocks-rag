from fastapi import APIRouter, HTTPException, Query

from app.search import load_stocks, search

router = APIRouter()


@router.get("/search")
def search_stocks(q: str = Query(min_length=1, max_length=100)) -> dict:
    try:
        stocks = load_stocks()
    except FileNotFoundError:
        raise HTTPException(503, "Run: python -m jobs.refresh_symbols")
    return search(q, stocks)
