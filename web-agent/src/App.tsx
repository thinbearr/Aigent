import { useEffect, useRef, useState } from "react";
import { agent, useLive } from "./api";
import { Avatar, Dial, Chip, Weight, AGENTS } from "./components";

type Phase = "idle" | "red" | "redDone" | "thinking" | "done";
type View = "app" | "about" | "threats" | "history";

const isHttp = (x: any) => x?.target_kind === "http" || x?.kind === "http";
const SEV_DOT: Record<string, string> = { critical: "#D8381C", high: "#E07A1C", medium: "#C2922B", low: "#8A756C" };
const RES_TONE: Record<string, string> = { success: "#D8381C", blocked: "#2E8B57", failed: "#A2897F", error: "#E07A1C" };
const TACTIC_LABEL: Record<string, string> = {
  recon: "Recon", "initial-access": "Initial access", execution: "Execution", persistence: "Persistence",
  "privilege-escalation": "Priv-esc", "credential-access": "Cred access", discovery: "Discovery",
  "lateral-movement": "Lateral", collection: "Collection", "command-and-control": "C2",
  evasion: "Evasion", "inhibit-response": "Inhibit resp", "impair-process": "Impair proc", impact: "Impact",
  misconfig: "Misconfig", "access-control": "Access ctrl", injection: "Injection", transport: "Transport",
  "info-disclosure": "Info leak", auth: "Auth",
};

/* ───────────────────────── two26 signature bits ───────────────────────── */
function Arrow({ cls = "" }: { cls?: string }) {
  return <span className={`inline-grid place-items-center w-6 h-6 rounded-full bg-white/90 text-ink shrink-0 ${cls}`}>↗</span>;
}
function Squiggle({ style, color = "#E8551F" }: { style: any; color?: string }) {
  return (
    <svg className="squiggle" style={style} width="200" height="120" viewBox="0 0 200 120" fill="none">
      <path d="M10 60 C 10 10, 70 10, 70 60 S 130 110, 130 60 S 190 10, 190 60" stroke={color} strokeWidth="7" strokeLinecap="round" opacity="0.6" />
    </svg>
  );
}
function Float({ children, tone = "dark", style, rot = 0 }: any) {
  return (
    <span className={`absolute animate-bob z-10 ${tone === "dark" ? "pill-dark" : "pill-accent"} shadow-lift`}
      style={{ ...style, ["--rot" as any]: `${rot}deg`, transform: `rotate(${rot}deg)` }}>{children}</span>
  );
}
function Marquee({ items, tone = "accent" }: { items: string[]; tone?: "accent" | "ink" }) {
  const row = [...items, ...items];
  return (
    <div className={`marquee-mask py-3 ${tone === "accent" ? "bg-iris text-white" : "bg-ink text-canvas"}`}>
      <div className="marquee-track">
        {row.map((t, i) => (
          <span key={i} className="display text-2xl md:text-3xl px-6 flex items-center gap-6">
            {t} <span className="opacity-60">✶</span>
          </span>
        ))}
      </div>
    </div>
  );
}
function SectionLabel({ children }: any) {
  return <div className="flex justify-center"><span className="pill-dark text-xs">{children}</span></div>;
}

export default function App() {
  const plant = useLive<any>(() => agent.plant(), 4000);
  const [connected, setConnected] = useState(false);
  const [view, setView] = useState<View>("app");
  const [critic, setCritic] = useState(true);
  const [redMode, setRedMode] = useState<"sweep" | "adaptive" | "passive">("sweep");
  const [phase, setPhase] = useState<Phase>("idle");
  const [result, setResult] = useState<any | null>(null);
  const [red, setRed] = useState<any | null>(null);
  const [redCursor, setRedCursor] = useState(0);
  const [alertIdx, setAlertIdx] = useState(0);
  const [cursor, setCursor] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const timer = useRef<any>(null);

  const primary = result?.alerts?.[alertIdx];
  const steps = primary?.steps || [];

  const runRed = async () => {
    setErr(null); setRed(null); setResult(null); setPhase("red"); setRedCursor(0);
    try {
      const r = await agent.redteam(redMode);
      setRed(r);
      const per = r.attempts.length > 25 ? 50 : 200;
      let i = 0;
      timer.current = setInterval(() => {
        i += 1; setRedCursor(i);
        if (i >= r.attempts.length) { clearInterval(timer.current); setTimeout(() => setPhase("redDone"), 450); }
      }, per);
    } catch (e: any) { setErr(e.message); setPhase("idle"); }
  };

  const investigate = async () => {
    setErr(null); setResult(null); setPhase("thinking"); setCursor(0); setAlertIdx(0);
    try {
      const r = await agent.investigate(critic);
      if (!r.alerts?.length) { setResult(r); setPhase("done"); return; }
      setResult(r);
      saveHistory(r, red);
      const total = r.alerts[0].steps.length;
      const per = total > 50 ? 45 : total > 25 ? 80 : 130;
      let i = 0;
      timer.current = setInterval(() => {
        i += 1; setCursor(i);
        if (i >= total) { clearInterval(timer.current); setTimeout(() => setPhase("done"), 400); }
      }, per);
    } catch (e: any) { setErr(e.message); setPhase("idle"); }
  };
  const skip = () => { clearInterval(timer.current); setCursor(steps.length); setPhase("done"); };
  useEffect(() => () => clearInterval(timer.current), []);
  useEffect(() => { if (phase === "done") window.scrollTo({ top: 0, behavior: "smooth" }); }, [phase]);
  useEffect(() => { window.scrollTo({ top: 0 }); }, [view, connected]);

  const disconnect = async () => {
    try { await agent.disconnect(); } catch {}
    clearInterval(timer.current);
    setConnected(false); setPhase("idle"); setRed(null); setResult(null); setView("app"); plant.reload();
  };
  const goView = (v: View) => { setView(v); };

  return (
    <div className="min-h-screen relative overflow-hidden">
      <Intro />
      <Header plant={plant.data} connected={connected} view={view} setView={goView} onDisconnect={disconnect} />
      <main className="relative z-10">
        {view === "about" ? <About onBack={() => goView("app")} />
          : view === "threats" ? <Threats onBack={() => goView("app")} />
          : view === "history" ? <History onBack={() => goView("app")} />
          : !connected ? <Landing onConnected={() => { setConnected(true); plant.reload(); }} setView={goView} />
          : (
            <div className="max-w-[1180px] mx-auto px-5 pb-28">
              {phase === "idle" && <Intake plant={plant.data} critic={critic} setCritic={setCritic} onRed={runRed} onGo={investigate} err={err} redMode={redMode} setRedMode={setRedMode} />}
              {phase === "red" && <RedRunning red={red} cursor={redCursor} mode={redMode} />}
              {phase === "redDone" && red && <RedReport red={red} onInvestigate={investigate} onAgain={() => setPhase("idle")} />}
              {phase === "thinking" && <Thinking steps={steps} cursor={cursor} onSkip={skip} critic={critic} />}
              {phase === "done" && result && (
                result.alerts?.length
                  ? <Report r={result} idx={alertIdx} setIdx={setAlertIdx} onAgain={() => setPhase("idle")} critic={critic} red={red} />
                  : <Clean r={result} onAgain={() => setPhase("idle")} />
              )}
            </div>
          )}
      </main>
      <Footer />
    </div>
  );
}

/* ───────────────────────── history (localStorage) ───────────────────────── */
function saveHistory(inv: any, red: any) {
  try {
    const a = inv.alerts?.[0]; if (!a) return;
    const rec = {
      when: Date.now(), target: a.asset, kind: inv.target_kind || "plant",
      incident: inv.incident, confidence: a.confidence, found: (inv.flaws || []).length,
      risk: inv.risk || null, mode: red?.mode || "sweep",
    };
    const all = JSON.parse(localStorage.getItem("ca_history") || "[]");
    all.unshift(rec);
    localStorage.setItem("ca_history", JSON.stringify(all.slice(0, 40)));
  } catch {}
}

