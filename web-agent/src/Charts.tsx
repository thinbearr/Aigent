import { useEffect, useRef, useState } from "react";

/* Hand-built SVG charts, themed by the shared tokens. Every value is also written as text (labels / <title>), so colour is never the only signal. */
export const SERIES: Record<string, { name: string; color: string; note: string }> = {
  A: { name: "Rule detector", color: "#8C7F79", note: "what a typical alarm rule set gives you" },
  C: { name: "Agents, no Critic", color: "#E6A12B", note: "evidence only, no paperwork check" },
  D: { name: "Agents + Critic", color: "#2E7D78", note: "the full engine" },
  "G-off": { name: "LangGraph, AI off", color: "#6B7A3A", note: "same engine, no API calls" },
  "G-hyb": { name: "LangGraph, AI on", color: "#68364F", note: "AI reads free-text work orders" },
  E: { name: "One LLM + records", color: "#E86A21", note: "a chatbot given the same records" },
};
const css = (n: string) => `rgb(var(--${n}))`;

export function Legend({ keys }: { keys: string[] }) {
  return <ul className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm" aria-label="Legend">{keys.map(k => (
    <li key={k} className="inline-flex items-center gap-2" title={SERIES[k].note}><span className="w-3.5 h-3.5 rounded-[4px] border border-ink/30" style={{ background: SERIES[k].color }} />{SERIES[k].name}</li>))}</ul>;
}

export type Bar = { key: string; value: number | null; note?: string };
export function GroupedBars({ groups, unit = "%", height = 300, max = 100 }: { groups: { label: string; sub?: string; bars: Bar[] }[]; unit?: string; height?: number; max?: number }) {
  const W = 760, L = 38, R = 8, T = 22, B = 46, H = height;
  const gw = (W - L - R) / groups.length, Y = (v: number) => T + (H - T - B) * (1 - v / max);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Grouped bar chart">
      {[0, 25, 50, 75, 100].filter(v => v <= max).map(v => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke={css("ink")} opacity={v === 0 ? 0.6 : 0.12} /><text x={L - 6} y={Y(v) + 4} fontSize="11" textAnchor="end" fill={css("sub")}>{v}{unit}</text></g>)}
      {groups.map((g, gi) => {
        const n = g.bars.length, bw = Math.min(34, (gw - 22) / n - 4), x0 = L + gi * gw + (gw - n * (bw + 4)) / 2;
        return <g key={g.label}>
          {g.bars.map((b, i) => b.value == null ? null : (
            <g key={b.key}><title>{`${SERIES[b.key].name}: ${b.value.toFixed(0)}${unit}${b.note ? ` (${b.note})` : ""}`}</title>
              <rect x={x0 + i * (bw + 4)} y={Y(b.value)} width={bw} height={Math.max(1.5, Y(0) - Y(b.value))} rx="4" fill={SERIES[b.key].color} stroke={css("ink")} strokeWidth="1.2" />
              <text x={x0 + i * (bw + 4) + bw / 2} y={Y(b.value) - 5} fontSize="11" fontWeight="600" textAnchor="middle" fill={css("ink")}>{b.value.toFixed(0)}</text></g>))}
          <text x={L + gi * gw + gw / 2} y={H - 24} fontSize="13" fontWeight="700" textAnchor="middle" fill={css("ink")}>{g.label}</text>
          {g.sub && <text x={L + gi * gw + gw / 2} y={H - 8} fontSize="11" textAnchor="middle" fill={css("sub")}>{g.sub}</text>}
        </g>;
      })}
    </svg>
  );
}

export function Donut({ parts, center, sub, size = 200 }: { parts: { label: string; value: number; color: string }[]; center: string; sub?: string; size?: number }) {
  const tot = parts.reduce((a, p) => a + p.value, 0) || 1, R = 70, C = 2 * Math.PI * R; let off = 0;
  return (
    <div className="flex items-center gap-6 flex-wrap">
      <svg viewBox="0 0 200 200" width={size} height={size} role="img" aria-label={`Donut: ${parts.map(p => `${p.label} ${p.value}`).join(", ")}`}>
        <circle cx="100" cy="100" r={R} fill="none" stroke={css("surface2")} strokeWidth="26" />
        {parts.map(p => { const len = (p.value / tot) * C, el = <circle key={p.label} cx="100" cy="100" r={R} fill="none" stroke={p.color} strokeWidth="26" strokeDasharray={`${len} ${C - len}`} strokeDashoffset={-off} transform="rotate(-90 100 100)"><title>{`${p.label}: ${p.value}`}</title></circle>; off += len; return el; })}
        <text x="100" y="104" textAnchor="middle" fontSize="34" fontWeight="700" fill={css("ink")} style={{ fontFamily: "var(--font-display)" }}>{center}</text>
        {sub && <text x="100" y="124" textAnchor="middle" fontSize="11" fill={css("sub")}>{sub}</text>}
      </svg>
      <ul className="text-sm space-y-1.5">{parts.map(p => <li key={p.label} className="flex items-center gap-2"><span className="w-3.5 h-3.5 rounded-[4px] border border-ink/30" style={{ background: p.color }} /><b>{p.value}</b> {p.label}</li>)}</ul>
    </div>
  );
}

