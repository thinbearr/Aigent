/* Hand-built line-art people for the Kaveri plant login, and the CyberArena agent mascot. Pure functions that return SVG text (no imports),
   so both consoles can render them inline and the colours follow the theme (--figure-line / --figure-fill / --figure-skin from tokens.css).
   These are illustrations, not photographs. */
export type Look = {
  skin?: string; hair?: "short" | "side" | "long" | "bun" | "wavy" | "none"; hairColor?: string; glasses?: boolean; beard?: boolean; mustache?: boolean;
  hat?: "hard" | "cap" | "none"; headset?: boolean; shirt?: "stripe" | "plain" | "tie" | "hoodie"; shirtColor?: string; badge?: boolean;
};
const L = "stroke:var(--figure-line);stroke-width:5;stroke-linecap:round;stroke-linejoin:round";
const hairPath: Record<string, string> = {
  short: "M50 92c-4-42 22-62 52-62s56 20 48 62c-10-22-28-30-50-30s-38 8-50 30z",
  side: "M48 96c-8-46 24-68 56-64 34 4 52 28 46 64-6-20-20-34-44-34-26 0-44 12-58 34z",
  long: "M46 110c-14-56 18-82 56-80s70 26 52 82l-6 40-18-50c-18-4-36-18-40-30-8 18-20 30-34 34l-4 50z",
  bun: "M52 90c-4-40 20-58 50-58s54 18 48 58c-10-20-28-28-50-28s-36 8-48 28zM100 14a20 20 0 1 1 0 40 20 20 0 0 1 0-40z",
  wavy: "M44 112c-12-54 14-84 58-82s70 28 52 84c-4-16-8-28-16-34-14 6-32 4-44-6-6 12-14 26-24 30-8 2-18 6-26 8z",
  none: "",
};
export function personSvg(o: Look = {}, size = 200): string {
  const skin = o.skin || "#F2D3BD", hc = o.hairColor || "#1B1B22", shirtColor = o.shirtColor || "#8FA3C8";
  const sid = `s${Math.abs([...JSON.stringify(o)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) | 0, 7))}`;
  const stripes = o.shirt === "stripe";
  const shirt = `<defs><pattern id="${sid}" width="14" height="14" patternUnits="userSpaceOnUse"><rect width="14" height="14" fill="var(--figure-fill)"/><rect y="0" width="14" height="6" fill="var(--figure-line)"/></pattern></defs>
    <path d="M18 240c4-46 32-66 82-66s78 20 82 66z" style="fill:${stripes ? `url(#${sid})` : shirtColor};${L}"/>`;
  const collar = o.shirt === "tie" ? `<path d="M100 176l-10 16 10 8 10-8z" style="fill:#E0523A;${L};stroke-width:4"/><path d="M92 178l8 8 8-8" style="fill:none;${L};stroke-width:4"/>`
    : o.shirt === "hoodie" ? `<path d="M70 178c8 18 52 18 60 0" style="fill:none;${L}"/><path d="M92 196v22M108 196v22" style="${L};stroke-width:4"/>` : `<path d="M82 176c4 14 32 14 36 0" style="fill:none;${L}"/>`;
  const badge = o.badge ? `<path d="M88 186l-6 30M112 186l6 30" style="${L};stroke-width:3"/><rect x="84" y="214" width="32" height="22" rx="4" style="fill:var(--figure-fill);${L};stroke-width:3.5"/>` : "";
  const hat = o.hat === "hard" ? `<path d="M46 80c0-38 24-54 54-54s54 16 54 54z" style="fill:#F5C32C;${L}"/><rect x="38" y="76" width="124" height="12" rx="6" style="fill:#F5C32C;${L}"/><path d="M100 26v50" style="${L};stroke-width:4"/>`
    : o.hat === "cap" ? `<path d="M48 84c0-40 22-54 52-54s54 14 52 54z" style="fill:#3E6FD1;${L}"/><path d="M130 82h48c-4 10-20 12-48 8z" style="fill:#3E6FD1;${L}"/>` : "";
  const hair = o.hat && o.hat !== "none" ? "" : `<path d="${hairPath[o.hair || "short"]}" style="fill:${hc};${L}"/>`;
  const behind = o.hair === "long" && !o.hat ? `<path d="M48 100c-8 40-6 62 4 74l10-12 4-60z M152 100c8 40 6 62-4 74l-10-12-4-60z" style="fill:${hc};${L}"/>` : "";
  const glasses = o.glasses ? `<circle cx="78" cy="106" r="15" style="fill:rgba(255,255,255,.12);${L};stroke-width:4"/><circle cx="122" cy="106" r="15" style="fill:rgba(255,255,255,.12);${L};stroke-width:4"/><path d="M93 106h14" style="${L};stroke-width:4"/>` : "";
  const beard = o.beard ? `<path d="M52 118c2 38 24 54 48 54s46-16 48-54c-10 14-24 22-48 22s-38-8-48-22z" style="fill:${hc};${L}"/>` : "";
  const must = o.mustache ? `<path d="M80 134c8-8 16-6 20 0 4-6 12-8 20 0-8 8-16 4-20-2-4 6-12 10-20 2z" style="fill:${hc};${L};stroke-width:4"/>` : "";
  const headset = o.headset ? `<path d="M48 104c-6-50 24-66 52-66s58 16 52 66" style="fill:none;${L};stroke-width:6"/><rect x="40" y="98" width="14" height="30" rx="6" style="fill:var(--figure-line)"/><rect x="146" y="98" width="14" height="30" rx="6" style="fill:var(--figure-line)"/><path d="M50 126c4 20 30 26 44 22" style="fill:none;${L};stroke-width:4"/>` : "";
  return `<svg viewBox="0 0 200 240" width="${size}" height="${size * 1.2}" xmlns="http://www.w3.org/2000/svg" role="img" focusable="false">
    ${behind}${shirt}${collar}${badge}
    <rect x="86" y="150" width="28" height="30" rx="10" style="fill:${skin};${L}"/>
    <ellipse cx="50" cy="112" rx="8" ry="13" style="fill:${skin};${L}"/><ellipse cx="150" cy="112" rx="8" ry="13" style="fill:${skin};${L}"/>
    <ellipse cx="100" cy="110" rx="50" ry="56" style="fill:${skin};${L}"/>
    ${hair}${hat}${beard}${headset}
    <g class="eyes" style="transform-origin:100px 106px"><ellipse cx="78" cy="106" rx="5" ry="6.5" style="fill:var(--figure-line)"/><ellipse cx="122" cy="106" rx="5" ry="6.5" style="fill:var(--figure-line)"/></g>
    ${glasses}
    <path d="M96 118c-2 6 0 9 4 9" style="fill:none;${L};stroke-width:3.5"/>
    <path d="M82 138c10 10 26 10 36 0" style="fill:none;${L};stroke-width:4.5"/>${must}
  </svg>`;
}
export type Person = { id: string; name: string; role: string; blurb: string; look: Look };
/* The plant's real accounts (see range/kaveri/seed.py). `blocked` = remote account that needs a second login step, which the demo does not provide. */
export const PEOPLE: (Person & { user: string; blocked?: string })[] = [
  { id: "pranav", user: "p.nair", name: "Pranav Nair", role: "Line operator", blurb: "Runs the filling line from the control room screen.", look: { hair: "short", shirt: "stripe" } },
  { id: "sneha", user: "s.iyer", name: "Sneha Iyer", role: "Process engineer", blurb: "Tunes the controller and writes the PLC programs.", blocked: "Signs in from outside the plant, which needs a second login step this demo does not have.", look: { hair: "long", glasses: true, hairColor: "#3A2418", shirt: "hoodie", shirtColor: "#7F9C86", skin: "#D9A988" } },
  { id: "rohan", user: "r.mehta", name: "Rohan Mehta", role: "Maintenance supervisor", blurb: "Approves work orders and signs off changes.", look: { hair: "side", hairColor: "#8A8A93", beard: true, glasses: true, shirt: "tie", shirtColor: "#6D86B8", skin: "#E5BC9A" } },
  { id: "meera", user: "m.rao", name: "Meera Rao", role: "IT administrator", blurb: "Looks after the office network, accounts and servers.", look: { hair: "bun", hairColor: "#20161A", glasses: true, shirt: "plain", shirtColor: "#B58CD0", skin: "#C98F6C" } },
  { id: "ananya", user: "a.kulkarni", name: "Ananya Kulkarni", role: "Production planner", blurb: "Plans batches and orders from the office.", look: { hair: "wavy", hairColor: "#4B2A1B", badge: true, shirt: "plain", shirtColor: "#E8A36A", skin: "#E2B393" } },
  { id: "karthik", user: "k.desai", name: "Karthik Desai", role: "Maintenance technician", blurb: "Fixes machines on the floor and raises work orders.", look: { hat: "hard", mustache: true, hairColor: "#1B1B22", shirt: "plain", shirtColor: "#E58A5A", skin: "#CE9A74" } },
];
/* The CyberArena agent: a friendly watcher with a tuft of hair and a headset, in the same line-art style. */
export function mascotSvg(size = 260): string {
  const L2 = "stroke:var(--figure-line);stroke-width:5;stroke-linecap:round;stroke-linejoin:round";
  return `<svg viewBox="0 0 260 260" width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg" role="img" focusable="false" aria-label="The CyberArena agent, a friendly watcher with a headset">
   <path d="M70 250c4-54 28-76 60-76s56 22 60 76z" style="fill:var(--figure-fill);${L2}"/>
   <path d="M60 130c-10-50 22-86 70-86s80 36 70 86" style="fill:rgb(var(--orange));${L2}"/>
   <path d="M96 52c-8-22 6-38 22-38 4 14 12 22 24 26 14-6 28 0 34 12-14 0-22 4-30 12z" style="fill:var(--figure-line);${L2}"/>
   <ellipse cx="130" cy="136" rx="62" ry="64" style="fill:var(--figure-skin);${L2}"/>
   <path d="M64 130c-6-46 22-76 66-76s72 30 66 76c-14-22-34-28-66-28s-52 6-66 28z" style="fill:rgb(var(--orange));${L2}"/>
   <g class="eyes" style="transform-origin:130px 140px"><ellipse cx="106" cy="142" rx="7" ry="9" style="fill:var(--figure-line)"/><ellipse cx="156" cy="142" rx="7" ry="9" style="fill:var(--figure-line)"/>
   <circle cx="108" cy="139" r="2.5" style="fill:var(--figure-skin)"/><circle cx="158" cy="139" r="2.5" style="fill:var(--figure-skin)"/></g>
   <path d="M112 166c10 9 26 9 36 0" style="fill:none;${L2}"/>
   <rect x="58" y="118" width="14" height="34" rx="7" style="fill:var(--figure-line)"/><rect x="188" y="118" width="14" height="34" rx="7" style="fill:var(--figure-line)"/>
   <path d="M196 150c-2 24-20 30-44 28" style="fill:none;${L2};stroke-width:4"/><circle cx="148" cy="178" r="6" style="fill:var(--figure-line)"/>
   <g style="${L2}"><circle cx="212" cy="204" r="26" style="fill:rgba(255,255,255,.08)"/><path d="M231 223l18 18" style="stroke-width:8"/></g>
  </svg>`;
}
