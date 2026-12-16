import { useState } from "react";
import { api, pct } from "../lib";
import { Chip } from "../components";
import { Card, Title } from "../ui";
import { Assist } from "../Assist";

type Pick = { name: string; b64: string } | null;
const readFile = (f: File): Promise<{ name: string; b64: string }> => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res({ name: f.name, b64: String(r.result).split(",")[1] || "" });
  r.onerror = () => rej(new Error(`Could not read ${f.name}`));
  r.readAsDataURL(f);
});

function Slot({ n, label, hint, value, onPick, required }: { n: number; label: string; hint: string; value: Pick; onPick: (p: Pick) => void; required?: boolean }) {
  return (
    <label className="block border-2 border-dashed border-line rounded-3xl p-4 cursor-pointer hover:border-iris transition-colors bg-card/70">
      <div className="flex items-center gap-2"><span className="w-6 h-6 rounded-full bg-ink text-canvas grid place-items-center text-xs font-bold">{n}</span><span className="font-semibold">{label}</span><span className="text-xs text-faint">{required ? "needed" : "optional"}</span></div>
      <div className="mt-2 text-sm text-sub">{value ? <b className="text-ink">{value.name}</b> : hint}</div>
      <input type="file" className="hidden" onChange={async (e) => { const f = e.target.files?.[0]; onPick(f ? await readFile(f) : null); }} />
    </label>
  );
}

const download = (name: string, text: string) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" })); a.download = name; a.click(); URL.revokeObjectURL(a.href);
};

