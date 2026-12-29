"""Match a user's query to stocks. No LLM involved."""
import csv
import re
from functools import lru_cache

from rapidfuzz import fuzz, process

from app.providers.symbols import DATA_FILE

SUFFIXES = {"limited", "ltd", "inc", "corp", "corporation", "co", "plc"}


def clean(text: str) -> str:
    words = re.findall(r"[a-z0-9&]+", text.lower())
    return " ".join(w for w in words if w not in SUFFIXES)


@lru_cache(maxsize=1)
def load_stocks() -> list[dict]:
    with DATA_FILE.open(encoding="utf-8") as f:
        return [{**r, "key": clean(r["name"])} for r in csv.DictReader(f)]


def search(query: str, stocks: list[dict], limit: int = 25) -> dict:
    q = clean(query)
    if not q:
        return result("not_found", [])
    raw = query.strip().upper()

    # 1. Exact ticker, symbol or company name
    exact = [s for s in stocks
             if raw in (s["ticker"], s["symbol"].upper()) or q == s["key"]]
    if len(exact) == 1:
        return result("resolved", exact)
    if exact:
        return result("confirm", exact[:limit])

    # 2. Every query word starts a word in the name ("tata" -> all Tata companies)
    words = q.split()
    matches = [s for s in stocks
               if all(any(n.startswith(w) for n in s["key"].split()) for w in words)]
    if matches:
        status = "resolved" if len(matches) == 1 else "confirm"
        return result(status, sorted(matches, key=lambda s: len(s["key"]))[:limit])

    # 3. Typos: always ask, never guess
    close = process.extract(q, [s["key"] for s in stocks],
                            scorer=fuzz.WRatio, score_cutoff=80, limit=8)
    found = [stocks[i] for _, _, i in close]
    return result("confirm" if found else "not_found", found)


def result(status: str, stocks: list[dict]) -> dict:
    keys = ("ticker", "name", "exchange")
    return {"status": status, "matches": [{k: s[k] for k in keys} for s in stocks]}