/* ───────────────────────── header / footer ───────────────────────── */
function Header({ plant, connected, view, setView, onDisconnect }: any) {
  const ok = connected && plant?.connected;
  const nav: [View, string][] = [["threats", "Threats"], ["history", "History"], ["about", "About"]];
  return (
    <header className="sticky top-0 z-30 bg-canvas/80 backdrop-blur-md border-b border-ink/10">
      <div className="max-w-[1180px] mx-auto px-5 h-16 flex items-center gap-3">
        <button className="flex items-center gap-2.5" onClick={() => setView("app")}>
          <span className="w-9 h-9 rounded-full bg-iris text-white grid place-items-center font-display font-bold">◆</span>
          <span className="display text-xl tracking-tight">CYBER<span className="text-iris">ARENA</span></span>
        </button>
        <nav className="ml-auto flex items-center gap-1.5">
          {nav.map(([v, l]) => (
            <button key={v} onClick={() => setView(v)}
              className={`hidden sm:inline-flex px-3.5 h-9 rounded-full text-sm font-semibold transition-colors ${view === v ? "bg-ink text-canvas" : "text-sub hover:text-ink"}`}>{l}</button>
          ))}
          {connected ? (
            <span className="pill-accent"><span className="w-2 h-2 rounded-full bg-white" />{ok ? (isHttp(plant) ? "Backend linked" : "Plant linked") : "Linking…"}</span>
          ) : (
            <span className="pill text-sub"><span className="w-2 h-2 rounded-full bg-faint" /> Not connected</span>
          )}
          {connected && <button onClick={onDisconnect} className="label hover:text-iris px-2">Disconnect</button>}
        </nav>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="relative z-10 border-t border-ink/10 mt-10">
      <Marquee tone="ink" items={["PROBE ANY BACKEND", "RED BREAKS IN", "BLUE FINDS OUT", "FIX IT FAST", "29 THREAT CHECKS"]} />
      <div className="max-w-[1180px] mx-auto px-5 py-8 flex flex-wrap items-center gap-3 text-sm text-sub">
        <span className="display text-lg text-ink">CYBER<span className="text-iris">ARENA</span></span>
        <span className="text-faint">· autonomous security investigation · an academic project, RVCE</span>
        <span className="ml-auto label">read-only · scope-locked · you own the target</span>
      </div>
    </footer>
  );
}

function Intro() {
  const [hide, setHide] = useState(false);
  useEffect(() => { const t = setTimeout(() => setHide(true), 1400); return () => clearTimeout(t); }, []);
  if (hide) return null;
  return <div className="intro"><span className="display text-6xl md:text-8xl">CYBERARENA</span></div>;
}

