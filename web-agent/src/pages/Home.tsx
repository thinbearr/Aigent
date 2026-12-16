import LogRain from "../LogRain";
import { Icon } from "../Icons";
import { usePoll, api } from "../lib";
import { Dot } from "../ui";

const go = (k: string) => (window.location.hash = `#/${k}`);

const PATHS: { k: string; icon: string; t: string; plain: string; tech: string }[] = [
  { k: "try", icon: "play", t: "See it work", plain: "Pick something that happens in a factory, press a button, and watch the agent decide: attack or normal work?", tech: "18 scripted scenarios on the simulated Kaveri plant; the verdict comes from a weighted-evidence model, not a chatbot." },
  { k: "live", icon: "pulse", t: "Live monitoring", plain: "The agent watches the plant's logs by itself and messages the owner only when something matters.", tech: "Trigger rules, a settle window, an investigation per burst, and a signed webhook to n8n." },
  { k: "logs", icon: "file", t: "Check your logs", plain: "Upload your own log and work-order files and get a plain-English answer for each alert.", tech: "CSV, JSON, syslog and Zeek adapters normalise events; tickets are optional." },
  { k: "twin", icon: "cube", t: "Digital twin", plain: "A replica of the plant's network where you can replay every test scenario and see what each system said.", tech: "Scenario verdicts are recomputed with the current engine each time the demo starts." },
  { k: "proof", icon: "shield", t: "Proof", plain: "How often it is right, how often it is wrong, and how it compares with simpler tools.", tech: "Held-out sets frozen by hash, Wilson intervals, exact McNemar tests, dual-mode benchmark." },
  { k: "results", icon: "chart", t: "All results", plain: "Every table in one place, labelled by how trustworthy each number is.", tech: "Generated from the run folders; clean (held-out) versus post-hoc sets are marked." },
];

const STEPS = [
  ["Something looks odd", "A detection rule notices an unusual change and raises an alert. Most alerts are routine work."],
  ["Blue collects clues", "The first agent scores the evidence in the logs."],
  ["The Critic checks the paperwork", "Was there a work order, is this person allowed, did they stay inside the approval?"],
  ["A person reviews", "A short report with every claim tied to evidence. The agent never changes the plant."],
];

/** A scalloped "cloud" card in the lab's yellow: a rounded rectangle with circles along its edge, drawn once and scaled. */
function Blob({ children }: { children: React.ReactNode }) {
  const W = 1000, H = 330, r = 34, circles: [number, number][] = [];
  for (let x = r + 20; x < W - r; x += r * 1.35) { circles.push([x, 40], [x, H - 40]); }
  for (let y = 40 + r; y < H - 40; y += r * 1.35) { circles.push([20 + r * 0.2, y], [W - 20 - r * 0.2, y]); }
  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto block" aria-hidden="true" preserveAspectRatio="none">
        <g fill="rgb(var(--yellow))"><rect x="30" y="40" width={W - 60} height={H - 80} rx="60" />{circles.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={r + 8} />)}</g>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6" style={{ color: "#11110F" }}>{children}</div>
    </div>
  );
}

