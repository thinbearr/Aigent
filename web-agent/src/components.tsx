import React from "react";

export const AGENTS: Record<string, { color: string; glyph: string; name: string }> = {
  Orchestrator: { color: "#E8551F", glyph: "◆", name: "Orchestrator" },
  Blue: { color: "#3A6CA8", glyph: "✦", name: "Blue · evidence" },
  Critic: { color: "#C2922B", glyph: "⟁", name: "Critic · challenge" },
  Forensics: { color: "#2E8B57", glyph: "◇", name: "Forensics · timeline" },
  System: { color: "#8A756C", glyph: "•", name: "System" },
  "Report writer": { color: "#1B1310", glyph: "✎", name: "Report" },
};

export function Avatar({ agent, sm }: { agent: string; sm?: boolean }) {
  const a = AGENTS[agent] || AGENTS.System;
  const s = sm ? "w-6 h-6 text-[11px]" : "w-9 h-9 text-sm";
  return (
    <div className={`${s} rounded-full grid place-items-center font-bold shrink-0`}
      style={{ background: `${a.color}1a`, color: a.color, boxShadow: `inset 0 0 0 1.5px ${a.color}33` }}>
      {a.glyph}
    </div>
  );
}

// radial confidence dial
export function Dial({ value, incident }: { value: number; incident: boolean }) {
  const r = 52, c = 2 * Math.PI * r, pct = Math.max(0, Math.min(1, value));
  const col = incident ? "#D8381C" : "#2E8B57";
  return (
    <div className="relative w-[136px] h-[136px] shrink-0">
      <svg viewBox="0 0 136 136" className="w-full h-full -rotate-90">
        <circle cx="68" cy="68" r={r} fill="none" stroke="#EAD7D0" strokeWidth="12" />
        <circle cx="68" cy="68" r={r} fill="none" stroke={col} strokeWidth="12" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct)} style={{ transition: "stroke-dashoffset 1s cubic-bezier(.2,.7,.2,1)" }} />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <div className="display text-4xl tabular-nums" style={{ color: col }}>{Math.round(pct * 100)}<span className="text-xl">%</span></div>
          <div className="label mt-0.5">confidence</div>
        </div>
      </div>
    </div>
  );
}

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
