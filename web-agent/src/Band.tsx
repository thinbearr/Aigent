import { Obj } from "./Objects";
import type { Sticker } from "../../design/stickers";

const go = (k: string) => (window.location.hash = `#/${k}`);
/** A full-width colour band for one page: giant ghost word behind, an illustrated object in front, a rotated tag, a round "open" sticker. */
export function Band({ color, light, ghost, tag, title, text, tech, obj, to, cta = "Open", flip }: { color: string; light?: boolean; ghost: string; tag: string; title: string; text: string; tech: string; obj: Sticker; to: string; cta?: string; flip?: boolean }) {
  const fg = light ? "#F8F3EE" : "#1C1B1B";
  return (
    <section className="band" style={{ background: `rgb(var(${color}))`, color: fg }} aria-labelledby={`b-${to}`}>
      <div className="ghost" style={{ fontSize: "clamp(9rem, 30vw, 28rem)", color: fg }} aria-hidden="true">{ghost}</div>
      <div className="relative max-w-[1240px] mx-auto px-5 md:px-8 py-16 md:py-24 min-h-[72vh] grid md:grid-cols-3 items-center gap-8">
        <div className={`${flip ? "md:order-3 md:justify-self-end" : ""}`}><span className="tag-tilt">{tag}</span>
          <h2 id={`b-${to}`} className="text-4xl md:text-6xl mt-6 max-w-[11ch]" style={{ color: fg }}>{title}</h2></div>
        <div className="justify-self-center md:order-2 relative"><Obj name={obj} size={300} float tilt={flip ? 6 : -6} className="max-w-[60vw]" /></div>
        <div className={`${flip ? "md:order-1 md:justify-self-start" : "md:justify-self-end"} md:order-3`}>
          <button className="sticker-btn" style={{ color: fg }} onClick={() => go(to)} aria-label={`${cta}: ${title}`}><span>{cta}<br />→</span></button></div>
      </div>
      <div className="relative max-w-[760px] mx-auto px-6 pb-14 text-center">
        <p className="font-label uppercase tracking-[0.05em] font-semibold text-[1.12rem] leading-snug">{text}</p>
        <p className="mono text-[12px] mt-4 opacity-80 leading-relaxed">Technically: {tech}</p>
      </div>
    </section>
  );
}

export function Marquee({ items }: { items: string[] }) {
  return <div className="marquee" aria-label={items.join(", ")}><div className="marquee-run" aria-hidden="true">{[...items, ...items, ...items].map((t, i) => <span key={i}>{t}</span>)}</div></div>;
}
