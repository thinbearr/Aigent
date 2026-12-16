import { useState } from "react";
import { Band, Marquee } from "../Band";
import { Confusion, CountUp, GroupedBars, Legend, SERIES } from "../Charts";
import { Obj } from "../Objects";
import { Mascot } from "../Figure";
import LogRain from "../LogRain";
import { Icon } from "../Icons";
import { usePoll, api, useJson, useAiMode } from "../lib";
import { Dot } from "../ui";

const go = (k: string) => (window.location.hash = `#/${k}`);
const TICKER = ["Read-only: never changes the plant", "Works with your own logs", "Every answer shows its evidence", "AI helper is optional", "Tested on a simulated factory", "Plain words first, technical notes second"];
const STEPS = [
  ["Something looks odd", "A detection rule notices an unusual change and raises an alert. Most alerts are routine work."],
  ["Blue collects clues", "The first agent scores the evidence in the logs."],
  ["The Critic checks the paperwork", "Was there a work order, is this person allowed, did they stay inside the approval?"],
  ["A person reviews", "A short report with every claim tied to evidence. The agent never changes the plant."],
];
const SETS = ["H5", "FZ2", "HD", "MT"];
const SUB: Record<string, string> = { H5: "clean test, 24 cases", FZ2: "clean test, 300 cases", HD: "purpose-built, 8", MT: "free-text orders, 8" };

function Numbers() {
  const dual = useJson<any>("/data/dual.json");
  const [metric, setMetric] = useState<"accuracy" | "fpr">("accuracy");
  const [pick, setPick] = useState("FZ2");
  if (!dual) return <div className="text-sub">Loading the numbers…</div>;
  const keys = ["A", "C", "D", "G-off", "G-hyb", "E"];
  const groups = SETS.filter(s => dual.sets[s]).map(s => ({ label: s, sub: SUB[s], bars: keys.map(k => ({ key: k, value: dual.sets[s].table[k][metric] == null ? null : dual.sets[s].table[k][metric] * 100 })) }));
  const t = dual.sets[pick].table, rule = t.A, crit = t.D;
  return (
    <div className="grid lg:grid-cols-[1.35fr_1fr] gap-8 items-start">
      <div className="card p-6">
        <div className="flex flex-wrap items-center gap-3 mb-1"><h3 className="font-display text-3xl">How the systems compare</h3>
          <div className="ml-auto inline-flex rounded-[10px] border-2 border-ink overflow-hidden" role="group" aria-label="Metric">
            {([["accuracy", "Accuracy"], ["fpr", "False alarms"]] as const).map(([k, l]) => <button key={k} onClick={() => setMetric(k)} aria-pressed={metric === k} className={`px-4 py-2 font-label uppercase tracking-wider text-sm font-bold cursor-pointer ${metric === k ? "bg-ink text-canvas" : "bg-transparent"}`}>{l}</button>)}</div></div>
        <p className="text-sub">{metric === "accuracy" ? "Out of 100 alerts, how many does each system get right? Higher is better." : "Out of 100 harmless alerts, how many does each system wrongly call an attack? Lower is better."}</p>
        <div className="mt-3"><GroupedBars groups={groups} /></div>
        <div className="mt-2"><Legend keys={keys} /></div>
        <p className="tech">Technically: engine v7, seed 1, from results-dual/report.md. H5 and FZ2 are clean tests but are consistency checks against our own written policy, not accuracy on unseen real attacks. MT is 8 cases.</p>
      </div>
      <div className="space-y-6">
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-3"><h3 className="font-display text-2xl">Pick a test set</h3>
            <select value={pick} onChange={e => setPick(e.target.value)} className="ml-auto border-2 border-ink rounded-[10px] px-3 py-2 bg-transparent font-label uppercase tracking-wider text-sm font-bold" aria-label="Test set">{SETS.filter(s => dual.sets[s]).map(s => <option key={s} value={s}>{s}</option>)}</select></div>
          <div className="grid grid-cols-2 gap-4 text-center">
            <div><div className="label">Rule detector false alarms</div><div className="font-display text-6xl" style={{ color: "#B4301F" }}><CountUp key={pick + "a"} to={(rule.fpr ?? 0) * 100} suffix="%" /></div></div>
            <div><div className="label">With the Critic</div><div className="font-display text-6xl" style={{ color: "#2E7D78" }}><CountUp key={pick + "b"} to={(crit.fpr ?? 0) * 100} suffix="%" /></div></div></div>
          <p className="text-sm text-sub mt-3">Share of harmless alerts wrongly called an attack, on {pick} ({SUB[pick]}).</p>
        </div>
        <div className="card p-6"><h3 className="font-display text-2xl mb-3">What the full engine did on {pick}</h3><Confusion tp={crit.tp} fp={crit.fp} tn={crit.tn} fn={crit.fn} /></div>
      </div>
    </div>
  );
}

