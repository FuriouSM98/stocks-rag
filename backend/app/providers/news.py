"""Fetch, filter and de-duplicate news from multiple sources."""
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
from rapidfuzz import fuzz

HEADERS = {"User-Agent": "Mozilla/5.0"}
TTL = 1800  # seconds
_cache: dict[str, tuple[float, dict]] = {}


def short_name(name: str) -> str:
    pattern = r"\b(limited|ltd|incorporated|inc|corporation|corp|plc)\b\.?"
    return re.sub(pattern, "", name, flags=re.I).strip(" ,.&-")


def article(title, url, publisher, date: datetime, source) -> dict:
    return {"title": title, "url": url, "publisher": publisher,
            "published": date.astimezone(timezone.utc).isoformat(), "source": source}


def google_news(name: str, indian: bool) -> list[dict]:
    country = "IN" if indian else "US"
    response = requests.get(
        "https://news.google.com/rss/search", headers=HEADERS, timeout=15,
        params={"q": f'"{name}" (stock OR shares OR earnings OR revenue OR acquisition) when:30d', "hl": f"en-{country}",
                "gl": country, "ceid": f"{country}:en"})
    response.raise_for_status()
    found = []
    for item in ET.fromstring(response.content).iter("item"):
        publisher = item.findtext("source", "")
        title = item.findtext("title", "").removesuffix(f" - {publisher}")
        date = parsedate_to_datetime(item.findtext("pubDate"))
        found.append(article(title, item.findtext("link"), publisher, date, "Google News"))
    return found


def gdelt(name: str, indian: bool) -> list[dict]:
    response = requests.get(
        "https://api.gdeltproject.org/api/v2/doc/doc", headers=HEADERS, timeout=15,
        params={"query": f'"{name}" sourcelang:english', "mode": "artlist",
                "format": "json", "timespan": "1month", "maxrecords": 50,
                "sort": "datedesc"})
    response.raise_for_status()
    found = []
    for a in response.json().get("articles", []):
        date = datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        found.append(article(a["title"], a["url"], a["domain"], date, "GDELT"))
    return found


def is_relevant(title: str, name: str, symbol: str) -> bool:
    short = " ".join(name.split()[:2])
    if re.search(rf"\b{re.escape(short)}\b", title, re.I):
        return True
    # Symbols are case-sensitive so "ALL" doesn't match "all"
    return (len(symbol) >= 3 and not symbol.isdigit()
            and re.search(rf"\b{re.escape(symbol)}\b", title) is not None)


def dedupe(articles: list[dict]) -> list[dict]:
    kept, titles = [], []
    for a in sorted(articles, key=lambda a: a["published"], reverse=True):
        title = a["title"].lower()
        if not any(fuzz.token_sort_ratio(title, t) >= 85 for t in titles):
            kept.append(a)
            titles.append(title)
    return kept


def get_news(ticker: str, name: str, symbol: str) -> dict:
    cached = _cache.get(ticker)
    if cached and time.time() - cached[0] < TTL:
        return cached[1]

    query = short_name(name)
    indian = ticker.endswith((".NS", ".BO"))
    collected, failed = [], []
    for label, fetch in (("Google News", google_news), ("GDELT", gdelt)):
        try:
            collected += fetch(query, indian)
        except Exception as error:
            print(f"{label} failed: {error}")
            failed.append(label)

    relevant = [a for a in collected if is_relevant(a["title"], query, symbol)]
    articles = dedupe(relevant)[:30]
    result = {"articles": articles, "limited": len(articles) < 3, "failed_sources": failed}
    if not failed:  # retry next time if a source was down
        if len(_cache) >= 200:
            _cache.pop(next(iter(_cache)))
        _cache[ticker] = (time.time(), result)
    return result
