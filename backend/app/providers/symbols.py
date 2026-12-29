"""Download stock symbol lists for NSE, BSE and US exchanges."""
import csv
import io
import os
from pathlib import Path

import requests

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "symbols.csv"
FIELDS = ["ticker", "symbol", "name", "exchange", "isin"]
BROWSER = {"User-Agent": "Mozilla/5.0"}


def _get(url: str, headers: dict) -> requests.Response:
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response


def fetch_nse() -> list[dict]:
    text = _get("https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv", BROWSER).text
    rows = []
    for raw in csv.DictReader(io.StringIO(text)):
        r = {k.strip(): v.strip() for k, v in raw.items()}
        rows.append({"ticker": f"{r['SYMBOL']}.NS", "symbol": r["SYMBOL"],
                     "name": r["NAME OF COMPANY"], "exchange": "NSE",
                     "isin": r["ISIN NUMBER"]})
    return rows


def fetch_bse() -> list[dict]:
    path = DATA_FILE.parent / "bse_scrips.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        raw = [{k.strip(): (v or "").strip() for k, v in r.items() if k}
               for r in csv.DictReader(f)]
    return [{"ticker": f"{r['Security Code']}.BO", "symbol": r["Security Id"],
             "name": r.get("Issuer Name") or r["Security Name"],
             "exchange": "BSE", "isin": r.get("ISIN No", "")} for r in raw]


def fetch_us() -> list[dict]:
    agent = os.getenv("SEC_USER_AGENT")
    if not agent:
        raise RuntimeError("Set SEC_USER_AGENT in .env")
    data = _get("https://www.sec.gov/files/company_tickers_exchange.json",
                {"User-Agent": agent}).json()
    rows = []
    for values in data["data"]:
        r = dict(zip(data["fields"], values))
        if r["exchange"] in {"Nasdaq", "NYSE", "CBOE"}:
            # Yahoo writes BRK.B as BRK-B
            rows.append({"ticker": r["ticker"].replace(".", "-"), "symbol": r["ticker"],
                         "name": r["name"], "exchange": r["exchange"], "isin": ""})
    return rows
