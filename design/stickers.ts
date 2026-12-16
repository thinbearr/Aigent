/* Illustrated objects for the CyberArena site: flat shapes with soft gradients, drawn in code (no image files). Pure functions returning SVG text. */
let n = 0;
const G = (id: string, a: string, b: string) => `<linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
const O = "stroke:#1C1B1B;stroke-width:4;stroke-linejoin:round;stroke-linecap:round";
export type Sticker = "shield" | "magnifier" | "ticket" | "lock" | "plc" | "tank" | "bell" | "bottle" | "gauge" | "chart";
export function sticker(name: Sticker, size = 160): string {
  const k = `g${n++}`;
  const body: Record<Sticker, string> = {
    shield: `<defs>${G(k, "#FF9A62", "#D93A2B")}</defs>
      <path d="M100 18l66 24v54c0 44-28 76-66 90-38-14-66-46-66-90V42z" style="fill:url(#${k});${O}"/>
      <path d="M100 30l54 20v46c0 36-22 62-54 76z" style="fill:#fff;opacity:.16"/>
      <path d="M68 100l24 24 42-48" style="fill:none;stroke:#fff;stroke-width:14;stroke-linecap:round;stroke-linejoin:round"/>`,
    magnifier: `<defs>${G(k, "#CFEAF2", "#6FA7C0")}</defs>
      <path d="M126 126l46 46" style="${O};stroke-width:16"/><path d="M126 126l46 46" style="stroke:#E86A21;stroke-width:9;stroke-linecap:round"/>
      <circle cx="84" cy="84" r="56" style="fill:url(#${k});${O};stroke-width:8"/><path d="M52 70a36 36 0 0 1 28-28" style="fill:none;stroke:#fff;stroke-width:8;stroke-linecap:round;opacity:.85"/>
      <path d="M62 98l14 8 20-26 10 10" style="fill:none;stroke:#1C1B1B;stroke-width:5;stroke-linecap:round;stroke-linejoin:round;opacity:.7"/>`,
    ticket: `<defs>${G(k, "#FFFDF6", "#EADFC8")}</defs>
      <path d="M40 24h120v152l-12-8-12 8-12-8-12 8-12-8-12 8-12-8-12 8z" style="fill:url(#${k});${O}" transform="rotate(-4 100 100)"/>
      <g style="stroke:#1C1B1B;stroke-width:5;stroke-linecap:round" transform="rotate(-4 100 100)"><path d="M62 54h76M62 76h60M62 98h72"/></g>
      <g transform="rotate(-14 136 132)"><circle cx="136" cy="132" r="30" style="fill:none;stroke:#2E7D5B;stroke-width:5"/><path d="M122 132l10 10 18-22" style="fill:none;stroke:#2E7D5B;stroke-width:7;stroke-linecap:round;stroke-linejoin:round"/></g>`,
    lock: `<defs>${G(k, "#FFD36A", "#E39A1C")}</defs>
      <path d="M62 90V66a38 38 0 0 1 76 0v24" style="fill:none;stroke:#1C1B1B;stroke-width:20;stroke-linecap:round"/><path d="M62 90V66a38 38 0 0 1 76 0v24" style="fill:none;stroke:#C9CED6;stroke-width:11;stroke-linecap:round"/>
      <rect x="34" y="86" width="132" height="92" rx="18" style="fill:url(#${k});${O}"/><circle cx="100" cy="124" r="13" style="fill:#1C1B1B"/><path d="M100 128v24" style="stroke:#1C1B1B;stroke-width:10;stroke-linecap:round"/><path d="M46 98h40" style="stroke:#fff;stroke-width:6;stroke-linecap:round;opacity:.5"/>`,
    plc: `<defs>${G(k, "#8FA6C8", "#4C6592")}</defs>
      <rect x="22" y="40" width="156" height="120" rx="14" style="fill:url(#${k});${O}"/><rect x="38" y="56" width="70" height="40" rx="6" style="fill:#12202E;${O};stroke-width:3"/>
      <path d="M46 84l12-10 10 6 12-14 14 8" style="fill:none;stroke:#7EE0A8;stroke-width:4;stroke-linecap:round;stroke-linejoin:round"/>
      <circle cx="132" cy="66" r="7" style="fill:#7EE0A8;${O};stroke-width:2.5"/><circle cx="154" cy="66" r="7" style="fill:#FFB04A;${O};stroke-width:2.5"/><circle cx="132" cy="88" r="7" style="fill:#E4E8EE;${O};stroke-width:2.5"/><circle cx="154" cy="88" r="7" style="fill:#E4E8EE;${O};stroke-width:2.5"/>
      <g style="${O};stroke-width:3;fill:#E4E8EE"><rect x="38" y="118" width="18" height="30" rx="3"/><rect x="62" y="118" width="18" height="30" rx="3"/><rect x="86" y="118" width="18" height="30" rx="3"/><rect x="110" y="118" width="18" height="30" rx="3"/><rect x="134" y="118" width="18" height="30" rx="3"/></g>`,
    tank: `<defs>${G(k, "#7FD0C7", "#2E7D78")}<clipPath id="${k}c"><path d="M46 52h108v100c0 14-24 22-54 22s-54-8-54-22z"/></clipPath></defs>
      <ellipse cx="100" cy="52" rx="54" ry="16" style="fill:#CFE9E6;${O}"/><path d="M46 52h108v100c0 14-24 22-54 22s-54-8-54-22z" style="fill:#EEF7F6;${O}"/>
      <g clip-path="url(#${k}c)"><path d="M40 100q15-10 30 0t30 0t30 0t30 0V190H40z" style="fill:url(#${k})"/></g>
      <path d="M46 52h108v100c0 14-24 22-54 22s-54-8-54-22z" style="fill:none;${O}"/><path d="M60 70v70" style="stroke:#fff;stroke-width:6;stroke-linecap:round;opacity:.6"/>
      <circle cx="100" cy="24" r="14" style="fill:#fff;${O}"/><path d="M100 24l6-8" style="stroke:#D93A2B;stroke-width:4;stroke-linecap:round"/><path d="M100 38v0" style="${O}"/>`,
    bell: `<defs>${G(k, "#FF8A6B", "#C8321F")}</defs>
      <path d="M100 26a10 10 0 0 1 10 10c32 8 46 36 46 66 0 18 8 26 16 34H28c8-8 16-16 16-34 0-30 14-58 46-66a10 10 0 0 1 10-10z" style="fill:url(#${k});${O}"/>
      <path d="M62 62c-10 10-14 26-14 44" style="fill:none;stroke:#fff;stroke-width:7;stroke-linecap:round;opacity:.5"/><path d="M80 142a20 20 0 0 0 40 0" style="fill:#FFD36A;${O}"/>
      <path d="M156 40l14-10M164 62l16-4M44 40L30 30M36 62l-16-4" style="stroke:#1C1B1B;stroke-width:5;stroke-linecap:round"/>`,
    bottle: `<defs>${G(k, "#F2A33A", "#B6600F")}</defs>
      <path d="M84 18h32v34c0 14 26 26 26 54v66c0 14-8 22-22 22H80c-14 0-22-8-22-22v-66c0-28 26-40 26-54z" style="fill:url(#${k});${O}"/>
      <rect x="82" y="10" width="36" height="14" rx="4" style="fill:#1C1B1B"/><rect x="58" y="104" width="84" height="54" style="fill:#F6EFE2;${O};stroke-width:3"/>
      <path d="M72 122h56M72 138h40" style="stroke:#1C1B1B;stroke-width:5;stroke-linecap:round"/><path d="M70 60c0 10-6 14-6 30" style="fill:none;stroke:#fff;stroke-width:6;stroke-linecap:round;opacity:.45"/>`,
    gauge: `<defs>${G(k, "#FFFDF6", "#E8DFCB")}</defs>
      <circle cx="100" cy="104" r="78" style="fill:url(#${k});${O};stroke-width:6"/>
      <path d="M44 132a60 60 0 0 1 112 0" style="fill:none;stroke:#2E7D5B;stroke-width:12;stroke-linecap:round"/><path d="M140 80a60 60 0 0 1 16 52" style="fill:none;stroke:#D93A2B;stroke-width:12;stroke-linecap:round"/><path d="M80 52a60 60 0 0 1 48 6" style="fill:none;stroke:#E6A12B;stroke-width:12;stroke-linecap:round"/>
      <path d="M100 108l34-28" style="stroke:#1C1B1B;stroke-width:7;stroke-linecap:round"/><circle cx="100" cy="108" r="10" style="fill:#1C1B1B"/>`,
    chart: `<defs>${G(k, "#FFFDF6", "#E8DFCB")}</defs>
      <rect x="22" y="26" width="156" height="148" rx="16" style="fill:url(#${k});${O}"/>
      <rect x="44" y="108" width="20" height="46" rx="3" style="fill:#E86A21;${O};stroke-width:3"/><rect x="76" y="78" width="20" height="76" rx="3" style="fill:#2E7D78;${O};stroke-width:3"/><rect x="108" y="56" width="20" height="98" rx="3" style="fill:#D93A2B;${O};stroke-width:3"/><rect x="140" y="92" width="20" height="62" rx="3" style="fill:#E6A12B;${O};stroke-width:3"/>`,
  };
  return `<svg viewBox="0 0 200 200" width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">${body[name]}</svg>`;
}
