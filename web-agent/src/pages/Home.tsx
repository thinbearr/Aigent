import { useState } from "react";
import { Band, Marquee } from "../Band";
import { Confusion, CountUp, GroupedBars, Legend, SERIES } from "../Charts";
import { Obj } from "../Objects";
import { Mascot } from "../Figure";
import LogRain from "../LogRain";
import { Icon } from "../Icons";
import { usePoll, api, useJson } from "../lib";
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
  const { data: mode } = usePoll(() => api("/agent/hybrid/mode"), 8000);
  return (
    <div>
      <section className="band" style={{ background: "rgb(var(--band-blush))" }}>
        <div className="max-w-[1240px] mx-auto px-4 md:px-8 pt-12 pb-6 text-center">
          <h1 className="text-[#1C1B1B] text-[15vw] md:text-[10.5vw] xl:text-[9.6rem] leading-[.9] animate-rise">Attack, or<br />just maintenance?</h1>
        </div>
        <div className="relative flex justify-center -mb-1">
          <div className="absolute inset-x-0 top-10 bottom-0 flex items-end justify-between px-[6%] opacity-95 pointer-events-none hidden md:flex" aria-hidden="true">
            <Obj name="ticket" size={190} tilt={-10} float /><Obj name="lock" size={170} tilt={8} float className="self-center" /></div>
          <Mascot size={360} className="relative animate-bob" />
          <div className="absolute right-[7%] bottom-6 hidden md:block" aria-hidden="true"><Obj name="shield" size={170} tilt={10} float /></div>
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
            <span><b>Read-only:</b> never changes the plant</span><span><b>AI helper:</b> {mode ? (mode.mode === "off" ? "off" : "on") : "…"}</span></div>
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