/* ───────────────────────── landing ───────────────────────── */
function Landing({ onConnected, setView }: any) {
  const [url, setUrl] = useState("http://localhost:8000");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const connect = async () => {
    setBusy(true); setErr("");
    try {
      const r = await agent.connect(url);
      if (r.connected) onConnected(r);
      else setErr(r.error || "could not reach that backend");
    } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };
  return (
    <div className="animate-rise">
      {/* hero */}
      <section className="relative max-w-[1180px] mx-auto px-5 pt-14 md:pt-20 pb-10 text-center">
        <Squiggle style={{ top: 40, left: -40 }} />
        <Squiggle style={{ top: 120, right: -50, transform: "rotate(40deg)" }} />
        <div className="relative inline-block">
          <h1 className="display text-[15vw] md:text-[9rem] leading-[0.82] tracking-tight">
            <span className="block">PROBE</span>
            <span className="block text-iris">ANY<span className="fade-ink"> BACK</span>END</span>
          </h1>
          <Float style={{ top: "6%", right: "6%" }} rot={8}>Scope-locked</Float>
          <Float tone="accent" style={{ top: "40%", left: "-4%" }} rot={-6}>Read-only</Float>
          <Float style={{ bottom: "4%", right: "18%" }} rot={-5}>29 checks</Float>
        </div>
        <p className="text-lg md:text-xl text-sub max-w-2xl mx-auto mt-7 leading-relaxed">
          Paste a link to a backend <b className="text-ink">you own</b> — a REST API, a web app, or the built-in ICS plant.
          A Red agent hunts for weaknesses; <b className="text-ink">Blue, Critic & Forensics</b> confirm what's real and how to fix it.
        </p>
      </section>

      <Marquee items={["RED BREAKS IN", "BLUE FINDS OUT", "NO FUNNY BUSINESS", "FIND IT BEFORE THEY DO"]} />

      {/* connect */}
      <section className="max-w-xl mx-auto px-5 mt-12">
        <div className="card p-6 md:p-7 relative">
          <span className="absolute -top-3 left-6 pill-dark text-xs">start here</span>
          <div className="display text-2xl mt-1">Connect a backend</div>
          <p className="text-sm text-sub mt-2 leading-relaxed">
            Only test systems you own or are authorised to test. The scan is scope-locked to that one host and read-only — no writes or deletes.
          </p>
          <div className="flex flex-col sm:flex-row gap-2 mt-4">
            <input value={url} onChange={e => setUrl(e.target.value)} onKeyDown={e => e.key === "Enter" && connect()}
              placeholder="https://api.myproject.com"
              className="flex-1 h-12 px-4 rounded-full bg-cream border border-ink/15 text-ink placeholder:text-faint mono text-sm focus:outline-none focus:border-iris transition" />
            <button className="btn-dark px-5 h-12 text-base shrink-0" disabled={busy || !url.trim()} onClick={connect}>
              {busy ? "Connecting…" : "Connect"} <Arrow />
            </button>
          </div>
          {err && <div className="text-sm text-rose mt-3">⚠ {err}</div>}
          <div className="flex gap-2 mt-4 flex-wrap items-center">
            <span className="label mr-1">presets</span>
            {[["ICS plant", "http://localhost:8000"], ["Local :3000", "http://localhost:3000"], ["Local :8080", "http://localhost:8080"]].map(([l, u]) => (
              <button key={u} onClick={() => setUrl(u)} className="chip bg-ink/[0.06] text-sub hover:text-iris font-semibold">{l}</button>
            ))}
          </div>
        </div>
      </section>

      {/* how it works */}
      <section className="max-w-[1180px] mx-auto px-5 mt-20">
        <SectionLabel>how it works</SectionLabel>
        <div className="grid md:grid-cols-3 gap-4 mt-8">
          {[
            ["01", "Red breaks in", "An autonomous Red agent runs a non-destructive playbook — headers, exposed files, auth gaps, injection canaries — blind to what's actually open.", "#D8381C"],
            ["02", "Blue finds out", "Blue → Critic → Forensics weigh every finding, rule out false positives, and reconstruct the attack, citing the evidence.", "#3A6CA8"],
            ["03", "You fix it", "A plain-English report, an OWASP-mapped risk score, a remediation checklist, and a chatbot that answers in your own words.", "#2E8B57"],
          ].map(([n, t, b, c]) => (
            <div key={n} className="card p-6">
              <div className="flex items-center gap-3">
                <span className="display text-3xl" style={{ color: c }}>{n}</span>
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: c }} />
              </div>
              <div className="display text-2xl mt-4">{t}</div>
              <p className="text-sm text-sub mt-2 leading-relaxed">{b}</p>
            </div>
          ))}
        </div>
      </section>

      {/* coverage teaser */}
      <section className="max-w-[1180px] mx-auto px-5 mt-16">
        <div className="card p-7 md:p-10 relative overflow-hidden">
          <Squiggle style={{ bottom: -30, right: -20, transform: "rotate(20deg)" }} color="#E8551F" />
          <div className="grid md:grid-cols-[1.1fr_1fr] gap-8 items-center relative z-10">
            <div>
              <div className="display text-4xl md:text-5xl leading-[0.95]">
                It checks for <span className="text-iris">29</span> classes of weakness.
              </div>
              <p className="text-sub mt-4 leading-relaxed">From exposed <span className="mono text-ink">.env</span> files and SQL injection to broken access control, weak TLS, leaked secrets and clickjacking — mapped to the OWASP Top 10.</p>
              <button onClick={() => setView("threats")} className="btn-accent px-5 h-11 mt-5">See everything it checks <Arrow /></button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[["4", "critical", "#D8381C"], ["9", "high", "#E07A1C"], ["11", "medium", "#C2922B"], ["5", "low", "#8A756C"]].map(([n, l, c]) => (
                <div key={l} className="rounded-3xl bg-cream border border-line p-4 text-center">
                  <div className="display text-4xl" style={{ color: c }}>{n}</div>
                  <div className="label mt-1">{l}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

/* ───────────────────────── intake ───────────────────────── */
function Intake({ plant, critic, setCritic, onRed, onGo, err, redMode, setRedMode }: any) {
  const http = isHttp(plant);
  const by = plant?.by_source || {};
  const total = plant?.event_count ?? 0;
  const connected = plant?.connected;
  const rec = plant?.recon || {};
  const modes: [string, string][] = http ? [["sweep", "Safe scan"], ["passive", "Passive"]] : [["sweep", "Full sweep"], ["adaptive", "AI-driven"]];
  return (
    <div className="pt-12 animate-rise">
      <div className="text-center max-w-3xl mx-auto relative">
        <Squiggle style={{ top: -10, right: -30 }} />
        <SectionLabel>neither agent is told what's open</SectionLabel>
        <h1 className="display text-6xl md:text-7xl mt-5 leading-[0.85]">Red breaks in.<br /><span className="text-iris">Blue finds out.</span></h1>
        <p className="text-sub mt-5 text-lg max-w-2xl mx-auto leading-relaxed">{http
          ? "The Red agent runs a non-destructive security scan of your backend — only real weaknesses surface. Then Blue → Critic → Forensics confirms which are genuine and how to fix them."
          : "The Red agent probes every exploit against the live factory — only the open flaws let it through. Then Blue → Critic → Forensics investigates the aftermath, blind."}</p>
      </div>

      <div className="grid md:grid-cols-2 gap-4 mt-10 max-w-3xl mx-auto">
        <div className="card p-6 flex flex-col">
          <div className="flex items-center gap-2">
            <span className="w-10 h-10 rounded-full grid place-items-center text-lg bg-rose/12 text-rose">⚔</span>
            <div><div className="display text-lg">Red agent</div><div className="label">{http ? "non-destructive scan" : "autonomous pentest"}</div></div>
          </div>
          <p className="text-sm text-sub mt-3 flex-1">{http
            ? "Fingerprints the backend, then runs a 29-class web-security playbook — exposed files, CORS, auth gaps, injection and traversal canaries, leaked secrets. Scope-locked, read-only."
            : "Carries a ~60-technique MITRE ATT&CK for ICS playbook and is blind to the switchboard — only the open flaws let it through."}</p>
          <div className="flex gap-1 mt-4 p-1 rounded-full bg-cream border border-line">
            {modes.map(([m, l]) => (
              <button key={m} onClick={() => setRedMode(m)} className={`flex-1 h-9 rounded-full text-sm font-semibold transition-colors ${redMode === m ? "bg-rose text-white" : "text-sub hover:text-ink"}`}>{l}</button>
            ))}
          </div>
          <button className="btn px-5 h-12 mt-3 text-base bg-rose text-white hover:bg-[#c23019]" disabled={!connected} onClick={onRed}>
            ⚔ {http ? "Scan the backend" : "Launch attack"}
          </button>
        </div>
        <div className="card p-6 flex flex-col">
          <div className="flex items-center gap-2">
            <span className="w-10 h-10 rounded-full grid place-items-center text-lg bg-sky/12 text-sky">✦</span>
            <div><div className="display text-lg">Blue agent</div><div className="label">defensive investigation</div></div>
          </div>
          <p className="text-sm text-sub mt-3 flex-1">{http
            ? "Weighs each finding, and the Critic rules out false positives — so you get confirmed, prioritised weaknesses with fixes, not raw scanner noise."
            : "Reads the evidence left behind and works out which flaws were breached — without ever seeing the attack plan."}</p>
          <div className="flex items-center gap-3 mt-4">
            <button onClick={() => setCritic(!critic)} className="flex items-center gap-2 shrink-0">
              <span className={`w-11 rounded-full transition-colors relative ${critic ? "bg-iris" : "bg-ink/15"}`} style={{ height: 24 }}>
                <span className={`absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all ${critic ? "left-[22px]" : "left-0.5"}`} /></span>
              <span className="text-sm font-semibold">Critic {critic ? "on" : "off"}</span></button>
            <button className="btn-soft px-5 h-12 text-base ml-auto" disabled={!connected || (http ? false : !total)} onClick={onGo}>✦ Investigate</button>
          </div>
        </div>
      </div>
      {err && <div className="mt-3 text-sm text-rose text-center">⚠ {err}</div>}

      <div className="card p-4 mt-4 max-w-3xl mx-auto flex items-center gap-x-5 gap-y-2 flex-wrap">
        <span className="label">{http ? "target backend" : "target factory"}</span>
        <span className="mono text-xs text-sub">{plant?.target_url || plant?.plant_url}</span>
        {http ? (<>
          <Chip tone={rec.https ? "mint" : "amber"}>{rec.https ? "HTTPS" : "HTTP"}</Chip>
          {rec.server && <span className="text-sm text-faint">{rec.server}</span>}
          <span className="text-sm"><b className="tabular-nums">{rec.endpoints?.length || 0}</b> <span className="text-faint">endpoints</span></span>
          {rec.openapi?.found && <Chip tone="iris">OpenAPI</Chip>}
        </>) : (<>
          <span className="text-sm"><b className="tabular-nums">{total}</b> <span className="text-faint">events</span></span>
          <span className="text-sm"><b className="tabular-nums">{plant?.tickets ?? 0}</b> <span className="text-faint">tickets</span></span>
          <div className="flex flex-wrap gap-1.5 ml-auto">{Object.entries(by).map(([k, n]: any) => <Chip key={k} tone="slate">{k} · {n}</Chip>)}</div>
        </>)}
      </div>
    </div>
  );
}

/* ───────────────────────── attempt line + running ───────────────────────── */
function AttemptLine({ a, live }: { a: any; live?: boolean }) {
  const col = RES_TONE[a.result] || "#A2897F";
  const icon = a.result === "success" ? "✓" : a.result === "blocked" ? "✕" : a.result === "failed" ? "–" : "!";
  return (
    <div className={`flex items-start gap-3 px-3 py-2 rounded-2xl ${live ? "animate-pop" : ""}`} style={{ background: a.result === "success" ? "#D8381C10" : undefined }}>
      <span className="w-6 h-6 rounded-lg grid place-items-center text-xs font-bold shrink-0 mt-0.5" style={{ background: `${col}22`, color: col }}>{icon}</span>
      <span className="label w-24 shrink-0 hidden sm:block mt-1">{TACTIC_LABEL[a.tactic] || a.tactic}</span>
      <div className="flex-1 min-w-0">
        <div className="text-sm flex items-center gap-2"><span className="truncate font-medium">{a.title}</span>
          {a.mitre && <span className="mono text-[10px] text-faint shrink-0">{a.mitre}</span>}
          {a.flaw && <span className="mono text-[10px] shrink-0 font-bold" style={{ color: col }}>{a.flaw}</span>}</div>
        {a.rationale && <div className="text-xs text-faint italic mt-0.5 truncate">“{a.rationale}”</div>}
      </div>
      <span className="text-[11px] font-bold uppercase tracking-wide shrink-0 mt-1" style={{ color: col }}>{a.result}</span>
    </div>
  );
}

function RedRunning({ red, cursor, mode }: any) {
  const shown = (red?.attempts || []).slice(0, cursor);
  const waiting = !red;
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.scrollTo({ top: ref.current.scrollHeight, behavior: "smooth" }); }, [cursor]);
  return (
    <div className="pt-12 animate-rise">
      <div className="flex items-center gap-3 justify-center">
        <div className="relative w-12 h-12">
          <div className="absolute inset-0 rounded-full border-[3px] border-rose/25" />
          <div className="absolute inset-0 rounded-full border-[3px] border-transparent border-t-rose animate-orbit" />
          <div className="absolute inset-0 grid place-items-center text-rose animate-breathe">⚔</div>
        </div>
        <div><div className="display text-xl">{waiting && mode === "adaptive" ? "Red agent reasoning…" : "Red agent probing…"}</div>
          <div className="label">{mode === "adaptive" ? "GPT chooses each move — blind" : "running the playbook — blind to what's open"}</div></div>
      </div>
      <div ref={ref} className="card mt-6 max-w-3xl mx-auto p-2 max-h-[62vh] overflow-auto">
        {shown.map((a: any, i: number) => <AttemptLine key={i} a={a} live={i === shown.length - 1} />)}
      </div>
    </div>
  );
}

