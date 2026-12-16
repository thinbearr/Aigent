import { useEffect, useRef, useState } from "react";
import { api, pct, usePoll } from "../lib";
import { Chip } from "../components";
import { Card, Dot, Title } from "../ui";
import { Assist } from "../Assist";
import { Timeline } from "../Charts";
import { Chart, METRICS } from "./Demo";

const KIND: Record<string, [string, string]> = { attack_suspected: ["rose", "Possible attack"], needs_review: ["amber", "Needs a human look"], cleared: ["mint", "Approved change, cleared"] };

function notifyChip(n: any) {
  if (!n || n.status === "pending") return <Chip tone="slate">sending…</Chip>;
  if (n.status === "sent") return <span className="flex gap-1"><Chip tone="mint">sent to the owner</Chip>{n.acknowledged && <Chip tone="sky">confirmed by n8n</Chip>}</span>;
  if (n.status === "failed") return <Chip tone="rose">not delivered</Chip>;
  return <Chip tone="slate">not sent</Chip>;
}
const notifyWhy = (n: any) => (n?.status === "failed" ? `n8n did not answer (${n.error}).` : n?.status === "skipped" ? n.error : n?.status === "sent" ? `Delivered in ${n.seconds}s${n.attempts > 1 ? ` after ${n.attempts} tries` : ""}.` : "");

function AlertCard({ a }: { a: any }) {
  const [open, setOpen] = useState(false);
  const [detail, setDetail] = useState<any>(null);
  const [k, label] = KIND[a.kind] || ["slate", a.kind];
  const toggle = async () => { setOpen(!open); if (!detail) { try { setDetail(await api(`/agent/live/alerts/${a.id}`)); } catch {} } };
  return (
    <Card className={a.incident ? "border-rose/40" : ""}>
      <div className="flex flex-wrap items-center gap-2">
        <Chip tone={k}>{label}</Chip><span className="font-semibold">{a.id}</span><span className="text-sm text-sub">{a.detected_at} · {a.asset} · {Math.round((a.confidence || 0) * 100)}% sure it is an attack</span>
        <span className="ml-auto">{notifyChip(a.notify)}</span>
      </div>
      <p className="text-sm mt-2 leading-relaxed">{a.plain}</p>
      <div className="text-xs text-faint mt-1">{notifyWhy(a.notify)}</div>
      <button className="mt-2 text-sm font-semibold text-iris hover:underline" onClick={toggle}>{open ? "Hide the investigation" : "Show the investigation and ask why"}</button>
      {open && detail && (
        <div className="mt-2">
          <Assist alert={detail.alert} reading={detail.ticket_reading} />
          <div className="label mt-4">Evidence</div>
          <div className="mt-1 divide-y divide-ink/10">{detail.alert.evidence.map((e: any) => (
            <div key={e.id} className="py-1.5 flex gap-3 text-sm"><span className={`shrink-0 w-6 h-6 rounded-full grid place-items-center text-xs font-bold ${e.weight > 0 ? "bg-rose/15 text-rose" : "bg-mint/15 text-mint"}`}>{e.weight > 0 ? "▲" : "▼"}</span><span>{e.text}</span></div>))}</div>
        </div>)}
    </Card>
  );
}

