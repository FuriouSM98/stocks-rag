"""Build data/symbols.csv. Run: python -m jobs.refresh_symbols"""
import csv

from dotenv import load_dotenv

from app.providers.symbols import DATA_FILE, FIELDS, fetch_bse, fetch_nse, fetch_us


def main() -> None:
    load_dotenv()
    rows, isins = [], set()
    # NSE goes first, so a company listed on both appears once
    for name, fetch in (("NSE", fetch_nse), ("BSE", fetch_bse), ("US", fetch_us)):
        try:
            fetched = fetch()
        except Exception as error:
            print(f"{name}: failed ({error})")
            continue
        new = [r for r in fetched if not r["isin"] or r["isin"] not in isins]
        isins.update(r["isin"] for r in new if r["isin"])
        rows += new
        print(f"{name}: {len(new)} added")

    if not rows:
        raise SystemExit("Nothing downloaded, keeping the old file.")
    DATA_FILE.parent.mkdir(exist_ok=True)
    with DATA_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