function RedReport({ red, onInvestigate, onAgain }: any) {
  const http = isHttp(red);
  const broke = red.breached_flaws?.length > 0;
  const unit = http ? "checks run" : "techniques tried";
  const modeLbl = http ? (red.mode === "passive" ? "passive" : "safe scan") : (red.mode === "adaptive" ? "AI-driven" : "full sweep");
  return (
    <div className="pt-10 animate-rise space-y-5">
      <div className="card p-6">
        <div className="flex items-center gap-2 flex-wrap">
          <Chip tone={broke ? "rose" : "mint"}>{broke ? (http ? "⚔ Weaknesses found" : "⚔ Breach achieved") : (http ? "✓ Backend held" : "✓ Factory held")}</Chip>
          <Chip tone="slate">{modeLbl}</Chip>
          {http && red.risk && <RiskBadge risk={red.risk} />}
          <span className="label ml-auto">{red.techniques_tried} {unit}</span>
        </div>
        <div className="display text-2xl md:text-3xl mt-3 leading-tight">{red.summary}</div>
        {broke && <div className="mt-4"><div className="label mb-2">{http ? "weaknesses the scan broke through" : "flaws broken through"}</div>
          <div className="flex flex-wrap gap-2">{red.breached_flaws.map((f: string) => <span key={f} className="mono text-sm font-bold px-2.5 py-1 rounded-lg bg-rose/12 text-rose">{f}</span>)}</div></div>}
      </div>

      <div className="card p-5">
        <div className="flex items-center gap-2 mb-3"><div className="label">{http ? "scan log" : "attack log"} · {red.techniques_tried} {unit}</div>
          <span className="label ml-auto">{red.breached_flaws?.length || 0} {http ? "found" : "breached"} · {red.held_flaws?.length || 0} {http ? "secure" : "held"}</span></div>
        <div className="space-y-1 max-h-[54vh] overflow-auto pr-1">{red.attempts.map((a: any, i: number) => <AttemptLine key={i} a={a} />)}</div>
      </div>

      <div className="card p-5 flex items-center gap-4 flex-wrap bg-cream">
        <span className="w-11 h-11 rounded-full bg-sky/12 text-sky grid place-items-center text-lg">✦</span>
        <div className="flex-1 min-w-[220px]"><div className="display text-lg">Hand off to Blue</div>
          <div className="text-sm text-sub">{http ? "It weighs every finding and the Critic rules out false positives — leaving a confirmed, prioritised list with fixes." : "It investigates the evidence blind and names the flaws — with no knowledge of what Red just did."}</div></div>
        <button className="btn-dark px-6 h-12 text-base" onClick={onInvestigate}>{http ? "Confirm findings" : "Investigate"} <Arrow /></button>
      </div>
      <div className="text-center"><button className="btn-soft px-5 h-10" onClick={onAgain}>← Back</button></div>
    </div>
  );
}

/* ───────────────────────── thinking ───────────────────────── */
function Thinking({ steps, cursor, onSkip, critic }: any) {
  const shown = steps.slice(0, cursor);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.scrollTo({ top: ref.current.scrollHeight, behavior: "smooth" }); }, [cursor]);
  const current = steps[cursor - 1];
  return (
    <div className="pt-12 animate-rise">
      <div className="flex items-center gap-3 justify-center">
        <div className="relative w-12 h-12">
          <div className="absolute inset-0 rounded-full border-[3px] border-iris/25" />
          <div className="absolute inset-0 rounded-full border-[3px] border-transparent border-t-iris animate-orbit" />
          <div className="absolute inset-0 grid place-items-center text-iris animate-breathe">◆</div>
        </div>
        <div><div className="display text-xl">Investigating…</div>
          <div className="label">{current ? (AGENTS[current.agent]?.name || current.agent) : "orchestrating"}</div></div>
        <button className="btn-soft px-4 h-9 ml-6 text-sm" onClick={onSkip}>Skip to verdict</button>
      </div>
      <div ref={ref} className="card mt-6 max-w-3xl mx-auto p-2 max-h-[62vh] overflow-auto">
        {shown.map((s: any, i: number) => <StepRow key={i} s={s} last={i === shown.length - 1} />)}
      </div>
    </div>
  );
}
function ConfidenceMeter({ confidence, threshold }: { confidence: number; threshold?: number }) {
  const thr = threshold ?? 0.6;
  const pct = Math.round(confidence * 100);
  const incident = confidence >= thr;
  const fill = incident ? "#D8381C" : "#1f7a5c";
  return (
    <div className="mt-1.5">
      <div className="relative h-2 rounded-full bg-line/60 overflow-visible">
        <div className="h-2 rounded-full transition-all duration-500" style={{ width: `${pct}%`, background: fill }} />
        <div className="absolute top-[-3px] h-[14px] w-[2px] bg-ink/50" style={{ left: `${Math.round(thr * 100)}%` }} title={`threshold ${thr}`} />
      </div>
      <div className="flex justify-between mt-0.5 text-[10px] font-bold tracking-wide" style={{ color: fill }}>
        <span>confidence {pct}%</span>
        <span className="text-faint font-medium">{incident ? "above" : "below"} threshold {Math.round(thr * 100)}%</span>
      </div>
    </div>
  );
}
function StepRow({ s, last }: { s: any; last: boolean }) {
  const a = AGENTS[s.agent] || AGENTS.System;
  const kindTone: Record<string, string> = { tool: "slate", challenge: "amber", evidence: "sky", hypothesis: "iris", verdict: "iris", report: "iris" };
  const isHyp = s.kind === "hypothesis" && typeof s.confidence === "number";
  const w = typeof s.weight === "number" ? s.weight : null;
  return (
    <div className={`flex gap-3 px-3 py-2 rounded-2xl ${last ? "animate-pop bg-iris/[0.05]" : ""} ${s.kind === "challenge" ? "bg-amber/[0.06]" : ""} ${isHyp ? "bg-iris/[0.04]" : ""}`}>
      <Avatar agent={s.agent} sm />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2"><span className="text-xs font-bold" style={{ color: a.color }}>{s.agent}</span>
          {s.kind !== "message" && <Chip tone={kindTone[s.kind] || "slate"}>{s.kind === "hypothesis" ? "hypothesis ⟳" : s.kind === "challenge" ? "Critic challenges" : s.kind}</Chip>}
          {w != null && <span className="text-[10px] font-bold mono" style={{ color: w < 0 ? "#1f7a5c" : "#D8381C" }}>{w > 0 ? "+" : ""}{w.toFixed(1)}</span>}
          {s.overturned && <Chip tone="iris">verdict overturned</Chip>}</div>
        <div className="text-sm text-ink mt-0.5 break-words">{s.text}</div>
        {isHyp && <ConfidenceMeter confidence={s.confidence} threshold={s.threshold} />}
        {s.why && <div className="text-xs text-faint mt-0.5 italic">{s.why}</div>}
      </div>
    </div>
  );
}

