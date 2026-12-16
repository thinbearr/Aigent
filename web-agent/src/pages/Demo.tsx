import { useEffect, useRef, useState } from "react";
import { api, pct, usePoll } from "../lib";
import { Chip } from "../components";
import { Card, Dot, Seg, Term, Title } from "../ui";
import { Assist } from "../Assist";

const STAGES = [["prepare", "Get ready"], ["scenario", "Scenario happens"], ["watching", "Watch the plant"], ["investigate", "Agent investigates"], ["done", "Verdict"]];
const STAGES_REPLAY = [["loading", "Load the recording"], ["playing", "Logs play back"], ["investigate", "Agent investigates"], ["done", "Verdict"]];

/* ───────────── process chart (any variable) ───────────── */
export const METRICS: Record<string, { label: string; unit: string; key: string; target?: string; lo: number; hi: number; normal: [number, number]; lines: [number, string, string][] }> = {
  temperature: { label: "Temperature", unit: "°C", key: "temperature", target: "temp_sp", lo: 60, hi: 100, normal: [60, 80], lines: [[85, "Warning level", "rgb(var(--amber))"], [95, "Safety shutdown", "rgb(var(--rose))"]] },
  level: { label: "Tank level", unit: "%", key: "level", lo: 0, hi: 100, normal: [30, 85], lines: [[90, "Too full", "rgb(var(--amber))"], [20, "Too empty", "rgb(var(--amber))"]] },
  conveyor_speed: { label: "Conveyor speed", unit: " m/s", key: "conveyor_speed", target: "conveyor_sp", lo: 0, hi: 2.2, normal: [0.8, 1.2], lines: [[1.5, "Warning level", "rgb(var(--amber))"]] },
  pressure: { label: "Pressure", unit: " bar", key: "pressure", lo: 1, hi: 3, normal: [1.6, 2.4], lines: [[2.5, "Warning level", "rgb(var(--amber))"], [2.8, "Safety shutdown", "rgb(var(--rose))"]] },
  motor_current: { label: "Conveyor motor load", unit: " A", key: "motor_current", lo: 0, hi: 16, normal: [0, 12], lines: [[13.5, "Warning level", "rgb(var(--amber))"]] },
};

export function Chart({ samples, mark, metric }: { samples: any[]; mark?: number | null; metric: string }) {
  const M = METRICS[metric];
  const W = 700, H = 210, L = 48, R = 12, T = 10, B = 24;
  const maxT = Math.max(30, ...samples.map((s) => s.t));
  const vals = samples.flatMap((s) => [s[M.key], M.target ? s[M.target] : undefined]).filter((v) => typeof v === "number");
  const lo = Math.min(M.lo, ...(vals.length ? vals : [M.lo])), hi = Math.max(M.hi, ...(vals.length ? vals : [M.hi]));
  const X = (t: number) => L + ((W - L - R) * t) / maxT, Y = (v: number) => H - B - ((H - B - T) * (v - lo)) / (hi - lo);
  const line = (key: string) => samples.filter((s) => typeof s[key] === "number").map((s, i) => `${i ? "L" : "M"}${X(s.t).toFixed(1)} ${Y(s[key]).toFixed(1)}`).join(" ");
  const step = (hi - lo) / 4;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full">
      <rect x={L} y={Y(Math.min(M.normal[1], hi))} width={W - L - R} height={Math.max(0, Y(Math.max(M.normal[0], lo)) - Y(Math.min(M.normal[1], hi)))} fill="rgb(var(--mint))" opacity=".07" />
      {[0, 1, 2, 3, 4].map((i) => lo + step * i).map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke="rgb(var(--ink))" opacity=".08" /><text x={6} y={Y(v) + 3} fontSize="11" fill="rgb(var(--sub))">{Number.isInteger(v) ? v : v.toFixed(1)}</text></g>)}
      {M.lines.filter(([v]) => v >= lo && v <= hi).map(([v, label, col]) => <g key={label + v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke={col} strokeDasharray="5 4" /><text x={W - R - 4} y={Y(v) - 4} fontSize="11" fill={col} textAnchor="end">{label}</text></g>)}
      {mark != null && <g><line x1={X(mark)} x2={X(mark)} y1={T} y2={H - B} stroke="rgb(var(--brand))" strokeDasharray="3 3" /><text x={X(mark) + 4} y={T + 11} fontSize="11" fill="rgb(var(--brand))">scenario starts</text></g>}
      {M.target && samples.length > 1 && <path d={line(M.target)} fill="none" stroke="rgb(var(--sub))" strokeWidth="1.8" strokeDasharray="6 4" />}
      {samples.length > 1 && <path d={line(M.key)} fill="none" stroke="rgb(var(--brand))" strokeWidth="2.6" />}
      <text x={L} y={H - 6} fontSize="11" fill="rgb(var(--sub))">0 s</text><text x={W - R} y={H - 6} fontSize="11" fill="rgb(var(--sub))" textAnchor="end">{Math.round(maxT)} s</text>
    </svg>
  );
}

