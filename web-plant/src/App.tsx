import { useEffect, useState } from "react";
import { authApi, getToken, setToken, dev, useLive } from "./api";
import { Dot, useToast } from "./kit";
import Operations from "./Operations";
import RangeControl from "./RangeControl";
import Home from "./Home";
import { PEOPLE, personSvg, type Look } from "../../design/avatars";

const PASS: Record<string, string> = { "p.nair": "Oper#2025p", "s.iyer": "Eng#2025s", "r.mehta": "Super#2025r", "m.rao": "Admin#2025m", "a.kulkarni": "Plan#2025a", "k.desai": "Main#2025k" };
type Route = "home" | "about" | "login" | "ops" | "range";
const routeFromHash = (): Route => { const h = window.location.hash.replace("#/", ""); return (["home", "about", "login", "ops", "range"].includes(h) ? h : "home") as Route; };
const go = (r: Route) => { window.location.hash = `#/${r}`; };

function Figure({ look, size = 120, className = "" }: { look: Look; size?: number; className?: string }) {
  return <div className={`figure ${className}`} style={{ width: size }} dangerouslySetInnerHTML={{ __html: personSvg(look, size) }} />;
}
function Svg({ d, size = 18 }: { d: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
}
const SUN = "M12 4V2M12 22v-2M4 12H2M22 12h-2M5.6 5.6L4.2 4.2M19.8 19.8l-1.4-1.4M5.6 18.4l-1.4 1.4M19.8 4.2l-1.4 1.4M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10z";
const MOON = "M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z";
function ThemeToggle() {
  const [t, setT] = useState(() => document.documentElement.dataset.theme || "dark");
  const flip = () => { const n = t === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = n; try { localStorage.setItem("ca-theme", n); } catch {} setT(n); };
  return <button onClick={flip} aria-label={`Switch to ${t === "dark" ? "light" : "dark"} mode`} className="w-11 h-11 rounded-full grid place-items-center glass hover:border-brand cursor-pointer"><Svg d={t === "dark" ? SUN : MOON} /></button>;
}

export default function App() {
  const [user, setUser] = useState<any>(null);
  const [ready, setReady] = useState(false);
  const [route, setRoute] = useState<Route>(routeFromHash());
  useEffect(() => { const f = () => { setRoute(routeFromHash()); window.scrollTo({ top: 0 }); }; window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  useEffect(() => { if (!getToken()) { setReady(true); return; } authApi.me().then(u => { setUser(u); if (["home", "login"].includes(routeFromHash())) go("ops"); }).catch(() => setToken(null)).finally(() => setReady(true)); }, []);
  if (!ready) return null;
  const signedIn = (u: any) => { setUser(u); go("ops"); };
  if (!user) {
    if (route === "login") return <Login onIn={signedIn} />;
    if (route === "about") return <PublicPage active="about"><About /></PublicPage>;
    return <PublicPage active="home"><Home go={go} /></PublicPage>;
  }
  const tab = route === "range" ? "range" : route === "about" ? "about" : "ops";
  return (
    <div className="h-screen flex flex-col">
      <ShellBar user={user} onOut={() => { setToken(null); setUser(null); go("home"); }} tab={tab} />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-[1400px] mx-auto p-5">
          {tab === "ops" ? <Operations role={user.role} /> : tab === "range" ? <RangeControl /> : <About embedded />}
        </div>
      </main>
    </div>
  );
}

const ICON: Record<string, string> = {
  home: "M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z",
  about: "M12 8v.01M11 12h1v5h1M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z",
  ops: "M3 12h4l3-8 4 16 3-8h4", range: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4",
};
function PublicPage({ children, active }: { children: React.ReactNode; active: "home" | "about" }) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-40 pt-3 px-3 pointer-events-none">
        <div className="max-w-[1320px] mx-auto grid grid-cols-[1fr_auto_1fr] items-center">
          <a href="#/home" className="pointer-events-auto justify-self-start font-semibold tracking-tight hidden md:inline-flex items-center gap-2 text-sm text-sub hover:text-ink" aria-label="Kaveri home"><span className="w-7 h-7 rounded-full bg-ink text-bg grid place-items-center font-bold">K</span>Kaveri</a>
          <div className="pointer-events-auto flex items-center gap-2 col-start-2">
            <nav aria-label="Main" className="glass rounded-full p-1 flex gap-1">
              {([["home", "Home"], ["about", "About the plant"]] as const).map(([k, l]) => (
                <a key={k} href={`#/${k}`} title={l} aria-label={l} aria-current={active === k ? "page" : undefined}
                  className={`w-10 h-10 rounded-full grid place-items-center transition-colors ${active === k ? "bg-surface2 text-ink" : "text-sub hover:text-ink"}`}><Svg d={ICON[k]} /></a>))}
            </nav>
            <button onClick={() => go("login")} className="h-12 px-5 rounded-full bg-ink text-bg font-semibold text-sm inline-flex items-center gap-2 hover:opacity-90 cursor-pointer">
              <span className="w-7 h-7 rounded-full bg-bg/20 grid place-items-center"><Svg d="M5 12h14M13 6l6 6-6 6" size={14} /></span>Sign in</button>
          </div>
          <div className="pointer-events-auto justify-self-end"><ThemeToggle /></div>
        </div>
      </header>
      <div className="flex-1">{children}</div>
      {active === "about" && <footer className="border-t border-line py-5 px-6"><div className="max-w-[1180px] mx-auto text-sm text-sub flex flex-wrap justify-between gap-2">
        <span>Sandboxed simulation · deliberate weaknesses · not a live plant.</span><a className="hover:text-ink" href="http://localhost:5192/" target="_blank" rel="noreferrer">Open CyberArena, the agent that watches this plant</a></div></footer>}
    </div>
  );
}

function Landing() {
  const stats = [
    ["11", "breach points", "Known weaknesses we can switch on and off, from the office network down to the machines.", "Mapped to MITRE ATT&CK for ICS techniques."],
    ["L4 to L0", "five levels", "From the company's computers to the tanks and heaters.", "The Purdue model of an industrial network."],
    ["Live", "real physics", "Temperature, pressure and level really change when someone changes a setting.", "A Python process model; optionally a real OpenPLC controller."],
  ];
  return (
    <>
      <section className="max-w-[1180px] mx-auto px-5 md:px-8 py-14 md:py-20 grid lg:grid-cols-[1.1fr_.9fr] gap-10 items-center">
        <div>
          <div className="eyebrow">Kaveri Process Industries · Line 2 beverage filling</div>
          <h1 className="display text-5xl md:text-7xl mt-5 leading-[1.02]">A pretend factory, built to be <span className="text-accent">tested</span>.</h1>
          <p className="text-sub mt-6 text-xl max-w-xl leading-relaxed">Kaveri is the practice plant for CyberArena. It runs a bottling line with real-looking controls and a handful of deliberate security flaws, so a security assistant can be tried out safely.</p>
          <p className="tech max-w-xl"><span className="text-accent font-semibold">Technically: </span>a SCADA/HMI simulation of a mixing tank, heater, conveyor, PLC and safety system, with eleven switchable breach points and a separate developer API for range control.</p>
          <div className="flex flex-wrap gap-3 mt-8">
            <button className="btn-primary h-12 px-7 text-base" onClick={() => go("login")}>Sign in as a team member</button>
            <button className="btn-emph h-12 px-6 text-base" onClick={() => go("about")}>About the plant</button>
          </div>
        </div>
        <div className="relative justify-self-center w-full max-w-[460px]">
          <div className="absolute inset-0 -z-10 rounded-full bg-brand/15 blur-3xl" />
          <div className="grid grid-cols-3 gap-3">
            {PEOPLE.map((p, i) => (<div key={p.id} className="tile p-3 text-center" style={{ transform: `translateY(${i % 2 ? 14 : 0}px)` }}><Figure look={p.look} size={96} className="mx-auto" /><div className="text-[12px] font-semibold mt-1 truncate">{p.name.split(" ")[0]}</div><div className="text-[11px] text-sub truncate">{p.role}</div></div>))}
          </div>
        </div>
      </section>
      <section className="max-w-[1180px] mx-auto px-5 md:px-8 pb-16 grid sm:grid-cols-3 gap-4">
        {stats.map(([n, l, plain, tech]) => (
          <div key={l} className="tile p-6"><div className="objnum">{n}</div><div className="eyebrow mt-3">{l}</div><p className="text-sub mt-2 leading-relaxed">{plain}</p><p className="tech !mt-2">{tech}</p></div>))}
      </section>
    </>
  );
}

const FACTS = [
  ["A realistic plant", "A bottling line with tanks, a heater, a conveyor, pumps, a controller and a safety system, all running live physics.", "SCADA/HMI with a PLC and a safety-instrumented system (SIS)."],
  ["Switchable weaknesses", "Eleven weak spots, from an office password to a bypassed safety switch, can each be turned on or off.", "Each breach point maps to a MITRE ATT&CK for ICS technique."],
  ["Normal work, always running", "Simulated staff keep logging in, acknowledging alarms and reading reports, so an attack hides in realistic noise.", "Background traffic generator with configurable rate."],
  ["Answers kept secret", "Range Control sets up the situation; the agent never sees it and must work it out from evidence.", "Ground truth is never sent to the engine or the LLM."],
];
const LAYERS = [["L4", "Enterprise", "ERP, remote portal, file shares"], ["L3", "Operations", "historian, engineering workstation"], ["L2", "Supervisory", "SCADA / HMI console"], ["L1", "Control", "PLC, safety system"], ["L0", "Process", "tanks, heater, conveyor, valves"]];

function About({ embedded }: { embedded?: boolean }) {
  return (
    <section className={`${embedded ? "" : "max-w-[900px] mx-auto px-5 md:px-8 py-14"}`}>
      <div className="eyebrow">About the plant</div>
      <h1 className="display text-4xl md:text-6xl mt-4 leading-[1.05]">A plant built to be <span className="text-accent">broken into</span>, safely.</h1>
      <p className="text-sub text-lg mt-6 leading-relaxed">Kaveri is the simulated factory at the heart of CyberArena: a professional-looking control system with known, deliberate flaws, so a security assistant can be tested on realistic, repeatable incidents.</p>
      <div className="grid sm:grid-cols-2 gap-4 mt-10">{FACTS.map(([k, v, t]) => (<div key={k} className="tile p-5"><div className="eyebrow">{k}</div><p className="text-sub mt-2 leading-relaxed">{v}</p><p className="tech !mt-2">{t}</p></div>))}</div>
      <div className="eyebrow mt-14 mb-3">Five levels, from office to machine</div>
      <div className="tile divide-y divide-line">{LAYERS.map(([lv, name, d]) => (<div key={lv} className="flex items-center gap-4 px-5 py-3.5"><span className="font-mono text-sm text-accent w-8">{lv}</span><span className="font-medium text-sm w-28">{name}</span><span className="text-sub text-sm">{d}</span></div>))}</div>
      <div className="tile p-6 mt-8"><div className="eyebrow">Two separate systems</div>
        <p className="text-sub mt-2 leading-relaxed">The plant and the agent only talk over the network. The plant is a disposable simulation; the agent is the product. Swap the plant for a real log source and the agent stays the same.</p>
        <p className="tech !mt-2">Plant API :8000, developer API :8100, Modbus :5020 (or a real OpenPLC controller on :1503); agent API :8200. Everything binds to localhost.</p></div>
      {!embedded && <div className="flex gap-3 mt-10"><button className="btn-emph h-11 px-5" onClick={() => go("home")}>Back</button><button className="btn-primary h-11 px-5" onClick={() => go("login")}>Sign in</button></div>}
    </section>
  );
}

function ShellBar({ user, onOut, tab }: any) {
  const st = useLive<any>(() => dev.get("/dev/status").catch(() => null), 4000);
  const me = PEOPLE.find(p => p.user === user.username);
  const tabs = [["ops", "Operations"], ["range", "Range Control"], ["about", "About"]];
  return (
    <header className="shrink-0 pt-3 px-3 pb-1">
      <div className="max-w-[1400px] mx-auto flex flex-wrap items-center gap-2 md:gap-3">
        <a href="#/ops" className="glass rounded-full h-11 pl-1.5 pr-4 flex items-center gap-2"><span className="w-8 h-8 rounded-full bg-brand text-onbrand grid place-items-center font-semibold">K</span><span className="font-semibold tracking-tight hidden sm:inline">Kaveri Plant Control</span></a>
        <nav aria-label="Main" className="glass rounded-full p-1 flex gap-0.5">{tabs.map(([k, l]) => (
          <a key={k} href={`#/${k}`} aria-current={tab === k ? "page" : undefined} className={`px-4 h-9 inline-flex items-center rounded-full text-sm font-semibold transition-colors ${tab === k ? "bg-brand text-onbrand" : "text-sub hover:text-ink hover:bg-surface2"}`}>{l}</a>))}</nav>
        <div className="ml-auto flex items-center gap-3 text-sm">
          <span className="hidden md:flex items-center gap-1.5 glass rounded-full h-11 px-4"><Dot tone={st.data?.sis_tripped ? "bad" : "good"} />{st.data?.sis_tripped ? "Safety system tripped" : "Process normal"}</span>
          <div className="glass rounded-full h-11 pl-1.5 pr-3 flex items-center gap-2">
            <span className="w-8 h-8 rounded-full overflow-hidden bg-surface2 grid place-items-center">{me ? <div className="figure w-10 -mb-2" dangerouslySetInnerHTML={{ __html: personSvg(me.look, 40) }} /> : <span className="text-xs font-semibold">{user.full_name?.split(" ").map((s: string) => s[0]).slice(0, 2).join("")}</span>}</span>
            <span className="text-xs hidden sm:block leading-tight"><b className="block">{me?.name || user.username}</b><span className="text-sub">{me?.role || user.role}</span></span>
            <button className="text-sub hover:text-brand text-xs ml-2 min-h-[44px]" onClick={onOut}>Sign out</button></div>
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

function Login({ onIn }: { onIn: (u: any) => void }) {
  const toast = useToast();
  const [who, setWho] = useState("p.nair");
  const [manual, setManual] = useState(false);
  const [u, setU] = useState("p.nair"); const [p, setP] = useState(PASS["p.nair"]);
  const [busy, setBusy] = useState(false);
  const pick = (user: string) => { setWho(user); setU(user); setP(PASS[user] || ""); };
  const go2 = async () => {
    setBusy(true);
    try { const r = await authApi.login(u, p, "corp"); setToken(r.token);
      if (r.mfa_required) { toast("This account needs a second login step, which the demo does not provide. Pick another person.", "err"); setToken(null); }
      else onIn(await authApi.me());
    } catch (e: any) { toast(e.message, "err"); setToken(null); } finally { setBusy(false); }
  };
  const sel = PEOPLE.find(x => x.user === who);
  return (
    <div className="min-h-screen flex flex-col">
      <header className="pt-3 px-3"><div className="max-w-[1100px] mx-auto flex items-center gap-3">
        <a href="#/home" className="glass rounded-full h-11 pl-1.5 pr-4 flex items-center gap-2"><span className="w-8 h-8 rounded-full bg-brand text-onbrand grid place-items-center font-semibold">K</span><span className="font-semibold tracking-tight">Kaveri Process Industries</span></a>
        <div className="ml-auto flex gap-2"><button className="btn-emph h-11 hidden sm:inline-flex" onClick={() => go("home")}>Back to home</button><ThemeToggle /></div></div></header>
      <main className="flex-1 max-w-[1100px] w-full mx-auto px-5 py-10">
        <div className="eyebrow">Who is on shift?</div>
        <h1 className="display text-4xl md:text-5xl mt-3">Choose who you are signing in as</h1>
        <p className="text-sub mt-3 max-w-2xl text-lg">Each person has different permissions, so the same plant looks different to an operator, an engineer and an IT administrator.</p>
        <p className="tech max-w-2xl"><span className="text-accent font-semibold">Technically: </span>role-based access control over the plant API; these are the demo accounts seeded in the range, with their passwords pre-filled for the demo.</p>
        <div role="radiogroup" aria-label="Team members" className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-8">
          {PEOPLE.map(pe => (
            <button key={pe.id} role="radio" aria-checked={who === pe.user} onClick={() => pick(pe.user)} title={pe.blocked}
              className={`tile p-4 flex gap-4 items-center text-left transition-all duration-200 cursor-pointer hover:-translate-y-0.5 ${who === pe.user ? "!border-brand ring-2 ring-brand/30" : ""} ${pe.blocked ? "opacity-60" : ""}`}>
              <Figure look={pe.look} size={84} className="shrink-0" />
              <span><b className="block text-[15px]">{pe.name}</b><span className="text-accent text-xs font-semibold">{pe.role}</span><span className="block text-sub text-[13px] mt-1 leading-snug">{pe.blurb}</span></span>
            </button>))}
        </div>
        <div className="tile p-5 mt-6 flex flex-wrap items-center gap-4">
          <div className="grow min-w-[220px]"><div className="lbl">Signing in as</div><div className="font-semibold">{sel ? `${sel.name} (${sel.user})` : u}</div>
            {sel?.blocked && <div className="text-warn text-sm mt-1">{sel.blocked}</div>}</div>
          <button className="btn-primary h-12 px-8" disabled={busy || !!sel?.blocked} onClick={go2}>{busy ? "Signing in…" : "Sign in"}</button>
          <button className="text-sm text-sub hover:text-brand underline min-h-[44px]" onClick={() => setManual(!manual)}>{manual ? "Hide" : "Use another account"}</button>
          {manual && <div className="w-full grid sm:grid-cols-2 gap-3">
            <div><label className="lbl" htmlFor="u">Username</label><input id="u" className="input" value={u} onChange={e => { setU(e.target.value); setWho(""); }} /></div>
            <div><label className="lbl" htmlFor="p">Password</label><input id="p" className="input" type="password" value={p} onChange={e => setP(e.target.value)} onKeyDown={e => e.key === "Enter" && go2()} /></div></div>}
        </div>
      </main>
    </div>
  );
}