/* ───────────────────────── flaws / risk / export ───────────────────────── */
function RiskBadge({ risk }: { risk: any }) {
  if (!risk) return null;
  const tone = SEV_DOT[risk.label] || "#8A756C";
  return <span className="pill" style={{ borderColor: `${tone}55`, background: `${tone}14`, color: tone }}>
    <span className="w-2 h-2 rounded-full" style={{ background: tone }} /> risk {risk.score}/100 · {risk.label}</span>;
}

function Flaws({ flaws, http }: { flaws: any[]; http?: boolean }) {
  if (!flaws?.length) return null;
  const sevTone: Record<string, string> = { critical: "rose", high: "amber", medium: "gold", low: "slate" };
  return (
    <div className="card p-5">
      <div className="flex items-center gap-2 mb-1"><div className="label">{http ? "confirmed weaknesses — plain language + fixes" : "weaknesses the agent found"}</div>
        <span className="ml-auto chip bg-iris/12 text-iris font-bold text-[10px] uppercase tracking-wider">{flaws.length} {http ? "confirmed" : "found"}</span></div>
      <p className="text-xs text-faint mb-4">{http ? "Each item was confirmed by Blue and checked by the Critic. Severity, OWASP category and the exact fix are shown." : "In plain words, worked out purely from the evidence."}</p>
      <div className="grid sm:grid-cols-2 gap-3">
        {flaws.map((f) => (
          <div key={f.code} className="rounded-3xl border border-line p-4 animate-pop bg-cream" style={{ boxShadow: `inset 4px 0 0 ${SEV_DOT[f.severity]}` }}>
            <div className="flex items-center gap-2">
              <span className="mono text-xs font-bold px-1.5 py-0.5 rounded" style={{ background: `${SEV_DOT[f.severity]}22`, color: SEV_DOT[f.severity] }}>{f.code}</span>
              <Chip tone={sevTone[f.severity]}>{f.severity}</Chip>
              <span className="label ml-auto">{f.layer}</span>
            </div>
            <div className="display text-lg mt-3 leading-snug">{f.plain}</div>
            <div className="text-sm text-sub mt-1.5 leading-relaxed">{f.means}</div>
            <div className="mt-2.5 flex items-start gap-1.5 text-sm"><span className="text-iris shrink-0 font-bold uppercase tracking-wider text-[10px] mt-1">Fix</span><span className="text-sub">{f.fix}</span></div>
            <div className="label mt-2.5 text-faint">{f.title} · {f.event_ids?.slice(0, 3).join(", ")}</div>
          </div>))}
      </div>
    </div>
  );
}

function download(name: string, text: string, type: string) {
  const blob = new Blob([text], { type }); const u = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = u; a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(u), 1500);
}
function ExportBar() {
  const [busy, setBusy] = useState<string | null>(null); const [err, setErr] = useState("");
  const dlJson = async () => { setBusy("json"); setErr(""); try { const r = await agent.export(); download(`cyberarena-findings-${Date.now()}.json`, JSON.stringify(r, null, 2), "application/json"); } catch (e: any) { setErr(e.message); } finally { setBusy(null); } };
  const dlMd = async () => { setBusy("md"); setErr(""); try { const r = await agent.report(); download(`cyberarena-report-${Date.now()}.md`, r.markdown, "text/markdown"); } catch (e: any) { setErr(e.message); } finally { setBusy(null); } };
  return (
    <div className="card p-4 flex items-center gap-3 flex-wrap bg-cream">
      <span className="w-10 h-10 rounded-full bg-ink text-canvas grid place-items-center">⤓</span>
      <div className="flex-1 min-w-[180px]"><div className="display text-base">Export this assessment</div><div className="label">share it or attach it to a ticket</div></div>
      <button className="btn-soft px-4 h-10 text-sm" disabled={!!busy} onClick={dlJson}>{busy === "json" ? "…" : "Findings (JSON)"}</button>
      <button className="btn-dark px-4 h-10 text-sm" disabled={!!busy} onClick={dlMd}>{busy === "md" ? "Writing…" : "Report (Markdown)"}</button>
      {err && <div className="text-xs text-rose w-full">⚠ {err}</div>}
    </div>
  );
}
function RiskStrip({ risk, flaws }: { risk: any; flaws: any[] }) {
  if (!risk?.by_severity) return null;
  const order = ["critical", "high", "medium", "low"] as const;
  const total = flaws?.length || 1;
  return (
    <div className="card p-5">
      <div className="flex items-center gap-2 mb-3"><div className="label">risk breakdown</div><span className="label ml-auto">score {risk.score}/100</span></div>
      <div className="flex h-3.5 rounded-full overflow-hidden mb-3 bg-cream">
        {order.map((s) => { const n = risk.by_severity[s] || 0; return n ? <span key={s} style={{ width: `${(n / total) * 100}%`, background: SEV_DOT[s] }} /> : null; })}
      </div>
      <div className="flex gap-4 flex-wrap">{order.map((s) => (
        <div key={s} className="flex items-center gap-1.5 text-sm"><span className="w-2.5 h-2.5 rounded-full" style={{ background: SEV_DOT[s] }} /><b className="tabular-nums">{risk.by_severity[s] || 0}</b> <span className="text-faint">{s}</span></div>))}</div>
    </div>
  );
}

/* ───────────────────────── report ───────────────────────── */
function Meta({ k, v }: { k: string; v: any }) { return <div><div className="display text-xl tabular-nums">{v}</div><div className="label">{k}</div></div>; }

function RemediationPlaybook({ alert, http }: { alert: any; http?: boolean }) {
  const list: string[] = alert.checklist?.length ? alert.checklist : (alert.actions || []);
  const [checked, setChecked] = useState<Record<number, boolean>>({});
  const [name, setName] = useState(""); const [signed, setSigned] = useState(false);
  const toggle = (i: number) => { if (!signed) setChecked(p => ({ ...p, [i]: !p[i] })); };
  const allDone = list.length > 0 && list.every((_, i) => checked[i]);
  return (
    <div className="card p-5 border-2" style={{ borderColor: alert.incident ? "#D8381C40" : "#2E8B5740" }}>
      <div className="flex items-center gap-2 mb-2"><span className="w-2.5 h-2.5 rounded-full" style={{ background: alert.incident ? "#D8381C" : "#2E8B57" }} />
        <div className="label">{http ? "remediation checklist · fix & verify" : "operator checklist · physical verification"}</div>
        <span className="label ml-auto tabular-nums">{Object.values(checked).filter(Boolean).length}/{list.length} done</span></div>
      <p className="text-xs text-sub mb-3">{http ? "Work through each fix, then re-run the scan to confirm it's resolved before you sign off." : "Complete physical inspections across Purdue L1–L4 before restoring operations."}</p>
      <div className="space-y-2 mb-4 max-h-60 overflow-y-auto pr-1">
        {list.map((step, i) => (
          <label key={i} className="flex items-start gap-2.5 p-2 rounded-2xl border border-line cursor-pointer hover:bg-cream transition-colors">
            <input type="checkbox" checked={!!checked[i]} onChange={() => toggle(i)} disabled={signed} className="mt-1 h-4 w-4 rounded accent-iris" />
            <span className={`text-sm flex-1 ${checked[i] ? "line-through text-faint" : "text-ink"}`}>{step}</span>
          </label>))}
      </div>
      <div className="pt-3 border-t border-line flex flex-wrap items-center gap-2">
        <input type="text" placeholder="Your name / sign-off" value={name} onChange={e => setName(e.target.value)} disabled={signed}
          className="text-sm px-3 py-1.5 rounded-full border border-line bg-cream text-ink placeholder:text-faint focus:outline-none focus:border-iris flex-1 min-w-[170px]" />
        <button onClick={() => setSigned(true)} disabled={!allDone || !name.trim() || signed}
          className={`px-4 py-1.5 rounded-full text-sm font-semibold transition-all ${signed ? "bg-mint/20 text-mint" : allDone && name.trim() ? "bg-ink text-canvas hover:opacity-90" : "bg-ink/[0.06] text-faint cursor-not-allowed"}`}>
          {signed ? "✓ Signed off" : "Sign off & clear"}</button>
      </div>
      {signed && <div className="mt-2 text-xs text-mint font-semibold animate-pop">✓ Signed off by {name}.</div>}
      <div className="label mt-3 mb-1">impact</div><div className="text-sm text-sub">{alert.impact}</div>
    </div>
  );
}