/** Engine x scenario-set grid. Bold outline = a clean test for that engine. */
export function Heat({ rows, cols, cell }: { rows: string[]; cols: string[]; cell: (r: string, c: string) => { v: number; clean: boolean } | null }) {
  const col = (v: number) => { const t = Math.max(0, Math.min(1, (v - 40) / 60)); const a = [201, 90, 70], b = [46, 125, 120]; return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(",")})`; };
  return (
    <div className="overflow-x-auto"><table className="text-sm border-separate border-spacing-1.5 mx-auto" aria-label="Accuracy by engine and test set">
      <thead><tr><th /><>{cols.map(c => <th key={c} className="font-label uppercase tracking-wider text-xs font-semibold px-2">{c}</th>)}</></tr></thead>
      <tbody>{rows.map(r => <tr key={r}><th scope="row" className="font-label uppercase tracking-wider text-xs font-semibold text-right pr-2 whitespace-nowrap">{r}</th>
        {cols.map(c => { const x = cell(r, c); return <td key={c} className="w-[68px] h-10 text-center rounded-lg font-semibold text-white tabular-nums" title={x ? `${r} on ${c}: ${x.v}% accurate${x.clean ? " (clean test)" : " (development set: do not quote)"}` : "not run"}
          style={{ background: x ? col(x.v) : "transparent", outline: x?.clean ? "3px solid rgb(var(--ink))" : "none", outlineOffset: -3 }}>{x ? `${x.v.toFixed(0)}` : "–"}</td>; })}</tr>)}</tbody></table>
      <p className="text-xs text-sub text-center mt-2">Accuracy %. Heavy outline = a clean test for that engine; no outline = a set it was developed on.</p></div>
  );
}

/** Attack-confidence over time for the live monitor: circles are possible attacks, squares are cleared changes; the dashed line is the 0.6 decision threshold. */
export function Timeline({ points }: { points: { t: string; conf: number; incident: boolean; sent?: boolean }[] }) {
  const W = 760, H = 220, L = 38, R = 14, T = 14, B = 34, step = points.length > 1 ? (W - L - R) / (points.length - 1) : 0, Y = (v: number) => T + (H - T - B) * (1 - v);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Confidence of each live alert over time">
      {[0, .25, .5, .75, 1].map(v => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke={css("ink")} opacity=".12" /><text x={L - 6} y={Y(v) + 4} fontSize="11" textAnchor="end" fill={css("sub")}>{Math.round(v * 100)}%</text></g>)}
      <line x1={L} x2={W - R} y1={Y(0.6)} y2={Y(0.6)} stroke={css("ink")} strokeDasharray="6 4" /><text x={W - R} y={Y(0.6) - 5} fontSize="11" textAnchor="end" fill={css("ink")}>decision line 60%</text>
      {points.length > 1 && <polyline fill="none" stroke={css("ink")} opacity=".35" strokeWidth="1.5" points={points.map((p, i) => `${L + i * step},${Y(p.conf)}`).join(" ")} />}
      {points.map((p, i) => { const x = points.length > 1 ? L + i * step : (W + L) / 2, y = Y(p.conf);
        return <g key={i}><title>{`${p.t}: ${Math.round(p.conf * 100)}% sure it is an attack${p.sent ? ", owner messaged" : ""}`}</title>
          {p.incident ? <circle cx={x} cy={y} r="8" fill="#D93A2B" stroke={css("ink")} strokeWidth="2" /> : <rect x={x - 7} y={y - 7} width="14" height="14" rx="3" fill="#2E7D78" stroke={css("ink")} strokeWidth="2" />}
          {p.sent && <circle cx={x} cy={y} r="13" fill="none" stroke={css("ink")} strokeWidth="1.5" strokeDasharray="3 3" />}
          <text x={x} y={H - 12} fontSize="10" textAnchor="middle" fill={css("sub")}>{p.t}</text></g>; })}
      {!points.length && <text x={W / 2} y={H / 2} textAnchor="middle" fontSize="14" fill={css("sub")}>No alerts yet. Make something happen to see the first point.</text>}
    </svg>
  );
}

/** Four tiles that make a confusion matrix readable: what was caught, missed, falsely raised, correctly left alone. */
export function Confusion({ tp, fp, tn, fn }: { tp: number; fp: number; tn: number; fn: number }) {
  const T = ({ n, l, c, h }: { n: number; l: string; c: string; h: string }) => <div className="rounded-2xl p-4 border-2 border-ink" style={{ background: c }} title={h}><div className="font-display text-4xl leading-none" style={{ color: "#1C1B1B" }}>{n}</div><div className="font-label uppercase tracking-wider text-xs font-bold mt-1" style={{ color: "#1C1B1B" }}>{l}</div></div>;
  return <div className="grid grid-cols-2 gap-3 max-w-[360px]"><T n={tp} l="attacks caught" c="#9FD6B8" h="true positives" /><T n={fp} l="false alarms" c="#F2B07A" h="false positives" /><T n={fn} l="attacks missed" c="#EE9A90" h="false negatives" /><T n={tn} l="normal left alone" c="#E8DFC9" h="true negatives" /></div>;
}

export function CountUp({ to, suffix = "", decimals = 0 }: { to: number; suffix?: string; decimals?: number }) {
  const [v, setV] = useState(0), el = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) { setV(to); return; }
    const io = new IntersectionObserver(([e]) => { if (!e.isIntersecting) return; io.disconnect(); const t0 = performance.now(); const f = (t: number) => { const k = Math.min(1, (t - t0) / 1100); setV(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); });
    if (el.current) io.observe(el.current); return () => io.disconnect();
  }, [to]);
  return <span ref={el}>{v.toFixed(decimals)}{suffix}</span>;
}
