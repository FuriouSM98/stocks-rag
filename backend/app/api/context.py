"""Shows what the report step will send to the LLM."""
from fastapi import APIRouter, HTTPException, Query

from app.api.news import fetch_news, find_stock
from app.rag.retrieve import retrieve
from app.rag.store import index

router = APIRouter()


@router.get("/stocks/{ticker}/context")
def context(ticker: str, q: str | None = Query(None, max_length=200)) -> dict:
    stock = find_stock(ticker)
    articles = fetch_news(stock)["articles"]
    query = q or f"{stock['name']} future growth, earnings, deals, strategy and risks"
    try:
        added = index(stock["ticker"], articles)
        chunks = retrieve(stock["ticker"], query)
    except Exception as error:
        print("Retrieval failed:", error)
        raise HTTPException(502, "Retrieval failed, see the server log")
    return {"ticker": stock["ticker"], "newly_embedded": added, "chunks": chunks}
