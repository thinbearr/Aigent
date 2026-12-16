import React from "react";

export function Chip({ tone, children }: { tone: string; children: React.ReactNode }) {
  const m: Record<string, string> = {
    iris: "bg-iris/12 text-iris", mint: "bg-mint/14 text-mint", amber: "bg-amber/16 text-amber",
    gold: "bg-gold/16 text-gold", rose: "bg-rose/12 text-rose", sky: "bg-sky/12 text-sky",
    slate: "bg-ink/[0.06] text-sub", ink: "bg-ink text-canvas",
  };
  return <span className={`chip uppercase tracking-wide text-[10px] font-bold ${m[tone] || m.slate}`}>{children}</span>;
}

export function Weight({ w }: { w: number }) {
  const pos = w >= 0;
  return <span className={`mono text-xs font-semibold px-1.5 py-0.5 rounded-md ${pos ? "bg-rose/12 text-rose" : "bg-mint/14 text-mint"}`}>{pos ? "+" : ""}{w.toFixed(1)}</span>;
}