export default function Home() {
  const { data: live } = usePoll(() => api("/agent/live/status"), 4000);
  const { s: ai } = useAiMode();
  return (
    <div>
      <section className="band" style={{ background: "rgb(var(--band-blush))", color: "rgb(var(--ink))" }}>
        <div className="absolute inset-0 opacity-60 pointer-events-none" aria-hidden="true" style={{ backgroundImage: "linear-gradient(rgb(26 26 24 / .08) 1px, transparent 1px), linear-gradient(90deg, rgb(26 26 24 / .08) 1px, transparent 1px)", backgroundSize: "44px 44px", maskImage: "radial-gradient(ellipse at 70% 45%, #000 20%, transparent 75%)", WebkitMaskImage: "radial-gradient(ellipse at 70% 45%, #000 20%, transparent 75%)" }} />
        <div className="absolute -right-40 top-10 w-[720px] h-[720px] rounded-full pointer-events-none" aria-hidden="true" style={{ background: "radial-gradient(circle, rgb(255 150 90 / .28), transparent 65%)" }} />
        <div className="relative max-w-[1300px] mx-auto px-5 md:px-8 pt-28 pb-14 grid lg:grid-cols-[1.05fr_.95fr] gap-6 items-center">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full font-mono text-[12px] tracking-wide" style={{ background: "rgb(255 255 255 / .65)", border: "1.5px solid rgb(26 26 24 / .3)", color: "rgb(var(--ink))" }}>
              <span className="w-2 h-2 rounded-full animate-pulse" style={{ background: live?.stats?.running ? "#1E9E62" : "#8A857A" }} />{live?.stats?.running ? "MONITORING · OT NETWORK" : "READY · OT ALERT TRIAGE"}</div>
            <h1 className="text-ink text-[15vw] md:text-[7.4vw] xl:text-[7.4rem] leading-[.92] mt-5 animate-rise">Attack, or<br /><span style={{ color: "rgb(var(--signal))" }}>just maintenance?</span></h1>
            <p className="mt-6 text-xl max-w-[600px] leading-relaxed" style={{ color: "rgb(var(--sub))" }}>Industrial plants raise hundreds of security alerts, and most are engineers doing approved work. CyberArena reads the logs <i>and</i> the work orders, then tells a person which few really matter.</p>
            <p className="mono text-[12px] mt-4 max-w-[600px] leading-relaxed" style={{ color: "rgb(var(--faint))" }}>// technically: read-only three-agent triage (Blue · Critic · Forensics) over a weighted-evidence model, orchestrated with LangGraph.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <button className="inline-flex items-center gap-2 h-12 px-7 rounded-xl font-label uppercase tracking-wider font-bold cursor-pointer hover:brightness-110" style={{ background: "rgb(var(--signal))", color: "#FFFFFF" }} onClick={() => go("try")}>See it work <Icon name="arrow" size={18} /></button>
              <button className="inline-flex items-center h-12 px-7 rounded-xl font-label uppercase tracking-wider font-bold cursor-pointer hover:bg-ink/10" style={{ border: "2px solid rgb(26 26 24)", color: "rgb(var(--ink))" }} onClick={() => go("about")}>How it works</button>
            </div>
            <dl className="mt-10 grid grid-cols-3 gap-4 max-w-[560px]">
              {[["0", "changes made to the plant"], ["L0–L4", "Purdue levels understood"], ["ICS", "MITRE ATT&CK mapped"]].map(([n, l]) => (
                <div key={l} className="pl-3" style={{ borderLeft: "2px solid rgb(var(--signal) / .6)" }}><dt className="font-display text-3xl leading-none">{n}</dt><dd className="text-[13px] mt-1" style={{ color: "rgb(var(--sub))" }}>{l}</dd></div>))}
            </dl>
          </div>
          <div className="relative justify-self-center w-full max-w-[560px] aspect-square">
            <svg viewBox="0 0 520 520" className="absolute inset-0 w-full h-full" aria-hidden="true">
              <defs><linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="rgb(214,72,24)" stopOpacity="0" /><stop offset="1" stopColor="rgb(214,72,24)" stopOpacity=".5" /></linearGradient></defs>
              {[70, 130, 190, 250].map(r => <circle key={r} cx="260" cy="260" r={r} fill="none" stroke="rgb(26 26 24)" strokeOpacity=".3" strokeDasharray={r === 250 ? "0" : "3 7"} />)}
              <path d="M260 10V510M10 260H510" stroke="rgb(26 26 24)" strokeOpacity=".22" />
              <g className="sweep"><path d="M260 260 L260 10 A250 250 0 0 1 436 83 Z" fill="url(#sw)" /></g>
              {[[400, 170, "#D93A2B"], [130, 150, "#1E9E62"], [370, 380, "#1E9E62"], [160, 400, "#E0A21A"], [450, 270, "#1E9E62"]].map(([x, y, c], i) => <g key={i}><circle cx={x as number} cy={y as number} r="14" fill={c as string} opacity=".18" className="blip" style={{ animationDelay: `${i * .7}s` }} /><circle cx={x as number} cy={y as number} r="5" fill={c as string} /></g>)}
            </svg>
            <div className="absolute inset-0 grid place-items-center"><Mascot size={250} className="animate-bob" /></div>
            {([["top-[10%] right-[2%]", "#D93A2B", "setpoint=98 · no work order"], ["top-[22%] left-[-2%]", "#1E9E62", "WO-1042 approved ✓"], ["bottom-[16%] right-[4%]", "#1E9E62", "login ok · operator"], ["bottom-[8%] left-[2%]", "#E0A21A", "new IP 203.0.113.7"]] as const).map(([pos, c, txt]) => (
              <div key={txt} className={`absolute ${pos} font-mono text-[12px] px-3 py-1.5 rounded-lg backdrop-blur animate-bob`} style={{ background: "rgb(251 250 247 / .94)", border: `1.5px solid ${c}`, color: "rgb(var(--ink))" }}><span style={{ color: c }}>●</span> {txt}</div>))}
          </div>
        </div>
        <Marquee items={TICKER} />
      </section>

      <section className="py-14" style={{ background: "rgb(var(--band-cream))" }}>
        <div className="max-w-[1000px] mx-auto px-6 text-center">
          <p className="text-xl leading-relaxed">Factories raise hundreds of security alerts, and almost all are engineers doing approved work. CyberArena checks the logs <i>and</i> the work orders, then explains its answer in plain words.</p>
          <p className="tech mx-auto text-left">Technically: a read-only three-agent triage engine (Blue, Critic, Forensics) over a transparent weighted-evidence model, orchestrated with LangGraph, with an AI helper you can switch off.</p>
          <div className="mt-7 flex flex-wrap gap-3 justify-center">
            <button className="btn-accent px-8" onClick={() => go("try")}>See it work <Icon name="arrow" size={18} /></button>
            <button className="btn-soft px-6" onClick={() => go("about")}>How it works</button>
            <a className="btn-soft px-6" href="http://localhost:5191/" target="_blank" rel="noreferrer">Visit the Kaveri plant <Icon name="ext" size={16} /></a></div>
          <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-sm justify-center">
            <span className="inline-flex items-center gap-2"><Dot tone={live?.stats?.running ? "ok" : "idle"} />{live?.stats?.running ? "Watching the demo plant now" : "Demo plant ready"}</span>
            <span><b>Read-only:</b> never changes the plant</span><span><b>AI helper:</b> {ai ? (ai.mode === "off" ? "off" : "on") : "…"}</span></div>
        </div>
      </section>

      <section className="py-16" style={{ background: "rgb(var(--band-rose))" }}>
        <div className="max-w-[1240px] mx-auto px-5 md:px-8">
          <div className="tag-tilt mb-4">The numbers</div>
          <h2 className="text-5xl md:text-7xl text-[#F8F3EE] mb-8">Does it actually work?</h2>
          <Numbers />
        </div>
      </section>

      <Band color="--band-red" light ghost="LIVE" tag="Live monitoring" title="It watches by itself" obj="bell" to="live"
        text="The agent reads the plant's logs all day, stays quiet while things are normal, and messages the owner only when something matters."
        tech="trigger rules, a settle window, one investigation per burst, then a signed webhook to n8n." />
      <Band color="--band-mustard" ghost="TRY" tag="See it work" title="Make something happen" obj="shield" to="try" flip
        text="Pick an event on the factory floor, press play, and watch the agent decide: attack or normal work?"
        tech="18 scripted scenarios on the simulated Kaveri plant, built-in or real OpenPLC controller." />
      <Band color="--band-teal" light ghost="LOGS" tag="Your logs" title="Bring your own files" obj="ticket" to="logs"
        text="Upload your own logs and work orders and get a plain-English answer for every alert."
        tech="CSV, JSON, syslog and Zeek adapters normalise events; tickets are optional." />
      <Band color="--band-plum" light ghost="TWIN" tag="Digital twin" title="Replay every scenario" obj="tank" to="twin" flip
        text="A replica of the plant's network. Pick a scenario and see what each system decided."
        tech="32 scenario families; verdicts recomputed with the current engine at start-up." />
      <Band color="--band-blue" light ghost="PROOF" tag="Proof" title="Right, and wrong" obj="gauge" to="proof"
        text="How often it is right, how often it is wrong, and how it compares with simpler tools."
        tech="held-out sets frozen by hash, Wilson intervals, exact McNemar tests, dual-mode benchmark." />

      <section className="py-16" style={{ background: "rgb(var(--ink))", color: "rgb(var(--bg))" }}>
        <div className="max-w-[1240px] mx-auto px-5 md:px-8">
          <div className="tag-tilt mb-4">Play with it</div>
          <h2 className="text-5xl md:text-7xl">The agent is always on watch</h2>
          <p className="max-w-[680px] text-lg mt-3 opacity-90">Log lines fall like rain. Drag the agent sideways to catch the suspicious ones, and leave the normal ones alone. That is exactly the job, just much slower than the real thing.</p>
          <p className="mono text-[12px] mt-3 opacity-70 max-w-[680px]">Technically: a toy model of triage. The real engine does not guess from a word; it scores evidence (who, what, when, which work order) and the Critic checks authorisation and scope.</p>
          <div className="mt-8 game-dark"><LogRain /></div>
        </div>
      </section>

      <section className="py-16" style={{ background: "rgb(var(--band-cream))" }}>
        <div className="max-w-[1240px] mx-auto px-5 md:px-8">
          <h2 className="text-4xl md:text-6xl mb-8">The idea in four steps</h2>
          <div className="grid md:grid-cols-4 gap-5">
            {STEPS.map(([t, d], i) => (<div key={t} className="card p-5"><span className="w-11 h-11 rounded-full bg-ink text-canvas grid place-items-center font-display text-xl">{i + 1}</span>
              <div className="font-display text-2xl mt-3 leading-tight">{t}</div><p className="text-sub mt-2">{d}</p></div>))}
          </div>
          <div className="mt-10 card p-8 grid md:grid-cols-[1fr_auto] gap-6 items-center" style={{ background: "rgb(var(--yellow))" }}>
            <div><div className="label !text-[#1C1B1B]">Honest about its limits</div><h3 className="font-display text-3xl md:text-4xl mt-1 text-[#1C1B1B]">A strong prototype, not a finished product</h3>
              <p className="mt-3 max-w-[720px] text-[#1C1B1B]">It has been tested on a simulated factory and on recordings from lab systems, not on a live plant. The Proof page shows its mistakes as well as its successes.</p>
              <p className="mono text-[12px] mt-3 text-[#1C1B1B] opacity-80 max-w-[720px]">Technically: clean held-out results are consistency checks against our own written policy; a blind set and a plant pilot are still open.</p></div>
            <button className="btn bg-[#1C1B1B] text-[#F4F1EA] px-7 hover:opacity-90" onClick={() => go("proof")}>Read the proof</button></div>
        </div>
      </section>
    </div>
  );
}
