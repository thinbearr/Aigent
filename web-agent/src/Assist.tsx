import { useState } from "react";
import { api } from "./lib";

const PARAM = { temp_sp: "temperature target", conveyor_sp: "line speed", pump_speed_sp: "feed pump speed", HEATER_GAIN: "heater gain" } as Record<string, string>;
const SUGGEST = ["Why did you decide that?", "Could this be a false alarm?", "What should I check first?"];

/** Plain-English summary, "a person should look" flag, what the AI read from a work order, and a grounded "ask why" box. None of it can change the verdict. */
export function Assist({ alert, reading }: { alert: any; reading?: any[] }) {
  const [q, setQ] = useState("");
  const [res, setRes] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [note, setNote] = useState<any>(null);

  const ask = async (question: string) => {
    setBusy(true); setErr(""); setRes(null);
    try { setRes(await api("/agent/explain", { body: { alert, question } })); } catch (e: any) { setErr(e.message); }
    setBusy(false);
  };
  const suggest = async () => {
    setBusy(true); setErr("");
    try { const r = await api("/agent/explain", { body: { alert, question: "" } }); setNote(r.review || null); if (!r.review?.note) setErr("The AI is not available (it needs an OpenAI key), so only the reasons above can be shown."); } catch (e: any) { setErr(e.message); }
    setBusy(false);
  };
  const rv = note || alert.review;
  const read = (reading || []).filter((r) => r.applied && Object.keys(r.applied).length);
  const evText = (id: string) => (alert.evidence || []).find((e: any) => e.id === id)?.text;

  return (
    <div className="mt-5 space-y-3">
      {alert.plain && (
        <div className="rounded-3xl bg-white/70 border border-ink/10 p-4">
          <div className="label">In plain English</div>
          <p className="mt-1 leading-relaxed">{alert.plain}</p>
        </div>)}

      {rv?.advised && (
        <div className="rounded-3xl bg-amber/15 border border-amber/30 p-4 text-sm">
          <div className="font-semibold">A person should look at this</div>
          <ul className="list-disc pl-5 mt-1 space-y-0.5">{rv.plain.map((t: string, i: number) => <li key={i}>{t}</li>)}</ul>
          {rv.note && <div className="mt-2"><b>Check first:</b> {rv.note}{rv.check_first?.length ? <ul className="list-disc pl-5 mt-1">{rv.check_first.map((t: string, i: number) => <li key={i}>{t}</li>)}</ul> : null}</div>}
          {!rv.note && <button className="mt-2 text-iris font-semibold hover:underline disabled:opacity-40" disabled={busy} onClick={suggest}>Suggest what to check first (uses AI)</button>}
          <div className="text-xs text-faint mt-1">This flag never changes the agent's decision. It only asks for a human look.</div>
        </div>)}

      {read.length > 0 && (
        <div className="rounded-3xl bg-iris/10 border border-iris/20 p-4 text-sm">
          <div className="font-semibold">The AI read the work order</div>
          <ul className="mt-1 space-y-1">{read.map((r: any, i: number) => (
            <li key={i}>“{r.text}” → {Object.entries(r.applied).map(([k, v]) => `${PARAM[k] || k} up to ${v}`).join(", ")}</li>))}</ul>
          <div className="text-xs text-faint mt-1">The AI only turned the sentence into a limit. The agent's rules did the checking.</div>
        </div>)}

      <div className="rounded-3xl border border-ink/10 p-4">
        <div className="label">Ask why</div>
        <div className="flex flex-wrap gap-2 mt-2">{SUGGEST.map((s) => <button key={s} className="pill text-xs" disabled={busy} onClick={() => { setQ(s); ask(s); }}>{s}</button>)}</div>
        <div className="flex gap-2 mt-2">
          <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && q.trim() && ask(q)} placeholder="Ask in your own words…"
            className="flex-1 border border-ink/15 rounded-full px-4 py-2 bg-white/70 text-sm" />
          <button className="btn-dark px-5 py-2 text-sm" disabled={busy || !q.trim()} onClick={() => ask(q)}>{busy ? "Thinking…" : "Ask"}</button>
        </div>
        {err && <div className="text-xs text-rose mt-2">{err}</div>}
        {res && (res.answer ? (
          <div className="mt-3 text-sm"><p className="leading-relaxed">{res.answer}</p>
            {res.cited?.length > 0 && <div className="text-xs text-faint mt-1">Based on: {res.cited.map((id: string) => `${id} (${(evText(id) || "").slice(0, 70)})`).join(" · ")}</div>}
            <div className="text-xs text-faint mt-1">Answered by an AI from this report only. It cannot change the decision.</div></div>
        ) : <div className="mt-3 text-sm text-sub">The AI is not available right now{res.skipped === "llm_unavailable" ? " (it needs an OpenAI key)" : ""}. The plain-English summary above is the offline explanation.</div>)}
      </div>
    </div>
  );
}
