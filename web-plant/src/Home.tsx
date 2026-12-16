import { useEffect, useRef, useState } from "react";
import { PEOPLE, personSvg, type Look } from "../../design/avatars";

/* Home page in the style of the dark portfolio reference: rain backdrop, floating icon pill, rotating headline, big line-art portrait,
   a text list on the right, a notice card, an edge tab and a small chat bubble. All artwork and words are ours. */
const PHRASES = ["A pretend factory.", "Real controls, real physics.", "Built to be tested.", "Safe to break into."];
const ITEMS: { who: string; title: string; body: string }[] = [
  { who: "pranav", title: "Hi, this is Kaveri", body: "A practice plant for CyberArena. It bottles drinks on Line 2, and everything on screen behaves like the real thing." },
  { who: "rohan", title: "A factory to practise on", body: "Eleven deliberate security flaws can be switched on and off, so a security assistant can be tried out safely." },
  { who: "meera", title: "People, roles and rules", body: "Six staff sign in with different permissions. The same plant looks different to an operator, an engineer and an IT administrator." },
];
const FAQ: [string, string][] = [
  ["Is this a real factory?", "No. It is a simulation: a Python model of a tank, heater and conveyor, optionally driven by a real OpenPLC controller. Nothing here is connected to real equipment."],
  ["Who can sign in?", "Six demo staff. Pick one on the sign-in page; their demo passwords are filled in for you."],
  ["What is it for?", "To give the CyberArena agent realistic incidents to investigate, such as an unapproved change or an attack hidden inside maintenance."],
];

function Rain() {
  const c = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const cv = c.current!, ctx = cv.getContext("2d")!;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let W = 0, H = 0, raf = 0; const drops = Array.from({ length: 70 }, () => ({ x: Math.random(), y: Math.random(), l: 8 + Math.random() * 18, v: 0.25 + Math.random() * 0.5 }));
    const fit = () => { W = cv.width = innerWidth; H = cv.height = innerHeight; }; fit(); addEventListener("resize", fit);
    const tick = () => {
      raf = requestAnimationFrame(tick); ctx.clearRect(0, 0, W, H);
      const dark = document.documentElement.dataset.theme !== "light"; ctx.strokeStyle = dark ? "rgba(255,255,255,.16)" : "rgba(0,0,0,.14)"; ctx.lineWidth = 1;
      for (const d of drops) { d.y += d.v * 0.012; if (d.y > 1.05) { d.y = -0.05; d.x = Math.random(); } ctx.beginPath(); ctx.moveTo(d.x * W, d.y * H); ctx.lineTo(d.x * W - 2, d.y * H + d.l); ctx.stroke(); }
    };
    tick(); return () => { cancelAnimationFrame(raf); removeEventListener("resize", fit); };
  }, []);
  return <canvas ref={c} aria-hidden="true" className="fixed inset-0 -z-10 pointer-events-none" />;
}

function Portrait({ look, size }: { look: Look; size: number }) {
  return <div className="figure mx-auto transition-all duration-500" style={{ width: size, filter: "drop-shadow(0 0 1.5px rgb(var(--ink))) drop-shadow(0 0 1.5px rgb(var(--ink)))" }} dangerouslySetInnerHTML={{ __html: personSvg(look, size) }} />;
}

