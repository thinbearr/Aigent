import { useEffect, useState } from "react";
import { api, usePoll } from "./lib";
import About from "./pages/About";
import Demo from "./pages/Demo";
import Live from "./pages/Live";
import Logs from "./pages/Logs";
import Proof from "./pages/Proof";

const PAGES = [["try", "See it work", Demo], ["live", "Live", Live], ["logs", "Check your logs", Logs], ["proof", "Proof", Proof], ["about", "How it works", About]] as const;
type Key = (typeof PAGES)[number][0];

const fromHash = (): Key => (PAGES.find(([k]) => `#/${k}` === window.location.hash)?.[0] ?? "try") as Key;

function AiMode() {
  const { data, error } = usePoll(() => api("/agent/hybrid/mode"), 5000);
  const [busy, setBusy] = useState(false);
  if (!data || error) return null;
  const off = data.mode === "off";
  const flip = async () => { setBusy(true); try { await api("/agent/hybrid/mode", { method: "POST", body: { mode: off ? "hybrid" : "off" } }); } finally { setBusy(false); } };
  return (
    <button onClick={flip} disabled={busy || (off && !data.key_configured)} title={data.note}
      className={`px-3 h-9 rounded-full text-xs font-semibold border ${off ? "border-ink/20 text-sub" : "border-iris/40 bg-iris/10 text-iris"}`}>
      AI helper: {off ? "off (no API calls)" : data.will_call_ai ? "on (hybrid)" : "on, no key"}
    </button>
  );
}

export default function App() {
  const [page, setPage] = useState<Key>(fromHash());
  useEffect(() => { const f = () => setPage(fromHash()); window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  const Page = PAGES.find(([k]) => k === page)![2];
  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 bg-canvas/85 backdrop-blur border-b border-ink/10">
        <div className="max-w-[1100px] mx-auto px-5 h-16 flex items-center gap-4">
          <a href="#/try" className="flex items-center gap-2.5"><span className="w-9 h-9 rounded-full bg-iris text-white grid place-items-center font-display font-bold">◆</span>
            <span className="font-display font-semibold text-xl tracking-tight">Cyber<span className="text-iris">Arena</span></span></a>
          <div className="ml-auto"><AiMode /></div>
          <nav className="flex gap-1">{PAGES.map(([k, label]) => (
            <a key={k} href={`#/${k}`} className={`px-3.5 h-9 inline-flex items-center rounded-full text-sm font-semibold transition-colors ${page === k ? "bg-ink text-canvas" : "text-sub hover:text-ink"}`}>{label}</a>))}</nav>
        </div>
      </header>
      <main className="flex-1 max-w-[1100px] w-full mx-auto px-5 py-8"><Page /></main>
      <footer className="border-t border-ink/10 text-xs text-sub"><div className="max-w-[1100px] mx-auto px-5 py-4">Read-only assistant · simulated plant and recorded lab data · not yet tested on a live factory · a student project</div></footer>
    </div>
  );
}
