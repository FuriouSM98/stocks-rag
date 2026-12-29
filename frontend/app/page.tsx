"use client";

import { IBM_Plex_Sans } from "next/font/google";
import { FormEvent, useState } from "react";
import { get, SearchResult, Stock } from "./api";
import StockChart from "./components/StockChart";

const font = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "600"] });

export default function Home() {
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<Stock[]>([]);
  const [picked, setPicked] = useState<string[]>([]);
  const [shown, setShown] = useState<Stock[]>([]);
  const [message, setMessage] = useState("");

  async function search(event: FormEvent) {
    event.preventDefault();
    if (!query.trim()) return;
    setMatches([]);
    setPicked([]);
    setShown([]);
    setMessage("Searching…");
    try {
      const result = await get<SearchResult>(`/search?q=${encodeURIComponent(query)}`);
      if (result.status === "resolved") setShown(result.matches);
      if (result.status === "confirm") setMatches(result.matches);
      setMessage(result.status === "not_found" ? "No stock found. Try the company name or ticker." : "");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  const toggle = (ticker: string) =>
    setPicked((p) => (p.includes(ticker) ? p.filter((t) => t !== ticker) : [...p, ticker]));

  return (
    <main className={`${font.className} mx-auto max-w-4xl space-y-5 px-4 py-10`}>
      <h1 className="text-3xl font-semibold">Which stock are you looking at?</h1>
      <form onSubmit={search} className="flex gap-2">
        <input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={100}
          aria-label="Company name or ticker" placeholder="Company name or ticker, e.g. Tata"
          className="min-w-0 flex-1 rounded border border-(--line) bg-(--surface) px-3 py-2" />
        <button className="rounded bg-(--accent) px-5 py-2 text-(--surface)">Search</button>
      </form>
      {message && <p role="status">{message}</p>}

      {matches.length > 0 && (
        <fieldset className="space-y-3">
          <legend className="mb-2 font-semibold">Which do you mean? Select one or more.</legend>
          <ul className="divide-y divide-(--line) rounded-lg border border-(--line) bg-(--surface)">
            {matches.map((s) => (
              <li key={s.ticker}>
                <label className="flex cursor-pointer gap-3 px-3 py-2">
                  <input type="checkbox" checked={picked.includes(s.ticker)} onChange={() => toggle(s.ticker)} />
                  <span className="flex-1">{s.name}</span>
                  <span className="text-(--muted)">{s.ticker}</span>
                </label>
              </li>
            ))}
          </ul>
          <button disabled={!picked.length}
            onClick={() => {
              setShown(matches.filter((s) => picked.includes(s.ticker)));
              setMatches([]);
            }}
            className="rounded bg-(--accent) px-5 py-2 text-(--surface) disabled:opacity-40">
            Show selected
          </button>
        </fieldset>
      )}

      {shown.map((s) => <StockChart key={s.ticker} stock={s} />)}
      <p className="text-sm text-(--muted)">Prices may be delayed. Not financial advice.</p>
    </main>
  );
}
