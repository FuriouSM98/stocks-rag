"use client";

import { AreaSeries, ColorType, createChart } from "lightweight-charts";
import { useEffect, useRef, useState } from "react";
import { get, Prices, Stock } from "../api";

const RANGES = ["1mo", "6mo", "1y", "5y"];

export default function StockChart({ stock }: { stock: Stock }) {
  const [range, setRange] = useState("1y");
  const [result, setResult] = useState<{ range: string; data?: Prices; error?: string }>();
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true; // ignore replies for an old range
    get<Prices>(`/stocks/${encodeURIComponent(stock.ticker)}/prices?range=${range}`)
      .then((data) => active && setResult({ range, data }))
      .catch((e: Error) => active && setResult({ range, error: e.message }));
    return () => {
      active = false;
    };
  }, [stock.ticker, range]);

  const current = result?.range === range ? result : undefined;
  const data = current?.data;

  useEffect(() => {
    if (!box.current || !data) return;
    const css = getComputedStyle(document.documentElement);
    const color = (name: string) => css.getPropertyValue(name).trim();
    const chart = createChart(box.current, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: color("--muted"),
      },
      grid: { vertLines: { visible: false }, horzLines: { color: color("--line") } },
    });
    const series = chart.addSeries(AreaSeries, {
      lineColor: color("--accent"),
      topColor: color("--accent") + "40",
      bottomColor: color("--accent") + "00",
    });
    series.setData(data.history.map((p) => ({ time: p.time, value: p.close })));
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [data]);

  return (
    <section className="rounded-lg border border-(--line) bg-(--surface) p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold">{stock.name}</h2>
          <p className="text-sm text-(--muted)">{stock.ticker} on {stock.exchange}</p>
        </div>
        {data && (
          <p className="text-right text-2xl font-semibold tabular-nums">
            {data.currency} {data.latest.close.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
            <span className="block text-sm font-normal text-(--muted)">close on {data.latest.time}</span>
          </p>
        )}
      </div>
      <div className="my-3 flex gap-2">
        {RANGES.map((r) => (
          <button key={r} onClick={() => setRange(r)} aria-pressed={r === range}
            className="rounded px-3 py-1 text-sm aria-pressed:bg-(--accent) aria-pressed:text-(--surface)">
            {r}
          </button>
        ))}
      </div>
      {current?.error && <p role="alert">{current.error}. Pick a range to try again.</p>}
      {!current && <p className="text-(--muted)">Loading prices…</p>}
      {data && <div ref={box} className="h-72" />}
    </section>
  );
}
