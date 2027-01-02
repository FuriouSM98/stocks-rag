"""Hybrid search, then rerank by rank fusion score and recency."""
import re
import time

from qdrant_client import models

from app.rag.embed import embed_query, sparse
from app.rag.store import COLLECTION, qdrant

QUOTE_PAGE = re.compile(
    r"share price|stock price|market cap|quote|futures|(under|out)performs", re.I)


def rerank(items: list[dict], now: float, top: int) -> list[dict]:
    for item in items:
        age_days = max(0, now - item["timestamp"]) / 86400
        score = item["score"] * (1 + 0.5 ** (age_days / 10))
        if QUOTE_PAGE.search(item["title"]):
            score *= 0.3  # price pages say little about the outlook
        item["score"] = round(score, 4)
    return sorted(items, key=lambda i: i["score"], reverse=True)[:top]


def retrieve(ticker: str, query: str, top: int = 8) -> list[dict]:
    now = time.time()
    only = models.Filter(must=[
        models.FieldCondition(key="ticker", match=models.MatchValue(value=ticker)),
        models.FieldCondition(key="timestamp", range=models.Range(gte=now - 30 * 86400))])
    points = qdrant().query_points(
        COLLECTION,
        prefetch=[
            models.Prefetch(query=embed_query(query), using="dense", filter=only, limit=20),
            models.Prefetch(query=sparse(query), using="sparse", filter=only, limit=20)],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=20).points
    return rerank([{**p.payload, "score": p.score} for p in points], now, top)