export default function Live() {
  const { data: st, error } = usePoll(() => api("/agent/live/status"), 2000);
  const { data: tele } = usePoll(() => api("/agent/demo/telemetry"), 2000);
  const [cards, setCards] = useState<any[]>([]);
  const [lines, setLines] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [sel, setSel] = useState("");
  const [metric, setMetric] = useState("temperature");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const cursor = useRef(0);
  const t0 = useRef(Date.now());
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => { api("/agent/demo/overview").then((o) => setCards(o.cards)).catch(() => {}); }, []);
  useEffect(() => {
    let live = true;
    const id = setInterval(async () => {
      try {
        const r = await api(`/agent/live/feed?since=${cursor.current}`);
        if (!live || !r.lines.length) return;
        const top = Math.max(...r.lines.map((l: any) => l.id));
        if (top < cursor.current) cursor.current = 0;
        cursor.current = Math.max(cursor.current, top);
        setLines((old) => [...old, ...r.lines].slice(-80));
      } catch {}
    }, 1500);
    return () => { live = false; clearInterval(id); };
  }, []);
  useEffect(() => { if (st && st.stats.resets) { cursor.current = 0; } }, [st?.stats?.resets]);
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight; }, [lines.length]);
  useEffect(() => { if (tele) setHistory((h) => [...h, { ...tele, t: (Date.now() - t0.current) / 1000 }].slice(-90).map((p, _, a) => ({ ...p, t: p.t - a[0].t }))); }, [tele]);

  const s = st?.stats;
  const ago = s?.last_poll ? Math.max(0, Math.round(Date.now() / 1000 - s.last_poll)) : null;
  const call = async (path: string, body?: any) => { setBusy(true); setMsg(""); try { return await api(path, { method: "POST", body: body ?? {} }); } catch (e: any) { setMsg(e.message); } finally { setBusy(false); } };
  const failed = st?.alerts?.some((a: any) => a.notify?.status === "failed");

  return (
    <div className="space-y-6">
      <Title kicker="Live" tech="A monitor polls the evidence API, treats detection-rule hits and process alarms as triggers, waits for the burst to settle, runs the same LangGraph investigation, and posts a signed webhook to n8n." sub="The agent watches the plant's logs all the time. While things are normal it stays quiet. When something looks worth checking it investigates by itself and, if it matters, tells the owner through n8n. Make something happen below and watch it notice.">Live monitoring</Title>
      {error && <div className="text-rose text-sm font-semibold">Cannot reach the agent. Start everything with: cyberarena demo up</div>}

      <Card>
        <div className="flex flex-wrap items-center gap-6">
          <div>
            <div className="flex items-center gap-2 text-lg font-semibold"><Dot tone={s?.running ? "ok" : "idle"} />{s?.running ? "Watching the plant" : "Not watching"}</div>
            <div className="text-sm text-sub mt-1">{s ? `${s.events_seen} log lines seen · ${s.investigations} checks run · ${s.alerts_sent} messages sent` : "…"}{ago != null && s?.running ? ` · last look ${ago}s ago` : ""}</div>
            {s?.last_error && <div className="text-xs text-amber mt-1">Cannot reach the plant right now ({s.last_error}); retrying.</div>}
          </div>
          <div className="flex gap-2 ml-auto">
            {s?.running ? <button className="btn-soft px-4 py-2" disabled={busy} onClick={() => call("/agent/live/stop")}>Pause watching</button>
              : <button className="btn-accent px-4 py-2" disabled={busy} onClick={() => call("/agent/live/start")}>Start watching</button>}
            <button className="btn-soft px-4 py-2" disabled={busy} onClick={async () => { const r = await call("/agent/live/test-notify"); if (r) setMsg(r.result.status === "sent" ? "Test message sent to n8n." : `Test message not delivered: ${r.result.error}`); }}>Send a test message</button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-sub">
          <span>Owner messages go to <b>n8n</b> at <span className="mono">{st?.notifier?.host}</span>{st?.notifier?.signed ? ", signed so it can tell they are genuine" : ""}.</span>
          <label className="flex items-center gap-2"><input type="checkbox" checked={!!st?.config?.notify_cleared} onChange={(e) => call("/agent/live/config", { notify_cleared: e.target.checked })} />Also tell me about approved changes that were cleared</label>
        </div>
        {(failed || msg) && <div className="mt-2 text-sm text-amber">{msg || "n8n did not answer. Start it (docker compose -f docker-compose.n8n.yml up -d), or run python scripts/fake_n8n.py for a stand-in. Alerts are still shown here."}</div>}
      </Card>

      <div className="grid md:grid-cols-2 gap-5">
        <Card>
          <div className="label">Live log from the plant</div>
          <div className="text-xs text-faint">Routine activity scrolls by quietly. Lines the agent finds worth checking turn orange.</div>
          <div ref={box} className="mt-2 h-[260px] overflow-y-auto rounded-2xl border border-line bg-card/70">
            <table className="w-full text-xs"><tbody>{lines.map((l) => (
              <tr key={l.id} className={`border-t border-line align-top ${l.trigger ? "bg-amber/20" : ""}`}><td className="p-1.5 mono whitespace-nowrap">{l.time}</td><td>{l.where}</td><td className="font-semibold">{l.what}</td><td>{l.who || ""}</td><td className="text-sub">{l.note}</td></tr>))}</tbody></table>
            {!lines.length && <div className="p-4 text-sm text-faint">Waiting for log lines…</div>}
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between"><div className="label">The plant right now</div><div className="text-sm font-semibold">{tele ? `${tele.temperature.toFixed(1)} °C · ${tele.controller?.label || ""}` : ""}</div></div>
          <div className="flex flex-wrap gap-1.5 mt-2">{Object.entries(METRICS).map(([k, m]) => <button key={k} onClick={() => setMetric(k)} className={`pill text-xs ${metric === k ? "bg-ink text-canvas" : ""}`}>{m.label}</button>)}</div>
          <div className="mt-1"><Chart samples={history} metric={metric} /></div>
        </Card>
      </div>

      <Card>
        <div className="font-display font-semibold text-xl">Make something happen</div>
        <div className="text-sm text-sub mt-1">This changes the live plant directly. The monitor is not told: it has to notice by itself. Normal work should stay quiet; attacks should reach the owner in about 10 seconds.</div>
        <div className="mt-3 flex flex-wrap gap-3 items-center">
          <select value={sel} onChange={(e) => setSel(e.target.value)} className="border border-line rounded-full px-4 py-2 bg-card/70 text-sm min-w-[320px]">
            <option value="">Choose what happens on the plant…</option>
            <optgroup label="Normal work (should stay quiet)">{cards.filter((c) => c.kind === "normal").map((c) => <option key={c.key} value={c.key}>{c.title}</option>)}</optgroup>
            <optgroup label="Attacks (should alert the owner)">{cards.filter((c) => c.kind === "attack").map((c) => <option key={c.key} value={c.key}>{c.title}</option>)}</optgroup>
          </select>
          <button className="btn-accent px-6 py-2.5" disabled={!sel || busy} onClick={() => call("/agent/live/trigger", { key: sel })}>▶ Make it happen on the plant</button>
          <button className="btn-soft px-4 py-2" disabled={busy} onClick={() => call("/agent/demo/reset")}>↺ Reset the plant</button>
        </div>
      </Card>

      <div>
        <div className="font-display font-semibold text-xl mb-3">What the agent found by itself</div>
        <Card className="mb-4"><div className="label mb-1">Alerts over time</div>
          <Timeline points={[...(st?.alerts || [])].reverse().map((a: any) => ({ t: a.detected_at, conf: a.confidence || 0, incident: !!a.incident, sent: a.notify?.status === "sent" }))} />
          <p className="text-xs text-sub mt-1">Circle = possible attack, square = approved change cleared, dashed ring = owner messaged.</p></Card>
        {!st?.alerts?.length && <Card className="text-sm text-sub">Nothing yet. That is what normal looks like: the agent keeps watching and only speaks up when something is worth checking.</Card>}
        <div className="space-y-3">{(st?.alerts || []).map((a: any) => <AlertCard key={a.id} a={a} />)}</div>
      </div>

      {st?.acks?.length > 0 && (
        <div>
          <div className="font-display font-semibold text-xl mb-3">What the owner received</div>
          <div className="space-y-2">{st.acks.slice(0, 5).map((x: any, i: number) => (
            <Card key={i}><div className="text-xs text-faint">{x.t} · {x.id} · via {x.channel || "n8n"}</div><pre className="whitespace-pre-wrap text-sm mt-1 font-sans">{x.message}</pre></Card>))}</div>
        </div>)}

      <details className="text-sm text-sub"><summary className="cursor-pointer font-semibold">Behind the scenes (what the monitor did)</summary>
        <ul className="mt-2 space-y-0.5">{(st?.activity || []).slice(0, 12).map((a: any, i: number) => <li key={i}><span className="mono text-xs text-faint">{a.t}</span> · {a.text}</li>)}</ul></details>
    </div>
  );
}