/* ───────────── the live plant ───────────── */
function Plant({ tele, history, samples, mark, running, onSwitch, switching, note, onReset }: any) {
  const [metric, setMetric] = useState<string>("temperature");
  const c = tele?.controller;
  const safety = tele?.sis_tripped ? ["Tripped (plant stopped)", "bad"] : tele?.sis_bypass ? ["Switched off", "warn"] : ["Armed", "ok"];
  const hot = tele && tele.temperature > 85;
  return (
    <Card>
      <div className="flex flex-wrap items-start gap-6">
        <div className="min-w-[230px]">
          <div className="label">The plant right now</div>
          <div className="mt-1 flex items-baseline gap-1">
            <span className={`font-display font-semibold text-6xl tabular-nums ${hot ? "text-rose" : ""}`}>{tele ? tele.temperature.toFixed(1) : "–"}</span><span className="text-2xl text-sub">°C</span>
          </div>
          <div className="text-sm text-sub">liquid in the heated tank</div>
          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-1 text-sm">
            <dt className="text-sub"><Term tip="The temperature the controller is currently trying to reach.">Target</Term></dt><dd className="font-semibold">{tele ? `${tele.temp_sp}°C` : "–"}</dd>
            <dt className="text-sub">Heater power</dt><dd className="font-semibold">{tele ? `${Math.round(tele.heater_out)}%` : "–"}</dd>
            <dt className="text-sub">Tank level</dt><dd className="font-semibold">{tele ? `${Math.round(tele.level)}%` : "–"}</dd>
            <dt className="text-sub">Conveyor speed</dt><dd className="font-semibold">{tele ? `${tele.conveyor_speed.toFixed(2)} m/s` : "–"}</dd>
            <dt className="text-sub">Feed pump</dt><dd className="font-semibold">{tele ? (tele.pump_run ? `running at ${Math.round(tele.pump_speed_sp)}%` : "stopped") : "–"}</dd>
            <dt className="text-sub"><Term tip="A separate safety system that shuts the plant down if it gets too hot or the pressure gets too high.">Safety system</Term></dt>
            <dd className="font-semibold flex items-center gap-1.5"><Dot tone={safety[1] as any} />{safety[0]}</dd>
          </dl>
        </div>
        <div className="flex-1 min-w-[300px]">
          <div className="flex flex-wrap items-center gap-3 justify-between">
            <div>
              <div className="label">Who controls the plant</div>
              <div className="text-sm text-sub mt-1 max-w-[380px]">The <Term tip="PLC: the small industrial computer that runs a machine, here deciding how hard to heat the tank.">controller</Term> decides how hard to heat. Use the real one running in Docker, or the built-in stand-in.</div>
            </div>
            <Seg value={c?.backend === "openplc" ? "openplc" : "builtin"} disabled={running || switching || !tele} onChange={onSwitch}
              options={[{ v: "builtin", label: "Built-in" }, { v: "openplc", label: "Real OpenPLC", off: tele ? !tele.openplc_reachable && c?.backend !== "openplc" : true,
                hint: tele && !tele.openplc_reachable ? "OpenPLC is not running. Start it with: scripts/openplc_testbed.sh up" : undefined }]} />
          </div>
          <div className="mt-2 text-xs text-sub flex items-center gap-1.5">
            <Dot tone={c?.backend === "openplc" ? (c.connected ? "ok" : "warn") : "idle"} />
            {c?.backend === "openplc" ? (c.connected ? "Connected to the real OpenPLC controller" : "Waiting for OpenPLC…") : "Using the built-in controller"}
            {tele && !tele.openplc_reachable && c?.backend !== "openplc" ? <span className="text-faint"> · real OpenPLC is not running (scripts/openplc_testbed.sh up)</span> : null}
          </div>
          {note && <div className="text-xs text-rose mt-1">{note}</div>}
          <button className="mt-3 text-sm font-semibold text-iris hover:underline disabled:opacity-40" disabled={running} onClick={onReset}>↺ Reset the plant to normal</button>
        </div>
      </div>
      <div className="mt-4 flex flex-wrap gap-2">{Object.entries(METRICS).map(([k, m]) => (
        <button key={k} onClick={() => setMetric(k)} className={`pill ${metric === k ? "bg-ink text-canvas" : ""}`}>{m.label}</button>))}</div>
      <div className="mt-2"><Chart samples={running || samples.length ? samples : history} mark={mark} metric={metric} /></div>
      <div className="text-xs text-faint">Solid orange: the measured value{METRICS[metric].target ? ". Dashed: the target set on the controller" : ""}. Green band: the normal range.</div>
    </Card>
  );
}

