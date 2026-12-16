# Look and feel (one design for everything)

CyberArena (port 5192), the Kaveri plant (5191), the results page and the digital twin share one set of design tokens, with a look per product (`data-product` on the page): **arena** now follows the warm studio look of a snack-brand reference site (dusty terracotta page, off-white outlined bar and cards, charcoal type, condensed uppercase display face Anton with Barlow text, scrolling ticker band, one full-bleed colour band per page with a giant ghost word, an illustrated object and a round sticker button), keeps the falling-log game, and adds real-data charts; **kaveri** follows the Poulo portfolio (graphite, white pills, floating icon pill, rain backdrop, rotating headline, big monochrome line-art portrait, right-hand text list, notice card, edge tab, chat bubble). The layouts and behaviours are recreated with our own drawings and words, with the reference owners' agreement (as told by the project owner); no image files were copied.
Direction: dark glass with a single warm accent and friendly line-art characters, chosen from the two reference sites and checked against the `ui-ux-pro-max` rules (contrast 4.5:1, visible focus, reduced motion, 44px targets, SVG icons not emoji, semantic colour tokens, responsive at 375/768/1024/1440).

| What | Where |
|---|---|
| Colours, light/dark, focus, reduced motion | `design/tokens.css` (RGB variables; dark default; theme switch stored as `ca-theme`) |
| Tailwind names, fonts (Fira Sans, Fira Code), shadows, animations | `design/tailwind.preset.js` (both apps use it) |
| Illustrated people (six Kaveri staff) and the CyberArena mascot | `design/avatars.ts` (inline SVG, themed; illustrations, not photographs) |
| Design-system record from the skill | `design-system/cyberarena/MASTER.md` |

**Pages, agent site:** Home, See it work, Live, Your logs, Digital twin, Proof, Results, How it works (hash routes `#/home`, `#/try`, `#/live`, `#/logs`, `#/twin`, `#/proof`, `#/results`, `#/about`). The twin and results pages open inside the site (same navigation) and on their own.
**Pages, Kaveri:** Home, About the plant, Sign in (choose a person), then Operations, Range Control, About (`#/home`, `#/about`, `#/login`, `#/ops`, `#/range`).
**Wording rule:** every page says it in plain language first, then adds a short mono "Technically:" line for experts.

Rebuild after editing: `cd web-agent && npm run build` and `cd web-plant && npm run build`. The twin and results pages are regenerated from `design/tokens.css` on every `cyberarena demo up` (or run `scripts/export_twin_data.py` / `cyberarena summary`).
Fonts load from Google Fonts when online and fall back to the system fonts offline. The characters are drawn in code, so no image files or downloads are needed.

**Objects and charts (CyberArena).** `design/stickers.ts` draws ten illustrated objects (shield, magnifier, ticket, padlock, controller, tank, bell, bottle, gauge, chart) in code; `web-agent/src/Charts.tsx` has the grouped bars, donut, engine-by-set heat grid, alert timeline, confusion tiles and count-up numbers. The charts read `web-agent/public/data/merge.json` and `dual.json`, which `cyberarena summary` writes from the result folders (so they refresh on every `demo up`). Every value is also printed as text; colour is never the only signal.