function Report({ r, idx, setIdx, onAgain, critic, red }: any) {
  const a = r.alerts[idx];
  const http = isHttp(r) || isHttp(red);
  const incident = a.incident;
  const blueFlaws = (r.flaws || []).map((f: any) => f.code);
  const redFlaws: string[] = red?.breached_flaws || [];
  const matched = redFlaws.length ? redFlaws.filter((f) => blueFlaws.includes(f)) : [];
  return (
    <div className="pt-10 animate-rise space-y-5">
      <div className="card p-6 flex flex-col md:flex-row items-center gap-6">
        <Dial value={a.confidence} incident={incident} />
        <div className="flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <Chip tone={incident ? "rose" : "mint"}>{incident ? (http ? "⚠ Vulnerable" : "⚠ Security incident") : (http ? "✓ No high-severity issues" : "✓ No incident")}</Chip>
            <Chip tone={critic ? "amber" : "slate"}>Critic {critic ? "on" : "off"}</Chip>
            {http && r.risk && <RiskBadge risk={r.risk} />}
            {r.alerts.length > 1 && <div className="flex gap-1 ml-auto">{r.alerts.map((_: any, i: number) => <button key={i} onClick={() => setIdx(i)} className={`w-7 h-7 rounded-lg text-xs font-bold ${i === idx ? "bg-ink text-canvas" : "bg-ink/[0.06] text-sub"}`}>{i + 1}</button>)}</div>}
          </div>
          <div className="display text-2xl md:text-3xl mt-3 leading-tight">{a.summary}</div>
          <div className="text-sm text-sub mt-2 mono">alert · {a.alert}</div>
          <div className="flex gap-6 mt-4"><Meta k="evidence" v={a.evidence.length} /><Meta k="tool calls" v={a.tool_calls} /><Meta k="alternatives" v={a.alternatives.length} /><Meta k="assets" v={a.affected_assets.length} /></div>
        </div>
      </div>

      {red && (
        <div className="card p-5">
          <div className="label mb-3">{http ? "scan found vs. confirmed by blue" : "red broke in vs. blue detected"}</div>
          <div className="flex items-center gap-4 flex-wrap">
            <div><div className="label mb-1 text-rose">{http ? "scan flagged" : "red broke"}</div><div className="flex gap-1.5 flex-wrap">{redFlaws.map((f) => <span key={f} className="mono text-xs font-bold px-2 py-0.5 rounded bg-rose/12 text-rose">{f}</span>)}</div></div>
            <span className="text-2xl text-faint">→</span>
            <div><div className="label mb-1 text-iris">{http ? "confirmed" : "blue detected"}</div><div className="flex gap-1.5 flex-wrap">{blueFlaws.map((f: string) => <span key={f} className="mono text-xs font-bold px-2 py-0.5 rounded" style={{ background: redFlaws.includes(f) ? "#2E8B5718" : "#E07A1C18", color: redFlaws.includes(f) ? "#2E8B57" : "#E07A1C" }}>{f}</span>)}</div></div>
            <div className="ml-auto text-right"><div className="display text-2xl" style={{ color: matched.length === redFlaws.length && redFlaws.length ? "#2E8B57" : "#E07A1C" }}>{matched.length}/{redFlaws.length}</div><div className="label">{http ? "confirmed" : "caught"}</div></div>
          </div>
          {http && <p className="text-xs text-faint mt-3">The Critic ruled out {redFlaws.length - matched.length || "no"} candidate(s) as false positives or context-appropriate.</p>}
        </div>)}

      {a.steps?.length > 0 && (
        <details className="card p-5" open>
          <summary className="label cursor-pointer select-none">how the agent reasoned — {a.steps.length} steps · Blue gathers evidence, forms a hypothesis, the Critic challenges it, the confidence moves</summary>
          <div className="mt-3 space-y-0.5 max-h-[560px] overflow-y-auto pr-1">
            {a.steps.map((s: any, i: number) => <StepRow key={i} s={s} last={false} />)}
          </div>
        </details>
      )}

      <Flaws flaws={r.flaws} http={http} />
      <ExportBar />
      {http && r.risk && <RiskStrip risk={r.risk} flaws={r.flaws} />}

      {a.attack_path?.length > 0 && (
        <div className="card p-5"><div className="label mb-3">reconstructed path</div>
          <div className="flex items-center gap-2 flex-wrap">{a.attack_path.map((h: string, i: number) => (
            <span key={i} className="flex items-center gap-2"><span className="mono text-sm px-2.5 py-1.5 rounded-full bg-cream border border-line">{h}</span>{i < a.attack_path.length - 1 && <span className="text-iris">→</span>}</span>))}</div></div>)}

      <div className="grid lg:grid-cols-2 gap-5">
        <div className="card p-5"><div className="label mb-3">evidence · every conclusion cites these</div>
          <div className="space-y-2">{a.evidence.map((e: any) => (
            <div key={e.id} className="flex items-start gap-3 p-2.5 rounded-2xl hover:bg-cream"><Weight w={e.weight} />
              <div className="flex-1"><div className="text-sm">{e.text}</div><div className="label mt-1">{e.kind}{e.events?.length ? ` · ${e.events.join(", ")}` : ""}</div></div></div>))}</div></div>
        <div className="card p-5"><div className="label mb-3">alternatives the Critic tested</div>
          {a.alternatives.length === 0 && <div className="text-sm text-faint">Critic was disabled.</div>}
          <div className="space-y-2">{a.alternatives.map((alt: any) => { const rej = /reject/i.test(alt.outcome); return (
            <div key={alt.id} className="flex items-start gap-3 p-2.5 rounded-2xl border border-line"><span className="mt-0.5">{rej ? "✗" : "✓"}</span>
              <div><div className="text-sm font-medium">{alt.label}</div><div className="text-xs mt-0.5" style={{ color: rej ? "#D8381C" : "#2E8B57" }}>{alt.outcome}</div></div></div>); })}</div>
          {a.mitre?.length > 0 && <><div className="label mt-5 mb-2">{http ? "OWASP Top 10 categories" : "MITRE ATT&CK for ICS"}</div>
            <div className="flex flex-wrap gap-1.5">{a.mitre.map((m: any) => <Chip key={m.id} tone="iris">{m.id} {m.name}</Chip>)}</div></>}
        </div>
      </div>

      {a.timeline?.length > 0 && (
        <div className="card p-5"><div className="label mb-3">timeline</div>
          <div>{a.timeline.map((t: any, i: number) => (
            <div key={i} className="flex gap-3 pb-3"><div className="flex flex-col items-center"><span className="w-2.5 h-2.5 rounded-full bg-iris mt-1.5" />{i < a.timeline.length - 1 && <span className="w-px flex-1 bg-line my-1" />}</div>
              <div className="flex-1 pb-1"><div className="text-sm">{t.text}</div><div className="label mt-0.5">{t.t} · {t.asset} · {t.evidence?.join(", ")}</div></div></div>))}</div></div>)}

      <GptReport />
      <AnalystChat />

      <div className="grid lg:grid-cols-2 gap-5">
        <RemediationPlaybook alert={a} http={http} />
        <div className="card p-5"><div className="label mb-3">{http ? "request audit · read-only (GET/HEAD/OPTIONS)" : "tool-call audit · all read-only"}</div>
          <div className="max-h-56 overflow-auto space-y-1">{a.audit.map((au: any) => (
            <div key={au.n} className="mono text-xs flex gap-2 py-1 border-b border-line/60"><span className="text-faint w-5">{au.n}</span><span className="text-iris w-16 shrink-0">{au.agent}</span>
              <span className="flex-1 truncate">{au.tool} <span className="text-faint">· {au.summary}</span></span><span className={au.status === "ok" ? "text-mint" : "text-rose"}>{au.status}</span></div>))}</div></div>
      </div>

      <div className="flex justify-center pt-2"><button className="btn-dark px-6 h-11" onClick={onAgain}>↻ New {http ? "scan" : "investigation"}</button></div>
      <p className="text-center text-xs text-faint">{http ? "The scan is read-only and scope-locked — it never writes, deletes or changes data. A human reviews every finding." : "The agent never changes anything in the plant. A human approves every case."}</p>
    </div>
  );
}