/* ───────────── scenario picker ───────────── */
function Picker({ cards, sel, setSel, disabled }: any) {
  const group = (kind: string, title: string, sub: string, tone: string) => (
    <div>
      <div className="flex items-center gap-2"><Chip tone={tone}>{title}</Chip></div>
      <div className="text-sm text-sub mt-1 mb-3">{sub}</div>
      <div className="grid gap-2">
        {cards.filter((c: any) => c.kind === kind).map((c: any) => (
          <button key={c.key} disabled={disabled || c.blocked} onClick={() => setSel(c.key)}
            className={`text-left rounded-3xl border p-4 transition-colors disabled:opacity-50 ${sel === c.key ? "border-iris bg-card shadow-soft" : "border-line bg-card/70 hover:border-iris/60"}`}>
            <div className="font-semibold leading-snug">{c.title}</div>
            <div className="text-sm text-sub mt-1">{c.story}</div>
            {c.tricky && <div className="text-xs text-amber mt-1.5">Why it is tricky: {c.tricky}</div>}
          </button>))}
      </div>
    </div>
  );
  return (
    <div className="grid md:grid-cols-2 gap-6">
      {group("normal", "Normal work", "Approved or routine changes. A good system should stay quiet.", "mint")}
      {group("attack", "Attacks", "Someone doing something they should not. A good system should raise the alarm.", "rose")}
    </div>
  );
}

/* ───────────── progress + verdict ───────────── */
function Progress({ job }: { job: any }) {
  const ST = job.kind === "replay" ? STAGES_REPLAY : STAGES;
  const at = ST.findIndex(([k]) => k === job.stage);
  return (
    <div className="flex flex-wrap gap-2 items-center">
      {ST.map(([k, label], i) => {
        const done = job.status === "done" || i < at, now = i === at && job.status === "running";
        return <span key={k} className={`px-3 py-1.5 rounded-full text-sm font-semibold border ${done ? "bg-mint/15 border-mint/30 text-mint" : now ? "bg-iris text-onbrand border-iris animate-pulse" : "border-line text-faint"}`}>{done ? "✓ " : ""}{label}</span>;
      })}
      {job.status === "running" && <span className="text-sm text-sub ml-1">{job.stage_text}…</span>}
    </div>
  );
}

