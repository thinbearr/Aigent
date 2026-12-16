import { useEffect, useRef, useState } from "react";

/** Small fetch helper: JSON in, JSON out, readable errors. */
export async function api(path: string, opts: { method?: string; body?: unknown } = {}) {
  const r = await fetch(path, { method: opts.method || (opts.body !== undefined ? "POST" : "GET"), headers: { "content-type": "application/json" },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  const b = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof b.detail === "string" ? b.detail : `Something went wrong (${r.status})`);
  return b;
}

/** Poll an async function every `ms` while `on` is true; returns the latest value. */
export function usePoll<T>(fn: () => Promise<T>, ms: number, on = true) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string>("");
  const ref = useRef(fn); ref.current = fn;
  useEffect(() => {
    if (!on) return;
    let live = true;
    const tick = async () => { try { const d = await ref.current(); if (live) { setData(d); setError(""); } } catch (e: any) { if (live) setError(e.message); } };
    tick();
    const id = setInterval(tick, ms);
    return () => { live = false; clearInterval(id); };
  }, [ms, on]);
  return { data, error };
}

export const pct = (x: number | null | undefined) => (x == null ? "–" : `${Math.round(x * 100)}%`);

/** Load a small static JSON file once (the chart data written by `cyberarena summary`). */
export function useJson<T = any>(url: string): T | null {
  const [d, setD] = useState<T | null>(null);
  useEffect(() => { let on = true; fetch(url).then(r => r.ok ? r.json() : null).then(j => on && setD(j)).catch(() => {}); return () => { on = false; }; }, [url]);
  return d;
}
