import React from "react";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`card p-6 ${className}`}>{children}</div>;
}

export function Title({ children, sub }: { children: React.ReactNode; sub?: React.ReactNode }) {
  return (
    <div className="mb-5">
      <h1 className="font-display font-semibold text-3xl md:text-4xl tracking-tight">{children}</h1>
      {sub && <p className="mt-2 text-sub max-w-[720px] leading-relaxed">{sub}</p>}
    </div>
  );
}

export function Seg<T extends string>({ value, options, onChange, disabled }: { value: T; options: { v: T; label: string; off?: boolean; hint?: string }[]; onChange: (v: T) => void; disabled?: boolean }) {
  return (
    <div className="inline-flex rounded-full border border-ink/15 p-1 bg-white/60">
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
