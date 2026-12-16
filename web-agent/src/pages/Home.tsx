import { Mascot } from "../Figure";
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

export default function Home() {
  const { data: live } = usePoll(() => api("/agent/live/status"), 4000);
  const { data: mode } = usePoll(() => api("/agent/hybrid/mode"), 8000);
  return (
    <div className="space-y-20">
      <section className="grid lg:grid-cols-[1.15fr_.85fr] gap-10 items-center pt-4">
        <div className="animate-rise">
          <div className="pill text-xs mb-6 w-fit"><Dot tone={live?.stats?.running ? "ok" : "idle"} /> {live?.stats?.running ? "Watching the demo plant right now" : "Demo plant ready"}</div>
          <h1 className="display text-5xl md:text-7xl">Attack, or <span className="text-iris">just maintenance?</span></h1>
          <p className="mt-6 text-xl text-sub max-w-[620px] leading-relaxed">Factories raise hundreds of security alerts. Almost all are engineers doing approved work. CyberArena is an assistant that checks the logs <i>and</i> the paperwork, then tells a person which few alerts really matter.</p>
          <p className="tech">Technically: a read-only, three-agent triage engine (Blue, Critic, Forensics) over a transparent evidence model, orchestrated with LangGraph, with an optional AI helper that you can switch off.</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <button className="btn-accent px-7" onClick={() => go("try")}>See it work <Icon name="arrow" size={18} /></button>
            <button className="btn-soft px-6" onClick={() => go("about")}>How it works</button>
            <a className="btn-soft px-6" href="http://localhost:5191/" target="_blank" rel="noreferrer">Visit the Kaveri plant <Icon name="ext" size={16} /></a>
          </div>
          <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-sub">
            <span><b className="text-ink">Read-only:</b> never changes the plant</span>
            <span><b className="text-ink">AI helper:</b> {mode ? (mode.mode === "off" ? "off" : "on") : "…"}</span>
            <span><b className="text-ink">Data:</b> simulated plant + recorded lab runs</span>
          </div>
        </div>
        <div className="relative justify-self-center animate-bob"><div className="absolute inset-0 -z-10 rounded-full bg-iris/20 blur-3xl" /><Mascot size={340} /></div>
      </section>

      <section>
        <div className="label text-iris mb-2">Where to go</div>
        <h2 className="display text-3xl md:text-4xl mb-8">Six rooms, one story</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {PATHS.map((p, i) => (
            <button key={p.k} onClick={() => go(p.k)} style={{ animationDelay: `${i * 60}ms` }}
              className="card p-6 text-left hover:border-iris hover:-translate-y-0.5 transition-all duration-200 animate-rise cursor-pointer group">
              <span className="w-11 h-11 rounded-2xl bg-iris/15 text-iris grid place-items-center"><Icon name={p.icon} /></span>
              <div className="font-display font-semibold text-xl mt-4 flex items-center gap-2">{p.t}<Icon name="arrow" size={16} className="opacity-0 group-hover:opacity-100 transition-opacity text-iris" /></div>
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
            <div key={t} className="relative">
              <div className="flex items-center gap-3"><span className="w-9 h-9 rounded-full bg-iris text-onbrand grid place-items-center font-semibold">{i + 1}</span>{i < 3 && <span className="hidden md:block flex-1 h-px bg-line2" />}</div>
              <div className="font-display font-semibold text-lg mt-3">{t}</div>
              <p className="text-sub text-[15px] mt-1">{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="card p-8 md:p-10 grid md:grid-cols-[1fr_auto] gap-6 items-center">
        <div>
          <div className="label text-iris mb-2">Honest about its limits</div>
          <h2 className="display text-2xl md:text-3xl">A strong prototype, not a finished product</h2>
          <p className="text-sub mt-3 max-w-[720px]">It has been tested on a simulated factory and on recordings from lab systems, not on a live plant. The Proof page shows its mistakes as well as its successes.</p>
          <p className="tech">Technically: clean held-out results are consistency checks against our own written policy, not accuracy on unseen real attacks; a blind set and a plant pilot are still open.</p>
        </div>
        <button className="btn-dark px-7" onClick={() => go("proof")}>Read the proof</button>
      </section>
    </div>
  );
}
