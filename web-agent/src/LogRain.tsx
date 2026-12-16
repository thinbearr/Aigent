import { useEffect, useRef, useState } from "react";
import { mascotSvg } from "../../design/avatars";

/* "Log rain": log lines fall like letters in the reference lab. Drag the agent (or use the arrow keys) to catch the suspicious ones;
   touching a normal line counts as a false alarm; a suspicious line that reaches the ground is a miss. A small, honest picture of triage. */
const NORMAL = ["login ok", "poll PLC", "backup done", "WO-1042 approved", "report viewed", "alarm ack", "shift start", "login ok"];
const BAD = ["SIS bypass", "setpoint=98", "no work order", "new IP 203.0.113.7", "default password", "logic download"];
type Drop = { id: number; x: number; y: number; v: number; text: string; bad: boolean; done?: "caught" | "false" | "missed" | "passed" };

export default function LogRain() {
  const ref = useRef<HTMLDivElement>(null);
  const [score, setScore] = useState({ caught: 0, false_: 0, missed: 0 });
  const [running, setRunning] = useState(true);
  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const st = useRef({ x: 0.5, drops: [] as Drop[], id: 0, last: 0, acc: 0, W: 800, H: 460, score: { caught: 0, false_: 0, missed: 0 } });
  const cv = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const el = ref.current!, c = cv.current!, ctx = c.getContext("2d")!;
    const S = st.current;
    const fit = () => { const r = el.getBoundingClientRect(); const d = Math.min(2, window.devicePixelRatio || 1); S.W = r.width; S.H = r.height; c.width = r.width * d; c.height = r.height * d; ctx.setTransform(d, 0, 0, d, 0, 0); };
    fit(); const ro = new ResizeObserver(fit); ro.observe(el);
    const col = (n: string) => `rgb(${getComputedStyle(document.documentElement).getPropertyValue("--" + n).trim()})`;
    const move = (e: PointerEvent) => { const r = el.getBoundingClientRect(); S.x = Math.max(0.06, Math.min(0.94, (e.clientX - r.left) / r.width)); };
    const key = (e: KeyboardEvent) => { if (e.key === "ArrowLeft") S.x = Math.max(0.06, S.x - 0.05); if (e.key === "ArrowRight") S.x = Math.min(0.94, S.x + 0.05); };
    el.addEventListener("pointermove", move); el.addEventListener("keydown", key);
    let raf = 0;
    const draw = (t: number) => {
      raf = requestAnimationFrame(draw);
      const dt = Math.min(0.05, (t - (S.last || t)) / 1000); S.last = t;
      ctx.clearRect(0, 0, S.W, S.H);
      if (running && !reduce) {
        S.acc += dt;
        if (S.acc > 0.42) { S.acc = 0; const bad = Math.random() < 0.38; const pool = bad ? BAD : NORMAL; S.drops.push({ id: S.id++, x: 0.08 + Math.random() * 0.84, y: -20, v: 90 + Math.random() * 90, text: pool[(Math.random() * pool.length) | 0], bad }); }
        const ax = S.x * S.W, ay = S.H - 96;
        for (const d of S.drops) {
          if (d.done) continue;
          d.y += d.v * dt;
          const dx = Math.abs(d.x * S.W - ax);
          if (d.y > ay - 40 && d.y < ay + 20 && dx < 62) { d.done = d.bad ? "caught" : "false"; d.y = ay - 40; if (d.bad) S.score.caught++; else S.score.false_++; setScore({ ...S.score }); }
          else if (d.y > S.H - 18) { d.done = d.bad ? "missed" : "passed"; if (d.bad) { S.score.missed++; setScore({ ...S.score }); } }
        }
        S.drops = S.drops.filter(d => d.y < S.H + 10 && !(d.done && d.done !== "caught" && d.done !== "false" && d.y > S.H));
      }
      ctx.font = '600 13px "Fira Code", monospace'; ctx.textAlign = "center";
      for (const d of S.drops) {
        const a = d.done === "passed" ? 0.25 : 1;
        ctx.globalAlpha = a; ctx.fillStyle = d.done === "false" ? col("amber") : d.bad ? col("rose") : col("sub");
        ctx.fillText(d.text, d.x * S.W, d.y);
        if (d.done === "caught") { ctx.fillStyle = col("mint"); ctx.fillText("caught", d.x * S.W, d.y - 16); }
        if (d.done === "false") { ctx.fillStyle = col("amber"); ctx.fillText("false alarm", d.x * S.W, d.y - 16); }
        if (d.done === "missed") { ctx.fillStyle = col("rose"); ctx.fillText("missed!", d.x * S.W, S.H - 26); }
      }
      ctx.globalAlpha = 1;
    };
    raf = requestAnimationFrame(draw);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); el.removeEventListener("pointermove", move); el.removeEventListener("keydown", key); };
  }, [running, reduce]);

  const agentX = `${st.current.x * 100}%`;
  return (
    <div>
      <div ref={ref} tabIndex={0} role="application" aria-label="Log rain game. Move the pointer or use the left and right arrow keys to move the agent and catch suspicious log lines."
        className="relative h-[460px] rounded-[2.5rem] border border-line bg-bg overflow-hidden cursor-ew-resize touch-pan-y focus-visible:ring-2 focus-visible:ring-iris">
        <canvas ref={cv} className="absolute inset-0 w-full h-full" aria-hidden="true" />
        <AgentSprite xRef={st} />
        <div className="absolute bottom-3 left-0 right-0 text-center text-sm text-sub pointer-events-none">{reduce ? "Animation is off (reduced motion). Press Start to try it." : "Move to catch the suspicious lines. Leave the normal ones alone."}</div>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-8 gap-y-2">
        <Stat n={score.caught} label="attacks caught" tone="text-mint" /><Stat n={score.false_} label="false alarms" tone="text-amber" /><Stat n={score.missed} label="attacks missed" tone="text-rose" />
        <button className="btn-soft px-5 ml-auto" onClick={() => setRunning(r => !r)}>{running && !reduce ? "Pause" : "Start"}</button>
      </div>
    </div>
  );
}
const Stat = ({ n, label, tone }: { n: number; label: string; tone: string }) => <div><span className={`font-display font-semibold text-3xl ${tone}`}>{n}</span> <span className="text-sub text-sm">{label}</span></div>;

/* The agent sprite follows the same x as the game state, updated by animation frame (kept outside React state to stay smooth). */
function AgentSprite({ xRef }: { xRef: React.MutableRefObject<{ x: number }> }) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => { let r = 0; const f = () => { r = requestAnimationFrame(f); if (el.current) el.current.style.left = `${xRef.current.x * 100}%`; }; r = requestAnimationFrame(f); return () => cancelAnimationFrame(r); }, [xRef]);
  return <div ref={el} className="figure absolute bottom-10 -translate-x-1/2 w-[130px] pointer-events-none" style={{ left: "50%" }} dangerouslySetInnerHTML={{ __html: mascotSvg(130) }} />;
}