function Clean({ r, onAgain }: any) {
  return (
    <div className="pt-20 text-center animate-rise">
      <div className="w-16 h-16 rounded-full bg-mint/12 text-mint grid place-items-center text-3xl mx-auto">✓</div>
      <h2 className="display text-3xl mt-4">All clear</h2>
      <p className="text-sub mt-2 max-w-md mx-auto">The agent examined {r.evidence_examined} events and {r.tickets_available} tickets. Nothing matched a detection rule.</p>
      <button className="btn-soft px-6 h-11 mt-6" onClick={onAgain}>Back</button>
    </div>
  );
}

/* ───────────────────────── GPT report + markdown + chat ───────────────────────── */
function MarkdownView({ md }: { md: string }) {
  const inline = (s: string) => s.split(/(\*\*[^*]+\*\*)/g).map((p, i) => p.startsWith("**") && p.endsWith("**") ? <strong key={i} className="text-ink font-semibold">{p.slice(2, -2)}</strong> : <span key={i}>{p}</span>);
  const blocks: any[] = []; let list: string[] = []; let k = 0;
  const flush = () => { if (list.length) { blocks.push(<ul key={k++} className="list-disc pl-5 space-y-1 my-2 text-sm text-sub marker:text-iris">{list.map((li, i) => <li key={i}>{inline(li)}</li>)}</ul>); list = []; } };
  for (const raw of md.split("\n")) {
    const l = raw.trimEnd();
    if (/^###\s/.test(l)) { flush(); blocks.push(<h4 key={k++} className="label text-iris mt-5 mb-1.5">{l.replace(/^###\s/, "")}</h4>); }
    else if (/^##\s/.test(l)) { flush(); blocks.push(<h3 key={k++} className="display text-2xl mt-6 mb-2">{l.replace(/^##\s/, "")}</h3>); }
    else if (/^#\s/.test(l)) { flush(); blocks.push(<h2 key={k++} className="display text-3xl mt-2 mb-3">{l.replace(/^#\s/, "")}</h2>); }
    else if (/^[-*]\s/.test(l)) { list.push(l.replace(/^[-*]\s/, "")); }
    else if (/^\d+\.\s/.test(l)) { list.push(l.replace(/^\d+\.\s/, "")); }
    else if (l.trim() === "") { flush(); }
    else { flush(); blocks.push(<p key={k++} className="text-sm text-sub leading-relaxed my-2">{inline(l)}</p>); }
  }
  flush(); return <div>{blocks}</div>;
}
function GptReport() {
  const [state, setState] = useState<"idle" | "load" | "done" | "err">("idle");
  const [md, setMd] = useState(""); const [model, setModel] = useState(""); const [err, setErr] = useState("");
  const gen = async () => { setState("load"); setErr(""); try { const r = await agent.report(); setMd(r.markdown); setModel(r.model); setState("done"); } catch (e: any) { setErr(e.message); setState("err"); } };
  return (
    <div className="card p-5">
      <div className="flex items-center gap-3 flex-wrap">
        <span className="w-10 h-10 rounded-full bg-iris/12 text-iris grid place-items-center">✎</span>
        <div className="flex-1 min-w-[200px]"><div className="display text-lg">Detailed report</div><div className="text-sm text-sub">A plain-language write-up generated by GPT from the evidence.</div></div>
        {state !== "done" && <button className="btn-accent px-5 h-11" disabled={state === "load"} onClick={gen}>{state === "load" ? "Writing…" : "Generate report"}</button>}
        {state === "done" && <span className="label">model · {model}</span>}
      </div>
      {state === "err" && <div className="text-sm text-rose mt-3">⚠ {err}</div>}
      {state === "load" && <div className="mt-4 space-y-2.5">{[...Array(5)].map((_, i) => <div key={i} className="h-3 rounded bg-cream animate-pulse" style={{ width: `${92 - i * 11}%` }} />)}</div>}
      {state === "done" && <div className="mt-4 pt-4 border-t border-line max-h-[520px] overflow-auto pr-2"><MarkdownView md={md} /></div>}
    </div>
  );
}

type Msg = { role: "user" | "assistant"; content: string };
const CHAT_SUGGESTIONS = ["What's the most urgent fix?", "Is this exploitable right now?", "Explain the worst finding simply."];
function AnalystChat() {
  const [msgs, setMsgs] = useState<Msg[]>([]); const [input, setInput] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.scrollTo({ top: ref.current.scrollHeight, behavior: "smooth" }); }, [msgs, busy]);
  const send = async (text?: string) => {
    const q = (text ?? input).trim(); if (!q || busy) return; setErr(""); setInput("");
    const next: Msg[] = [...msgs, { role: "user", content: q }]; setMsgs(next); setBusy(true);
    try { const r = await agent.chat(next); setMsgs([...next, { role: "assistant", content: r.reply }]); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="card p-5">
      <div className="flex items-center gap-3"><span className="w-10 h-10 rounded-full bg-iris/12 text-iris grid place-items-center">✦</span>
        <div><div className="display text-lg">Ask the analyst</div><div className="text-sm text-sub">Question the Blue agent about this case — it answers from the evidence and remembers the thread.</div></div></div>
      {msgs.length > 0 && (
        <div ref={ref} className="mt-4 space-y-3 max-h-[380px] overflow-auto pr-1">
          {msgs.map((m, i) => m.role === "user" ? (
            <div key={i} className="flex justify-end"><div className="max-w-[80%] rounded-3xl rounded-br-md bg-ink text-canvas px-3.5 py-2 text-sm">{m.content}</div></div>
          ) : (
            <div key={i} className="flex gap-2.5"><span className="w-7 h-7 rounded-full bg-iris/12 text-iris grid place-items-center text-xs shrink-0 mt-0.5">✦</span>
              <div className="max-w-[86%] rounded-3xl rounded-tl-md bg-cream border border-line px-3.5 py-2 text-sm text-sub whitespace-pre-wrap leading-relaxed">{m.content}</div></div>))}
          {busy && <div className="flex gap-2.5 items-center"><span className="w-7 h-7 rounded-full bg-iris/12 text-iris grid place-items-center text-xs">✦</span>
            <span className="flex gap-1 px-2">{[0, 1, 2].map(i => <span key={i} className="w-1.5 h-1.5 rounded-full bg-iris/70 animate-pulse" style={{ animationDelay: `${i * 160}ms` }} />)}</span></div>}
        </div>)}
      {msgs.length === 0 && <div className="flex flex-wrap gap-2 mt-4">{CHAT_SUGGESTIONS.map(s => <button key={s} onClick={() => send(s)} className="chip bg-ink/[0.06] text-sub hover:text-iris font-semibold">{s}</button>)}</div>}
      {err && <div className="text-sm text-rose mt-3">⚠ {err}</div>}
      <div className="flex gap-2 mt-4">
        <input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === "Enter" && send()} placeholder="Ask about this case…"
          className="flex-1 h-11 px-4 rounded-full bg-cream border border-line text-ink placeholder:text-faint text-sm focus:outline-none focus:border-iris transition" />
        <button className="btn-dark px-5 h-11" disabled={busy || !input.trim()} onClick={() => send()}>Send</button>
      </div>
    </div>
  );
}

/* ───────────────────────── threats catalogue ───────────────────────── */
function Threats({ onBack }: any) {
  const [cat, setCat] = useState<any | null>(null); const [err, setErr] = useState("");
  useEffect(() => { agent.catalog().then(setCat).catch((e: any) => setErr(e.message)); }, []);
  const sevTone: Record<string, string> = { critical: "rose", high: "amber", medium: "gold", low: "slate" };
  return (
    <div className="animate-rise max-w-[1180px] mx-auto px-5 pt-14 pb-10">
      <div className="text-center relative">
        <Squiggle style={{ top: -10, left: 20 }} />
        <SectionLabel>coverage</SectionLabel>
        <h1 className="display text-6xl md:text-7xl mt-5 leading-[0.85]">Everything it<br /><span className="text-iris">checks for.</span></h1>
        <p className="text-sub mt-5 text-lg max-w-2xl mx-auto">Every class of weakness the Red agent probes, mapped to the OWASP Top 10. Non-destructive, scope-locked.</p>
      </div>
      {err && <div className="text-rose text-center mt-8">⚠ {err} — is the agent service running?</div>}
      {!cat && !err && <div className="text-center text-faint mt-10">Loading the catalogue…</div>}
      {cat && (<>
        <div className="flex flex-wrap justify-center gap-3 mt-8">
          <span className="pill-dark">{cat.count} checks</span>
          {["critical", "high", "medium", "low"].map(s => cat.by_severity[s] ? <span key={s} className="pill" style={{ borderColor: `${SEV_DOT[s]}55`, color: SEV_DOT[s] }}><span className="w-2 h-2 rounded-full" style={{ background: SEV_DOT[s] }} />{cat.by_severity[s]} {s}</span> : null)}
        </div>
        <div className="mt-10 space-y-8">
          {Object.entries(cat.by_owasp).map(([owasp, items]: any) => (
            <div key={owasp}>
              <div className="display text-2xl mb-3">{owasp}</div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {items.map((f: any) => (
                  <div key={f.code} className="card p-4" style={{ boxShadow: `inset 4px 0 0 ${SEV_DOT[f.severity]}` }}>
                    <div className="flex items-center gap-2"><span className="mono text-xs font-bold px-1.5 py-0.5 rounded" style={{ background: `${SEV_DOT[f.severity]}22`, color: SEV_DOT[f.severity] }}>{f.code}</span><Chip tone={sevTone[f.severity]}>{f.severity}</Chip><span className="label ml-auto">{f.cwe}</span></div>
                    <div className="display text-base mt-2.5 leading-snug">{f.title}</div>
                    <div className="text-sm text-sub mt-1 leading-relaxed">{f.means}</div>
                  </div>))}
              </div>
            </div>))}
        </div>
      </>)}
      <div className="text-center mt-12"><button className="btn-soft px-6 h-11" onClick={onBack}>← Back</button></div>
    </div>
  );
}

/* ───────────────────────── history ───────────────────────── */
function History({ onBack }: any) {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => { try { setRows(JSON.parse(localStorage.getItem("ca_history") || "[]")); } catch {} }, []);
  const clear = () => { localStorage.removeItem("ca_history"); setRows([]); };
  const fmt = (t: number) => new Date(t).toLocaleString();
  return (
    <div className="animate-rise max-w-3xl mx-auto px-5 pt-14 pb-10">
      <div className="text-center"><SectionLabel>this browser</SectionLabel>
        <h1 className="display text-6xl md:text-7xl mt-5 leading-[0.85]">Scan <span className="text-iris">history.</span></h1>
        <p className="text-sub mt-5">The assessments you've run in this browser (kept locally, never uploaded).</p></div>
      {rows.length === 0 ? (
        <div className="card p-10 text-center mt-10 text-faint">No scans yet. Connect a backend and run one.</div>
      ) : (<>
        <div className="mt-8 space-y-2.5">
          {rows.map((r, i) => (
            <div key={i} className="card p-4 flex items-center gap-4 flex-wrap">
              <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: r.incident ? "#D8381C" : "#2E8B57" }} />
              <div className="flex-1 min-w-[160px]"><div className="mono text-sm text-ink truncate">{r.target}</div><div className="label mt-0.5">{fmt(r.when)} · {r.kind} · {r.mode}</div></div>
              {r.risk && <RiskBadge risk={r.risk} />}
              <span className="text-sm"><b className="tabular-nums">{r.found}</b> <span className="text-faint">found</span></span>
              <Chip tone={r.incident ? "rose" : "mint"}>{r.incident ? "vulnerable" : "clean"}</Chip>
            </div>))}
        </div>
        <div className="text-center mt-6"><button className="btn-soft px-5 h-10 text-sm" onClick={clear}>Clear history</button></div>
      </>)}
      <div className="text-center mt-12"><button className="btn-soft px-6 h-11" onClick={onBack}>← Back</button></div>
    </div>
  );
}

