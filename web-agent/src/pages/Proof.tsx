import { useEffect, useRef, useState } from "react";
import { api, pct, useJson } from "../lib";
import { Donut, GroupedBars, Heat, Legend } from "../Charts";
import { Chip } from "../components";
import { Card, Title } from "../ui";

const SYS: Record<string, string> = { A: "Basic alarm rules", C: "Agent, no permission checks", D: "Agent with permission checks" };

function Mark({ ok }: { ok: boolean }) { return <span className={ok ? "text-mint" : "text-rose"} title={ok ? "matches reality" : "wrong"}>{ok ? "✓" : "✗"}</span>; }

function Replay() {
  const [src, setSrc] = useState<any>(null);
  const [job, setJob] = useState<any>(null);
  const [err, setErr] = useState("");
  const timer = useRef<any>(null);
  useEffect(() => { api("/agent/sources").then(setSrc).catch((e) => setErr(e.message)); return () => clearInterval(timer.current); }, []);
  const start = async (bundle: string) => {
    setErr(""); setJob(null);
    try {
      const { id } = await api("/agent/replay", { body: { bundle } });
      clearInterval(timer.current);
      timer.current = setInterval(async () => { try { const s = await api(`/agent/replay/${id}`); setJob(s); if (s.status !== "running") clearInterval(timer.current); } catch (e: any) { setErr(e.message); clearInterval(timer.current); } }, 700);
    } catch (e: any) { setErr(e.message); }
  };
  const m = job?.metrics;
  return (
    <div>
      <div className="grid md:grid-cols-2 gap-3">
        {src?.datasets?.map((d: any) => (
          <Card key={d.id}>
            <div className="font-semibold">{d.name}</div>
            <div className="text-sm text-sub mt-1">{d.episodes} short time windows recorded from a real system, {d.attacks} with an attack and {d.benign} without.</div>
            {d.synthetic?.length > 0 && <div className="text-xs text-amber mt-2">Honest note: the work orders in this data were written by us, because the original system has none.</div>}
            <button className="btn-accent px-5 py-2 mt-3" disabled={job?.status === "running"} onClick={() => start(d.id)}>{job?.bundle === d.id && job.status === "running" ? "Checking…" : "Check these recordings"}</button>
          </Card>))}
      </div>
      {err && <div className="text-rose text-sm mt-2">{err}</div>}
      {job && (
        <div className="mt-4">
          <div className="text-sm text-sub mb-2">Checked {job.done} of {job.total} windows…</div>
          {m && <div className="grid md:grid-cols-3 gap-3">{job.systems.map((k: string) => (
            <Card key={k}><div className="font-semibold">{SYS[k]}</div>
              <div className="text-sm mt-2">Caught <b>{pct(m[k].recall)}</b> of the attacks</div>
              <div className="text-sm">False alarms on normal windows: <b>{pct(m[k].fpr)}</b></div>
              <div className="text-sm">Right overall: <b>{pct(m[k].accuracy)}</b></div></Card>))}</div>}
          <Card className="mt-3 !p-0 overflow-hidden"><table className="w-full text-sm"><thead><tr className="text-left text-faint text-xs uppercase"><th className="p-3">What happened</th><th>Truth</th>{job.systems.map((k: string) => <th key={k}>{SYS[k]}</th>)}</tr></thead>
            <tbody>{job.rows.map((r: any) => (<tr key={r.id} className="border-t border-line"><td className="p-3">{r.name}</td><td><Chip tone={r.attack ? "rose" : "mint"}>{r.attack ? "attack" : "normal"}</Chip></td>
              {job.systems.map((k: string) => <td key={k}>{r.results[k] ? <><Chip tone={r.results[k].incident ? "rose" : "mint"}>{r.results[k].incident ? "alarm" : "quiet"}</Chip> <Mark ok={r.results[k].incident === r.attack} /></> : "–"}</td>)}</tr>))}</tbody></table></Card>
          <div className="text-xs text-faint mt-2">Small samples: treat these as an indication, not proof.</div>
        </div>)}
    </div>
  );
}

