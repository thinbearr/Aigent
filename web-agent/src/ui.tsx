import React from "react";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`card p-6 ${className}`}>{children}</div>;
}

/** Page title: plain-language line first, then (optionally) a short "technically" note for the experts in the room. */
export function Title({ children, sub, tech, kicker }: { children: React.ReactNode; sub?: React.ReactNode; tech?: React.ReactNode; kicker?: string }) {
  return (
    <div className="mb-6">
      {kicker && <div className="label mb-2 text-iris">{kicker}</div>}
      <h1 className="font-display font-semibold text-3xl md:text-5xl tracking-tight leading-[1.05]">{children}</h1>
      {sub && <p className="mt-3 text-sub max-w-[720px] leading-relaxed text-[17px]">{sub}</p>}
      {tech && <p className="tech"><span className="text-iris font-semibold">Technically: </span>{tech}</p>}
    </div>
  );
}

export function Seg<T extends string>({ value, options, onChange, disabled }: { value: T; options: { v: T; label: string; off?: boolean; hint?: string }[]; onChange: (v: T) => void; disabled?: boolean }) {
  return (
    <div className="inline-flex rounded-full border border-line p-1 bg-card/70">
      {options.map((o) => (
        <button key={o.v} disabled={disabled || o.off} title={o.hint} onClick={() => onChange(o.v)}
          className={`px-3.5 py-1.5 rounded-full text-sm font-semibold transition-colors disabled:opacity-40 disabled:cursor-not-allowed ${value === o.v ? "bg-ink text-canvas" : "text-sub hover:text-ink"}`}>{o.label}</button>
      ))}
    </div>
  );
}

export function Dot({ tone }: { tone: "ok" | "bad" | "warn" | "idle" }) {
  const c = { ok: "bg-mint", bad: "bg-rose", warn: "bg-amber", idle: "bg-faint" }[tone];
  return <span className={`inline-block w-2.5 h-2.5 rounded-full ${c}`} />;
}

export function Term({ children, tip }: { children: React.ReactNode; tip: string }) {
  return <abbr title={tip} className="underline decoration-dotted decoration-faint cursor-help no-underline-offset">{children}</abbr>;
}