export default function Home() {
  const { data: live } = usePoll(() => api("/agent/live/status"), 4000);
  const { data: mode } = usePoll(() => api("/agent/hybrid/mode"), 8000);
  return (
    <div className="space-y-24 -mt-6">
      <section className="pt-2">
        <h1 className="font-display font-bold text-ink leading-[0.9] tracking-[-0.02em] text-[15.5vw] md:text-[13.4vw] xl:text-[11.2rem] text-center whitespace-nowrap overflow-hidden animate-rise">CyberArena</h1>
        <div className="mt-10 max-w-[1100px] mx-auto"><Blob>
          <div className="font-display font-bold text-[8.5vw] md:text-[5.6rem] leading-none">Attack, or normal?</div>
          <div className="font-display font-medium text-[2.6vw] md:text-[1.15rem] mt-3 max-w-[780px]">An assistant that reads the logs and the paperwork, then tells a person which few alerts really matter.</div>
        </Blob></div>
        <p className="mt-8 text-center text-lg text-sub max-w-[720px] mx-auto leading-relaxed">Factories raise hundreds of security alerts, and almost all are engineers doing approved work. CyberArena checks the logs <i>and</i> the work orders, then explains its answer in plain words.</p>
        <p className="tech mx-auto text-left">Technically: a read-only three-agent triage engine (Blue, Critic, Forensics) over a transparent weighted-evidence model, orchestrated with LangGraph, with an AI helper you can switch off.</p>
        <div className="mt-8 flex flex-wrap gap-3 justify-center">
          <button className="btn-accent px-8" onClick={() => go("try")}>See it work <Icon name="arrow" size={18} /></button>
          <button className="btn-soft px-6" onClick={() => go("about")}>How it works</button>
          <a className="btn-soft px-6" href="http://localhost:5191/" target="_blank" rel="noreferrer">Visit the Kaveri plant <Icon name="ext" size={16} /></a>
        </div>
        <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-sm text-sub justify-center">
          <span className="inline-flex items-center gap-2"><Dot tone={live?.stats?.running ? "ok" : "idle"} />{live?.stats?.running ? "Watching the demo plant now" : "Demo plant ready"}</span>
          <span><b className="text-ink">Read-only:</b> never changes the plant</span>
          <span><b className="text-ink">AI helper:</b> {mode ? (mode.mode === "off" ? "off" : "on") : "…"}</span>
        </div>
      </section>

      <section>
        <div className="label text-iris mb-2">Play with it</div>
        <h2 className="display text-3xl md:text-5xl mb-3">The agent is always on watch</h2>
        <p className="text-sub max-w-[680px] text-lg">Log lines fall like rain. Drag the agent sideways to catch the suspicious ones, and leave the normal ones alone. That is exactly the job, just much slower than the real thing.</p>
        <p className="tech">Technically: a toy model of triage. The real engine does not guess from a word; it scores evidence (who, what, when, which work order) and the Critic checks authorisation and scope.</p>
        <div className="mt-6"><LogRain /></div>
      </section>

      <section>
        <div className="label text-iris mb-2">Where to go</div>
        <h2 className="display text-3xl md:text-5xl mb-8">Six rooms, one story</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {PATHS.map((p, i) => (
            <button key={p.k} onClick={() => go(p.k)} style={{ animationDelay: `${i * 60}ms` }}
              className="card p-6 text-left hover:border-iris hover:-translate-y-0.5 transition-all duration-200 animate-rise cursor-pointer group">
              <span className="w-11 h-11 rounded-2xl bg-iris text-onbrand grid place-items-center"><Icon name={p.icon} /></span>
              <div className="font-display font-semibold text-2xl mt-4 flex items-center gap-2">{p.t}<Icon name="arrow" size={16} className="opacity-0 group-hover:opacity-100 transition-opacity text-iris" /></div>
              <p className="text-sub mt-1.5 text-[15px] leading-relaxed">{p.plain}</p>
              <p className="tech !mt-3">{p.tech}</p>
            </button>
          ))}
        </div>
      </section>

      <section>
        <div className="label text-iris mb-2">The idea in four steps</div>
        <div className="grid md:grid-cols-4 gap-4 mt-4">
          {STEPS.map(([t, d], i) => (
            <div key={t}>
              <div className="flex items-center gap-3"><span className="w-10 h-10 rounded-full bg-iris text-onbrand grid place-items-center font-display font-bold text-lg">{i + 1}</span>{i < 3 && <span className="hidden md:block flex-1 h-px bg-line2" />}</div>
              <div className="font-display font-semibold text-xl mt-3">{t}</div>
              <p className="text-sub text-[15px] mt-1">{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-[2.5rem] p-8 md:p-10 grid md:grid-cols-[1fr_auto] gap-6 items-center" style={{ background: "rgb(var(--yellow))", color: "#11110F" }}>
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.14em] opacity-70 mb-2">Honest about its limits</div>
          <h2 className="font-display font-bold text-2xl md:text-4xl leading-tight">A strong prototype, not a finished product</h2>
          <p className="mt-3 max-w-[720px] opacity-80">It has been tested on a simulated factory and on recordings from lab systems, not on a live plant. The Proof page shows its mistakes as well as its successes.</p>
          <p className="mono text-[12px] mt-3 opacity-70 max-w-[720px]">Technically: clean held-out results are consistency checks against our own written policy, not accuracy on unseen real attacks; a blind set and a plant pilot are still open.</p>
        </div>
        <button className="btn bg-[#11110F] text-[#F4F1EA] px-7 hover:opacity-90" onClick={() => go("proof")}>Read the proof</button>
      </section>
    </div>
  );
}