/* ───────────────────────── about ───────────────────────── */
function About({ onBack }: any) {
  const facts = [
    { k: "Any backend", v: "Give it a URL you own and it scans live — recon, OpenAPI discovery, then a non-destructive 29-class playbook. Scope-locked to one host, read-only." },
    { k: "Blind by design", v: "Neither agent is told what's open. Blue reasons only from the evidence the scan produced — just like a real investigation." },
    { k: "Weighted evidence", v: "Every finding carries a weight; confidence is a logistic function of them, and each verdict cites the evidence behind it." },
    { k: "Read-only", v: "The scanner never writes, deletes or changes anything. It investigates, reconstructs and reports — a human acts on every finding." },
  ];
  const agents = [
    { name: "Orchestrator", role: "plans and delegates across the team" },
    { name: "Red", role: "autonomous probe — tries every check, blind" },
    { name: "Blue", role: "weighs and scores the evidence" },
    { name: "Critic", role: "argues the other side; rules out false positives" },
    { name: "Forensics", role: "reconstructs the timeline and attack path" },
  ];
  return (
    <div className="animate-rise max-w-3xl mx-auto px-5 pt-14 pb-10">
      <div className="relative"><Squiggle style={{ top: -10, right: 0 }} />
        <SectionLabel>about</SectionLabel>
        <h1 className="display text-5xl md:text-6xl mt-5 leading-[0.88]">An agent that<br /><span className="text-iris">investigates blind.</span></h1></div>
      <p className="text-sub text-lg mt-6 leading-relaxed">
        CyberArena is a multi-agent AI framework for security testing. Point it at any backend you own — a REST API, a web app, or the built-in
        industrial-control plant — and a team of autonomous agents probes it, confirms what's real, and explains it in plain language with the exact fix,
        mapped to the OWASP Top 10 or MITRE ATT&CK for ICS.
      </p>
      <div className="grid sm:grid-cols-2 gap-4 mt-10">{facts.map((f) => (
        <div key={f.k} className="card p-5"><div className="label text-iris">{f.k}</div><p className="text-sm text-sub mt-2 leading-relaxed">{f.v}</p></div>))}</div>
      <div className="label text-faint mt-12 mb-3">the agents</div>
      <div className="card divide-y divide-line">{agents.map((a) => (
        <div key={a.name} className="flex items-start gap-4 px-5 py-3.5"><Avatar agent={a.name === "Red" ? "System" : a.name} sm />
          <div><div className="font-semibold text-sm">{a.name}</div><div className="text-sm text-sub">{a.role}</div></div></div>))}</div>
      <div className="mt-10"><button className="btn-soft px-5 h-11" onClick={onBack}>← Back</button></div>
    </div>
  );
}