function Chart({ a, b, horizon }: { a: any[]; b: any[]; horizon: number }) {
  const W = 640, H = 220, L = 38, B = 22, T = 8, R = 10;
  const all = [...a, ...b].map((r) => r.temperature);
  const lo = Math.min(60, Math.floor(Math.min(...all) - 1)), hi = Math.max(100, Math.ceil(Math.max(...all) + 1));
  const X = (t: number) => L + ((W - L - R) * t) / horizon, Y = (v: number) => H - B - ((H - B - T) * (v - lo)) / (hi - lo);
  const path = (rows: any[]) => rows.map((r, i) => `${i ? "L" : "M"}${X(r.t).toFixed(1)} ${Y(r.temperature).toFixed(1)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full">
      {[70, 80, 90].map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke="rgb(var(--ink))" opacity=".08" /><text x={4} y={Y(v) + 3} fontSize="10" fill="rgb(var(--sub))">{v}°</text></g>)}
      <line x1={L} x2={W - R} y1={Y(85)} y2={Y(85)} stroke="rgb(var(--amber))" strokeDasharray="4 3" /><line x1={L} x2={W - R} y1={Y(95)} y2={Y(95)} stroke="rgb(var(--rose))" strokeDasharray="4 3" />
      <path d={path(a)} fill="none" stroke="rgb(var(--sky))" strokeWidth="2.4" /><path d={path(b)} fill="none" stroke="rgb(var(--brand))" strokeWidth="2.4" strokeDasharray="6 3" />
    </svg>
  );
}

function Controllers() {
  const [d, setD] = useState<any>(null);
  const [sel, setSel] = useState(0);
  useEffect(() => { api("/agent/plc-compare").then(setD).catch(() => setD({ available: false })); }, []);
  if (!d) return null;
  if (!d.available) return <Card className="text-sm text-sub">No comparison recorded yet.</Card>;
  const s = d.scenarios[sel];
  const agree = s.builtin.metrics.D === s.openplc.metrics.D;
  return (
    <Card>
      <div className="flex flex-wrap gap-2">{d.scenarios.map((x: any, i: number) => <button key={x.key} onClick={() => setSel(i)} className={`pill ${sel === i ? "bg-ink text-canvas" : ""}`}>{x.name}</button>)}</div>
      <div className="text-sm text-sub mt-3">{s.description}</div>
      <div className="mt-2"><Chart a={s.builtin.traj} b={s.openplc.traj} horizon={d.horizon} /></div>
      <div className="text-xs text-faint">Blue: built-in controller · orange dashed: the real OpenPLC controller. Same scenario, same simulated plant.</div>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-sm"><Chip tone={agree ? "mint" : "rose"}>{agree ? "Same verdict with both" : "Different verdicts"}</Chip>
        <span className="text-sub">Highest temperature: {s.builtin.metrics.peak.toFixed(1)}° (built-in) vs {s.openplc.metrics.peak.toFixed(1)}° (real controller)</span></div>
      <div className="text-xs text-faint mt-1">Six scenarios, one run each: an indication, not proof.</div>
    </Card>
  );
}

function BigPicture() {
  const merge = useJson<any>("/data/merge.json"), dual = useJson<any>("/data/dual.json");
  if (!merge || !dual) return null;
  const cols = merge.rows.map((r: any) => r.set), eng = ["A (rules)", "C (no Critic) v7", "v2", "v6", "v7"];
  const rows = eng.filter((e: string) => merge.columns.includes(e));
  const nice: Record<string, string> = { "A (rules)": "Rule detector", "C (no Critic) v7": "Agents, no Critic", v2: "Engine v2", v6: "Engine v6", v7: "Engine v7" };
  const cell = (r: string, c: string) => { const row = merge.rows.find((x: any) => x.set === c)?.cells[r]; return row ? { v: row.acc, clean: row.clean } : null; };
  const clean = ["H5", "FZ2"].filter(k => dual.sets[k]);
  const fa = clean.map(k => ({ label: k, sub: k === "H5" ? "24 cases" : "300 cases", bars: ["A", "C", "D", "E"].map(sk => ({ key: sk, value: (dual.sets[k].table[sk].fpr ?? 0) * 100 })) }));
  const t = dual.sets.FZ2.table.D;
  return (
    <div className="space-y-6">
      <div className="card p-6"><h3 className="font-display text-3xl">Every engine on every test set</h3>
        <p className="text-sub">Each square is how often a system got the alert right. Warm = poor, cool = good. A heavy outline marks a clean test; squares without it are sets the engine was developed on, so they flatter it.</p>
        <div className="mt-4"><Heat rows={rows.map((r: string) => nice[r] || r)} cols={cols} cell={(rn, c) => { const key = rows.find((r: string) => (nice[r] || r) === rn)!; return cell(key, c); }} /></div>
        <p className="tech">Technically: results-merge/comparison.md, five seeds per family on sets 1 to HD. v7 = v6 plus reading detector alerts.</p></div>
      <div className="grid md:grid-cols-2 gap-6">
        <div className="card p-6"><h3 className="font-display text-2xl">False alarms on the two clean tests</h3><p className="text-sub text-sm">Share of harmless alerts wrongly called an attack. Lower is better.</p>
          <div className="mt-2"><GroupedBars groups={fa} /></div><Legend keys={["A", "C", "D", "E"]} /></div>
        <div className="card p-6"><h3 className="font-display text-2xl">Outcome of 300 alerts (FZ2)</h3><p className="text-sub text-sm mb-3">What the full engine did with every alert in the biggest clean test.</p>
          <Donut center={`${Math.round(((t.tp + t.tn) / (t.tp + t.fp + t.tn + t.fn)) * 100)}%`} sub="correct" parts={[{ label: "attacks caught", value: t.tp, color: "#2E7D78" }, { label: "normal left alone", value: t.tn, color: "#6B7A3A" }, { label: "false alarms", value: t.fp, color: "#E6A12B" }, { label: "attacks missed", value: t.fn, color: "#D93A2B" }]} />
          <p className="tech">Technically: a consistency check against our own written policy (P1 to P9), not accuracy on unseen real attacks.</p></div>
      </div>
    </div>
  );
}

export default function Proof() {
  return (
    <div className="space-y-8">
      <Title kicker="Proof" tech="Held-out sets are frozen by hash before scoring; intervals are Wilson 95%; the rule detector, agents without the Critic and a single LLM are the baselines." sub="A demo is easy to make look good. This page shows the evidence, including where the agent is wrong.">How well does it work?</Title>
      <BigPicture />
      <div><div className="font-display font-semibold text-xl mb-3">On recordings from real systems</div><Replay /></div>
      <div><div className="font-display font-semibold text-xl mb-1">With a real controller instead of the built-in one</div>
        <div className="text-sm text-sub mb-3">Does the agent still work when the plant is run by real industrial control software?</div><Controllers /></div>
      <div className="grid md:grid-cols-3 gap-3">
        <a className="card p-5 hover:border-iris" href="/results/index.html" target="_blank" rel="noreferrer"><div className="font-semibold">All the numbers</div><div className="text-sm text-sub mt-1">Every test we ran, with error margins and the failures.</div></a>
        <a className="card p-5 hover:border-iris" href="/twin/index.html" target="_blank" rel="noreferrer"><div className="font-semibold">Digital twin</div><div className="text-sm text-sub mt-1">Replay recorded scenarios next to the plant's physics.</div></a>
        <Card><div className="font-semibold">Where it falls short</div><div className="text-sm text-sub mt-1">Everything here is a simulation or a recorded lab run. It has not been tried on a live factory. On one of our test sets it is right 75% of the time.</div></Card>
      </div>
    </div>
  );
}