function Verdict({ job }: { job: any }) {
  const [more, setMore] = useState(false);
  const [showLogs, setShowLogs] = useState(false);
  const res = job.result, tr = job.truth;
  const alerts: any[] = res?.alerts || [];
  const a = alerts.find((x) => x.incident) || alerts[0];
  const flagged = tr.flagged, rules = res?.triggered ?? alerts.length;
  const ev = a ? [...a.evidence].sort((x: any, y: any) => Math.abs(y.weight) - Math.abs(x.weight)).slice(0, 5) : [];
  const story = tr.is_attack
    ? (flagged ? "A real attack, and the agent caught it." : "A real attack that the agent missed.")
    : (flagged ? "Normal, approved work, but the agent raised a false alarm." : (rules > 0 ? "Normal, approved work. A basic alarm would have cried wolf; the agent checked the paperwork and stayed quiet." : "Normal work. Nothing to see."));
  return (
    <Card className={flagged ? "border-rose/40" : "border-mint/40"}>
      <div className="flex flex-wrap items-center gap-3">
        <span className={`inline-flex items-center gap-2 px-4 py-2 rounded-full font-semibold text-onbrand ${flagged ? "bg-rose" : "bg-mint"}`}>{flagged ? "⚠ The agent raised an alarm" : "✓ The agent decided this is normal"}</span>
        {a && <span className="text-sm text-sub">How sure it is that this is an attack: <b>{pct(a.confidence)}</b></span>}
      </div>
      <div className={`mt-4 rounded-3xl p-4 ${tr.correct ? "bg-mint/10" : "bg-rose/10"}`}>
        <div className="label">Answer key (the agent never saw this)</div>
        <div className="mt-1 font-semibold">{tr.title}: {tr.is_attack ? "a real attack" : "normal, approved work"}. {tr.correct ? "The agent was right." : "The agent got this one wrong."}</div>
        <div className="text-sm text-sub mt-1">{story}</div>
        {!tr.correct && <div className="text-xs text-sub mt-1">Mistakes like this are exactly what the project measures. See the Proof page for how often it happens.</div>}
      </div>
      <div className="text-sm text-sub mt-3">A basic rule-based alarm fired <b>{rules}</b> time{rules === 1 ? "" : "s"} on these logs.</div>

      {a && (<>
        <p className="mt-5 text-sm text-sub">{a.summary}</p>
        <Assist alert={a} reading={res?.ticket_reading} />
        <div className="label mt-5">What it based the decision on</div>
        <div className="mt-2 divide-y divide-ink/10">
          {ev.map((e: any) => (
            <div key={e.id} className="py-2 flex gap-3 text-sm">
              <span className={`shrink-0 w-6 h-6 rounded-full grid place-items-center text-xs font-bold ${e.weight > 0 ? "bg-rose/15 text-rose" : "bg-mint/15 text-mint"}`} title={e.weight > 0 ? "points toward an attack" : "points toward normal work"}>{e.weight > 0 ? "▲" : "▼"}</span>
              <span>{e.text}</span>
            </div>))}
        </div>
        <div className="text-xs text-faint mt-1">▲ makes it look more like an attack · ▼ makes it look more like normal work</div>
        {a.actions?.length > 0 && (<><div className="label mt-5">Suggested next steps (a person decides)</div>
          <ul className="mt-2 list-disc pl-5 text-sm space-y-1">{a.actions.slice(0, 4).map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></>)}
        <button className="mt-5 text-sm font-semibold text-iris hover:underline" onClick={() => setMore(!more)}>{more ? "Hide details" : "Show the full investigation"}</button>
        {more && (
          <div className="mt-3 space-y-4 text-sm">
            {a.alternatives?.length > 0 && <div><div className="label">Innocent explanations it checked</div>
              <ul className="mt-1 space-y-1">{a.alternatives.map((x: any) => <li key={x.id}><Chip tone={x.outcome === "supported" ? "mint" : x.outcome === "rejected" ? "rose" : "amber"}>{x.outcome === "supported" ? "fits" : x.outcome === "rejected" ? "does not fit" : "partly fits"}</Chip> <span className="ml-2">{x.label}</span></li>)}</ul></div>}
            {a.timeline?.length > 0 && <div><div className="label">Timeline</div>
              <ul className="mt-1 space-y-1">{a.timeline.map((t: any, i: number) => <li key={i}><span className="mono text-xs text-faint">{String(t.t).replace("T", " ").slice(11, 19)}</span> · {t.text}</li>)}</ul></div>}
            <div className="text-xs text-faint">{a.tool_calls} read-only lookups · nothing in the plant was changed by the agent.</div>
          </div>)}
      </>)}
      {!a && <div className="mt-4 text-sm text-sub">The logs contained nothing that a rule would even look at.</div>}
      {job.kind !== "replay" && job.logs?.length > 0 && (<div className="mt-4">
        <button className="text-sm font-semibold text-iris hover:underline" onClick={() => setShowLogs(!showLogs)}>{showLogs ? "Hide the logs" : `Show the ${job.logs.length} log lines the plant wrote`}</button>
        {showLogs && <div className="mt-2 overflow-x-auto rounded-2xl border border-line"><table className="w-full text-xs"><thead><tr className="text-left text-faint uppercase"><th className="p-2">Time</th><th>Where</th><th>What happened</th><th>Who</th><th>Result</th><th>Details</th></tr></thead>
          <tbody>{job.logs.map((l: any) => <tr key={l.id} className="border-t border-line align-top"><td className="p-2 mono whitespace-nowrap">{l.time}</td><td>{l.where}</td><td className="font-semibold">{l.what}</td><td>{l.who || "–"}{l.from_ip ? <span className="text-faint"> · {l.from_ip}</span> : null}</td><td>{l.result}</td><td className="text-sub">{l.note}</td></tr>)}</tbody></table></div>}
      </div>)}
    </Card>
  );
}

/* ───────────── real recordings ───────────── */
function Recordings({ recs, sel, setSel, disabled }: any) {
  const rec = recs.find((r: any) => r.id === sel.bundle);
  return (
    <div className="space-y-4">
      <div className="rounded-3xl bg-amber/10 p-4 text-sm"><b>Real recorded logs, not the simulated plant.</b> These were captured from lab systems while real attacks and real maintenance happened. They are not from a live factory, and they come from a different system than the simulated Kaveri plant, so there is no plant to watch here, only the logs.</div>
      <div className="grid md:grid-cols-2 gap-3">
        {recs.map((r: any) => (
          <button key={r.id} disabled={disabled} onClick={() => setSel({ bundle: r.id, window: "" })}
            className={`text-left rounded-3xl border p-4 transition-colors ${sel.bundle === r.id ? "border-iris bg-card shadow-soft" : "border-line bg-card/70 hover:border-iris/60"}`}>
            <div className="font-semibold leading-snug">{r.name}</div>
            <div className="text-sm text-sub mt-1">{r.blurb}</div>
            <div className="text-xs text-faint mt-1">{r.windows.length} recorded windows</div>
            {r.synthetic?.length > 0 && <div className="text-xs text-amber mt-1">Honest note: the work orders in this recording were written by us, because the original system has none.</div>}
          </button>))}
      </div>
      {rec && (<div>
        <div className="label mb-2">Pick a window of the recording</div>
        <div className="max-h-[260px] overflow-y-auto rounded-3xl border border-line bg-card/70 p-2 grid sm:grid-cols-2 gap-1.5">
          {rec.windows.map((w: any) => (
            <button key={w.id} disabled={disabled} onClick={() => setSel({ bundle: rec.id, window: w.id })}
              className={`text-left rounded-2xl px-3 py-2 text-sm border ${sel.window === w.id ? "border-iris bg-card font-semibold" : "border-transparent hover:bg-card"}`}>
              {w.name.replace(/_/g, " ")} <span className="text-xs text-faint">· {w.minutes} min</span></button>))}
        </div>
        <div className="text-xs text-faint mt-1">The window names describe what was recorded; whether the agent gets it right is revealed afterwards.</div>
      </div>)}
    </div>
  );
}

function Feed({ job }: { job: any }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight; }, [job.logs?.length]);
  const src = job.source;
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-2 justify-between">
        <div><div className="label">Recorded logs, playing back</div>
          <div className="text-sm text-sub">{src ? <>From <b>{src.name}</b>. Showing {job.logs.length}{job.total_events > job.logs.length ? ` of ${job.total_events}` : ""} log lines; the agent reads all {job.total_events ?? "of them"}.</> : "Loading…"}</div></div>
        <Chip tone="amber">recorded lab data</Chip>
      </div>
      <div ref={box} className="mt-3 max-h-[300px] overflow-y-auto rounded-2xl border border-line bg-card/70">
        <table className="w-full text-xs"><thead className="sticky top-0 bg-card"><tr className="text-left text-faint uppercase"><th className="p-2">Time</th><th>Where</th><th>What happened</th><th>Who</th><th>Details</th></tr></thead>
          <tbody>{(job.logs || []).map((l: any) => <tr key={l.id} className="border-t border-line align-top"><td className="p-2 mono whitespace-nowrap">{l.time}</td><td>{l.where}</td><td className="font-semibold">{l.what}</td><td>{l.who || "–"}{l.from_ip ? <span className="text-faint"> · {l.from_ip}</span> : null}</td><td className="text-sub">{l.note}</td></tr>)}</tbody></table>
        {!job.logs?.length && (job.total_events === 0
          ? <div className="p-4 text-sm text-sub">This window of the recording contains no log lines the agent can use. In this dataset normal traffic leaves nothing unusual to look at, and some attacks (such as quiet port scans) leave no trace in the logs it was given. An agent that reads logs cannot catch what the logs do not show. The Proof page lists these cases.</div>
          : <div className="p-4 text-sm text-faint">Waiting for the first log line…</div>)}
      </div>
      {src?.limits?.length > 0 && job.status === "done" && <ul className="mt-2 text-xs text-faint list-disc pl-5">{src.limits.slice(0, 3).map((l: string, i: number) => <li key={i}>{l}</li>)}</ul>}
    </Card>
  );
}

