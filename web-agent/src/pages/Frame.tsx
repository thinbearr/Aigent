import { useEffect, useState } from "react";
import { Title } from "../ui";
import { Icon } from "../Icons";

/** Shows one of the static pages (digital twin, full results) inside the site, so the navigation and look stay the same. */
export default function Frame({ src, title, sub, tech, kicker }: { src: string; title: string; sub: string; tech: string; kicker: string }) {
  const [h, setH] = useState(() => Math.max(620, window.innerHeight - 220));
  useEffect(() => { const f = () => setH(Math.max(620, window.innerHeight - 220)); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  return (
    <div>
      <Title sub={sub} tech={tech} kicker={kicker}>{title}</Title>
      <div className="flex justify-end mb-2"><a className="pill text-xs hover:border-iris" href={src} target="_blank" rel="noreferrer">Open on its own page <Icon name="ext" size={14} /></a></div>
      <iframe title={title} src={`${src}?embed=1`} className="w-full rounded-4xl border border-line bg-card/60" style={{ height: h }} />
    </div>
  );
}