export default function Logs() {
  const [events, setEvents] = useState<Pick>(null);
  const [tickets, setTickets] = useState<Pick>(null);
  const [site, setSite] = useState<Pick>(null);
  const [gap, setGap] = useState(300);
  const [readT, setReadT] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [res, setRes] = useState<any>(null);
  const [open, setOpen] = useState(0);

  const run = async (sample: boolean) => {
    setBusy(true); setErr(""); setRes(null);
    try {
      const body: any = { sample, gap, mode: "deterministic", read_tickets: readT };
      if (!sample) Object.assign(body, { events, tickets, site });
      setRes(await api("/agent/triage", { body })); setOpen(0);
    } catch (e: any) { setErr(e.message); }
    setBusy(false);
  };
  const a = res?.alerts?.[open];

  return (
    <div className="space-y-6">
      <Title kicker="Your data" tech="Adapters turn CSV, JSON, syslog or Zeek logs into one event format; work orders are optional but are what lets the Critic clear approved changes." sub="Have logs from a real plant? Upload them with the matching work orders (change tickets) and the agent will go through every alert, say which look like attacks and which look like normal approved work, and show its reasoning. Nothing is changed anywhere, and your files are deleted as soon as the answer is shown.">Check your own logs</Title>
      <Card>
        <div className="grid md:grid-cols-3 gap-3">
          <Slot n={1} required label="Log file" hint="CSV, JSON or syslog export" value={events} onPick={setEvents} />
          <Slot n={2} label="Work orders" hint="Spreadsheet of approved changes (CSV or Excel)" value={tickets} onPick={setTickets} />
          <Slot n={3} label="Plant description" hint="YAML file listing machines and who may do what (an example is used if empty)" value={site} onPick={setSite} />
        </div>
        <details className="mt-4 text-sm"><summary className="cursor-pointer text-sub font-semibold">Advanced options</summary>
          <div className="mt-3 flex flex-wrap gap-x-8 gap-y-3 items-center">
            <label className="flex items-center gap-2 text-sub">Treat alerts within <input type="number" min={1} value={gap} onChange={(e) => setGap(+e.target.value || 300)} className="w-20 border border-line rounded-lg px-2 py-1 bg-transparent text-ink" /> seconds as one incident</label>
            <label className="flex items-center gap-2 text-sub"><input type="checkbox" checked={readT} onChange={(e) => setReadT(e.target.checked)} />Let an AI read work orders written as free text <span className="text-faint">(sends only the ticket sentence, names removed, to OpenAI; the agent's rules still decide)</span></label>
          </div></details>
        <div className="mt-4 flex gap-2 items-center">
          <button className="btn-accent px-6 py-2.5" disabled={busy || !events} onClick={() => run(false)}>{busy ? "Investigating…" : "Check my logs"}</button>
          <button className="btn-soft px-5 py-2.5" disabled={busy} onClick={() => run(true)}>Try a sample</button>
          {err && <span className="text-rose text-sm font-semibold">{err}</span>}
        </div>
      </Card>

      {res && (
        <div>
          <div className="text-sm text-sub mb-3">Read {res.records} log lines and {res.tickets} work order{res.tickets === 1 ? "" : "s"}. Found <b>{res.alerts_total}</b> thing{res.alerts_total === 1 ? "" : "s"} worth a look{res.sample ? " (sample data)" : ""}.
            {res.ticket_reading?.some((r: any) => r.applied && Object.keys(r.applied).length) && " The AI read some free-text work orders."}</div>
          {res.alerts.length === 0 && <Card>Nothing in these logs matched a detection rule, so there is nothing to check.</Card>}
          <div className="grid md:grid-cols-[320px_1fr] gap-5">
            <div className="space-y-2">{res.alerts.map((x: any, i: number) => (
              <button key={x.id} onClick={() => setOpen(i)} className={`card w-full text-left p-4 ${open === i ? "border-iris" : ""}`}>
                <div className="flex items-center justify-between"><Chip tone={x.incident ? "rose" : "mint"}>{x.incident ? "Looks like an attack" : "Looks like normal work"}</Chip><span className="text-xs text-sub">{pct(x.confidence)}</span></div>
                <div className="mt-2 text-sm font-semibold leading-snug">{x.alert.text.slice(0, 110)}</div>
                <div className="text-xs text-faint mt-1">{x.alert.asset} · {x.alert.t.replace("T", " ").slice(0, 19)}</div>
              </button>))}</div>
            {a && (
              <Card>
                <div className="flex flex-wrap items-center gap-3">
                  <Chip tone={a.incident ? "rose" : "mint"}>{a.incident ? "Looks like an attack" : "Looks like normal work"}</Chip>
                  <span className="text-sm text-sub">How sure it is that this is an attack: <b>{pct(a.confidence)}</b></span>
                  <button className="btn-soft px-4 py-1.5 text-sm ml-auto" onClick={() => download(`${a.id}.md`, a.markdown)}>Download report</button>
                </div>
                <p className="mt-4">{a.summary}</p>
                <Assist alert={a} reading={res.ticket_reading} />
                <div className="label mt-5">What it based this on</div>
                <div className="mt-2 divide-y divide-ink/10">{a.evidence.map((e: any) => (
                  <div key={e.id} className="py-2 flex gap-3 text-sm"><span className={`shrink-0 w-6 h-6 rounded-full grid place-items-center text-xs font-bold ${e.weight > 0 ? "bg-rose/15 text-rose" : "bg-mint/15 text-mint"}`}>{e.weight > 0 ? "▲" : "▼"}</span><span>{e.text}</span></div>))}</div>
                <div className="text-xs text-faint mt-1">▲ looks more like an attack · ▼ looks more like normal work</div>
                {a.alternatives.length > 0 && <><div className="label mt-5">Innocent explanations it checked</div><ul className="mt-2 space-y-1 text-sm">{a.alternatives.map((x: any) => <li key={x.id}><Chip tone={x.outcome === "supported" ? "mint" : x.outcome === "rejected" ? "rose" : "amber"}>{x.outcome === "supported" ? "fits" : x.outcome === "rejected" ? "does not fit" : "partly fits"}</Chip><span className="ml-2">{x.name}</span></li>)}</ul></>}
                <div className="label mt-5">Suggested next steps (a person decides)</div>
                <ul className="mt-2 list-disc pl-5 text-sm space-y-1">{a.actions.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
              </Card>)}
          </div>
        </div>)}
    </div>
  );
}