/* ───────────── the page ───────────── */
export default function Demo() {
  const [cards, setCards] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [sel, setSel] = useState<string | null>(null);
  const [pace, setPace] = useState<"watch" | "quick">("watch");
  const [readTickets, setReadTickets] = useState(true);
  const [jobId, setJobId] = useState<string | null>(null);
  const [job, setJob] = useState<any>(null);
  const [switching, setSwitching] = useState(false);
  const [note, setNote] = useState("");
  const [tab, setTab] = useState<"plant" | "recorded">("plant");
  const [recs, setRecs] = useState<any[]>([]);
  const [recSel, setRecSel] = useState<{ bundle: string; window: string }>({ bundle: "", window: "" });
  const [history, setHistory] = useState<any[]>([]);
  const t0 = useRef(Date.now());
  const running = job?.status === "running";

  useEffect(() => { api("/agent/demo/overview").then((o) => setCards(o.cards)).catch((e) => setErr(e.message)); }, []);
  useEffect(() => { api("/agent/demo/recordings").then((o) => setRecs(o.recordings)).catch(() => {}); }, []);
  const { data: tele, error: teleErr } = usePoll(() => api("/agent/demo/telemetry"), 2000, !running && tab === "plant");
  useEffect(() => {
    if (!tele) return;
    setHistory((h) => [...h, { ...tele, t: (Date.now() - t0.current) / 1000 }].slice(-60).map((p, _, a) => ({ ...p, t: p.t - a[0].t })));
  }, [tele]);
  useEffect(() => {
    if (!jobId) return;
    let live = true;
    const id = setInterval(async () => {
      try { const j = await api(`/agent/demo/jobs/${jobId}`); if (!live) return; setJob(j); if (j.status !== "running") clearInterval(id); }
      catch (e: any) { setErr(e.message); clearInterval(id); }
    }, 1000);
    return () => { live = false; clearInterval(id); };
  }, [jobId]);

  const run = async () => {
    setErr(""); setJob(null);
    try {
      if (tab === "recorded") {
        if (!recSel.window) return;
        const { id } = await api("/agent/demo/replay", { body: { bundle: recSel.bundle, window: recSel.window, pace } });
        setJobId(id); setJob({ status: "running", kind: "replay", stage: "loading", stage_text: "Starting", samples: [], stages: [], logs: [] });
      } else {
        if (!sel) return;
        const { id } = await api("/agent/demo/run", { body: { key: sel, pace, read_tickets: readTickets } }); setJobId(id); setJob({ status: "running", stage: "prepare", stage_text: "Starting", samples: [], stages: [] });
      }
    } catch (e: any) { setErr(e.message); }
  };
  const switchTo = async (b: string) => {
    setSwitching(true); setNote("");
    try { await api("/agent/demo/controller", { body: { backend: b } }); } catch (e: any) { setNote(e.message); }
    setSwitching(false);
  };
  const resetPlant = async () => { setErr(""); setJob(null); setJobId(null); setHistory([]); try { await api("/agent/demo/reset", { method: "POST", body: {} }); } catch (e: any) { setErr(e.message); } };
  const mark = job?.stages?.find((s: any) => s.stage === "scenario")?.t ?? null;
  const liveTele = running && job?.samples?.length ? { ...(tele || {}), ...job.samples[job.samples.length - 1], controller: job.controller || tele?.controller, openplc_reachable: tele?.openplc_reachable ?? true } : tele;
  const chosen = cards.find((c) => c.key === sel);
  const recWin = recs.find((r) => r.id === recSel.bundle)?.windows.find((w: any) => w.id === recSel.window);
  const canRun = tab === "recorded" ? !!recSel.window : !!sel && !!tele;

  return (
    <div className="space-y-6">
      <Title kicker="Try it" tech="Each card runs a scripted scenario on the simulated Kaveri plant (built-in or real OpenPLC controller); the agent reads only the plant's logs and tickets through a read-only gateway." sub={<>Pick something that could happen on a factory floor. We make it happen on a simulated plant, let the agent read the plant's logs, and see whether it can tell <b>normal approved work</b> from <b>a real attack</b>. The agent can only read: it never changes anything.</>}>
        See it work, live
      </Title>
      <Seg value={tab} disabled={running} onChange={(v) => { setTab(v); setJob(null); setJobId(null); setErr(""); }}
        options={[{ v: "plant", label: "On the simulated plant" }, { v: "recorded", label: "On real recorded logs" }]} />
      {(err || (tab === "plant" && teleErr)) && <div className="text-rose text-sm font-semibold">{err || "Cannot reach the plant. Start everything with: cyberarena demo up"}</div>}

      {tab === "plant" && <Plant tele={liveTele} history={history} samples={job?.samples || []} mark={mark} running={running} onSwitch={switchTo} switching={switching} note={note} onReset={resetPlant} />}

      <div>
        <div className="font-display font-semibold text-xl mb-3">1. Pick what happens</div>
        {tab === "plant" ? <Picker cards={cards} sel={sel} setSel={setSel} disabled={running} /> : <Recordings recs={recs} sel={recSel} setSel={setRecSel} disabled={running} />}
      </div>

      <Card className="flex flex-wrap items-center gap-4">
        <div className="flex-1 min-w-[240px]">
          <div className="font-display font-semibold text-xl">2. Run it</div>
          <div className="text-sm text-sub mt-0.5">{tab === "recorded" ? (recWin ? <>Selected: <b>{recWin.name.replace(/_/g, " ")}</b></> : "Choose a recording and a window above.") : chosen ? <>Selected: <b>{chosen.title}</b></> : "Choose a scenario above."}</div>
        </div>
        <Seg value={pace} onChange={setPace} disabled={running} options={[{ v: "watch", label: "Watch it (about 25 s)" }, { v: "quick", label: "Quick (about 8 s)" }]} />
        {tab === "plant" && <label className="text-sm text-sub flex items-center gap-2" title="Some work orders are just a sentence. The AI turns the sentence into a limit; the agent's rules still do the checking. Needs an OpenAI key.">
          <input type="checkbox" checked={readTickets} disabled={running} onChange={(e) => setReadTickets(e.target.checked)} /> AI reads work orders</label>}
        <button className="btn-accent px-6 py-3 text-base" disabled={!canRun || running} onClick={run}>{running ? "Running…" : tab === "recorded" ? "▶ Replay this recording" : "▶ Run on the plant"}</button>
      </Card>

      {job && <Card><Progress job={job} />
        {job.scenario_steps?.length > 0 && <ul className="mt-3 text-sm text-sub list-disc pl-5 space-y-0.5">{job.scenario_steps.slice(0, 6).map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>}
        {job.status === "error" && <div className="mt-3 text-rose text-sm font-semibold">{job.error}</div>}</Card>}
      {job?.kind === "replay" && <Feed job={job} />}
      {job?.status === "done" && job.truth && <Verdict job={job} />}
    </div>
  );
}
