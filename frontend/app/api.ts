const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export type Stock = { ticker: string; name: string; exchange: string };
export type Point = { time: string; close: number };
export type Prices = { currency: string; latest: Point; history: Point[] };
export type SearchResult = {
  status: "resolved" | "confirm" | "not_found";
  matches: Stock[];
};

export async function get<T>(path: string): Promise<T> {
  const response = await fetch(BASE + path);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Request failed");
  }
  return response.json();
}