export default function Home({ go }: { go: (r: any) => void }) {
  const [phrase, setPhrase] = useState(0);
  const [active, setActive] = useState(0);
  const [notice, setNotice] = useState(() => { try { return localStorage.getItem("kv-notice") !== "1"; } catch { return true; } });
  const [chat, setChat] = useState(false);
  const [faq, setFaq] = useState(0);
  useEffect(() => { const t = setInterval(() => setPhrase(p => (p + 1) % PHRASES.length), 3200); return () => clearInterval(t); }, []);
  const who = PEOPLE.find(p => p.id === ITEMS[active].who)!;
  const mono: Look = { ...who.look, skin: "#F6F4F0", hairColor: "#0E0E10", shirt: active === 0 ? "stripe" : who.look.shirt, shirtColor: "#D9D9D6" };
  return (
    <div className="relative min-h-[calc(100vh-76px)]">
      <Rain />
      <div className="max-w-[1320px] mx-auto px-5 md:px-10 min-h-[calc(100vh-110px)] grid lg:grid-cols-[1fr_minmax(320px,520px)_1fr] items-center gap-6 py-8">
        <div className="relative lg:pl-10 order-2 lg:order-1">
          <div className="hidden lg:flex flex-col gap-3 absolute left-0 top-1/2 -translate-y-1/2" aria-hidden="true">{[0, 1, 2, 3, 4].map(i => <span key={i} className={`h-px bg-ink ${i === 0 ? "w-8" : "w-4 opacity-50"}`} />)}</div>
          <div className="eyebrow mb-3">Kaveri Process Industries · Line 2</div>
          <h1 className="font-display font-semibold tracking-[-0.03em] leading-[1.02] text-4xl md:text-6xl min-h-[2.1em]" aria-live="polite">
            <span key={phrase} className="inline-block animate-[rise_.7s_ease_both]">{PHRASES[phrase]}</span></h1>
          <p className="text-sub mt-4 max-w-[34ch] text-[15px] leading-relaxed">Plant control for a bottling line, built so a security assistant can be tested on it.</p>
          <p className="tech max-w-[34ch]"><span className="text-ink font-semibold">Technically: </span>SCADA/HMI simulation with a PLC, a safety system and 11 switchable breach points.</p>
          <div className="flex gap-3 mt-7">
            <button className="btn-default h-11 px-5 bg-surface" onClick={() => go("about")}>About the plant</button>
            <button className="btn-emph h-11 px-5" onClick={() => go("login")}>Sign in <span aria-hidden>↗</span></button>
          </div>
        </div>

        <div className="order-1 lg:order-2 relative"><div className="absolute inset-x-6 top-1/3 bottom-0 -z-10 rounded-full bg-ink/5 blur-3xl" /><Portrait look={mono} size={460} />
          <div className="text-center mt-2 text-sm text-sub"><b className="text-ink">{who.name}</b> · {who.role}</div></div>

        <ul className="order-3 space-y-5 lg:pl-8 max-w-[36ch]">
          {ITEMS.map((it, i) => (
            <li key={it.title}><button onClick={() => setActive(i)} aria-expanded={active === i} className={`text-left transition-colors cursor-pointer min-h-[44px] ${active === i ? "text-ink" : "text-faint hover:text-sub"}`}>
              <span className="block font-medium">{it.title}</span></button>
              <p className={`text-[15px] leading-relaxed transition-all duration-500 overflow-hidden ${active === i ? "max-h-40 opacity-100 mt-1 text-sub" : "max-h-0 opacity-0"}`}>{it.body}</p></li>))}
        </ul>
      </div>

      {notice && (
        <div role="region" aria-label="Notice" className="fixed left-4 bottom-4 z-30 glass rounded-3xl p-5 w-[min(330px,calc(100vw-2rem))] animate-rise">
          <div className="font-semibold text-sm">Simulation notice</div>
          <p className="text-sub text-sm mt-1.5 leading-snug">This is a simulated plant for testing. Nothing here is connected to real equipment, and no personal data is collected.</p>
          <div className="flex gap-2 justify-end mt-4"><button className="btn-default h-10 px-5" onClick={() => go("about")}>Learn more</button>
            <button className="btn-primary h-10 px-5" onClick={() => { setNotice(false); try { localStorage.setItem("kv-notice", "1"); } catch {} }}>Got it</button></div>
        </div>)}

      <div className="hidden md:flex fixed right-0 top-1/3 z-30 bg-ink text-bg rounded-l-xl flex-col items-center py-4 px-2 gap-3 shadow-pop" aria-label="Project tag">
        <span className="font-display font-bold text-lg leading-none">K.</span><span className="text-[11px] font-semibold tracking-wider" style={{ writingMode: "vertical-rl" }}>RVCE · EL 2026</span></div>

      <button onClick={() => setChat(c => !c)} aria-label="Ask about Kaveri" aria-expanded={chat} className="fixed right-4 bottom-4 z-30 w-12 h-12 rounded-full glass grid place-items-center hover:border-ink cursor-pointer">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /></svg></button>
      {chat && (
        <div role="dialog" aria-label="Ask about Kaveri" className="fixed right-4 bottom-20 z-30 glass rounded-3xl p-4 w-[min(340px,calc(100vw-2rem))] animate-pop">
          <div className="font-semibold text-sm mb-2">Ask about Kaveri</div>
          <div className="flex flex-wrap gap-1.5 mb-3">{FAQ.map(([q], i) => <button key={q} onClick={() => setFaq(i)} className={`text-xs px-3 py-1.5 rounded-full border cursor-pointer ${faq === i ? "bg-ink text-bg border-ink" : "border-line2 text-sub hover:text-ink"}`}>{q}</button>)}</div>
          <p className="text-sm text-sub leading-relaxed">{FAQ[faq][1]}</p>
        </div>)}
    </div>
  );
}
