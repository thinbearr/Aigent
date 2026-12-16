/* Shared Tailwind preset: the same names in both consoles, all driven by design/tokens.css. */
const c = (v) => `rgb(var(--${v}) / <alpha-value>)`;
export default {
  theme: {
    extend: {
      colors: {
        canvas: c("bg"), bg: c("bg"), surface: c("surface"), card: c("surface"), tile: c("surface"), surface2: c("surface2"), cream: c("surface2"),
        line: c("line"), line2: c("line2"), ink: c("ink"), sub: c("sub"), faint: c("faint"), slate: c("faint"),
        iris: c("brand"), orange: c("orange"), brand: c("brand"), accent: c("brand"), iris2: c("brand2"), brand2: c("brand2"), accent2: c("brand2"), onbrand: c("on-brand"),
        rose: c("rose"), bad: c("rose"), amber: c("amber"), warn: c("amber"), gold: c("gold"), mint: c("mint"), good: c("mint"), sky: c("sky"), info: c("sky"), crit: c("crit"),
        signal: c("signal"), shell: c("shell"), shell2: c("shell"),
      },
      fontFamily: {
        display: ["var(--font-display)", "ui-rounded", "system-ui", "sans-serif"],
        sans: ["var(--font-body)", "ui-sans-serif", "system-ui", "sans-serif"],
        serif: ["var(--font-display)", "ui-sans-serif", "system-ui", "sans-serif"],
        label: ["var(--font-label)", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'Fira Code'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: { "4xl": "1.75rem" },
      boxShadow: { soft: "var(--shadow)", lift: "var(--shadow)", tile: "var(--shadow)", pop: "0 14px 40px -12px rgba(0,0,0,.6)" },
      keyframes: {
        rise: { "0%": { opacity: "0", transform: "translateY(12px)" }, "100%": { opacity: "1", transform: "translateY(0)" } },
        pop: { "0%": { opacity: "0", transform: "scale(0.96)" }, "100%": { opacity: "1", transform: "scale(1)" } },
        marquee: { "0%": { transform: "translateX(0)" }, "100%": { transform: "translateX(-50%)" } },
        orbit: { "0%": { transform: "rotate(0deg)" }, "100%": { transform: "rotate(360deg)" } },
        breathe: { "0%,100%": { transform: "scale(1)", opacity: "0.85" }, "50%": { transform: "scale(1.08)", opacity: "1" } },
        bob: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-8px)" } },
        blink: { "0%,92%,100%": { transform: "scaleY(1)" }, "96%": { transform: "scaleY(.1)" } },
        spin: { to: { transform: "rotate(360deg)" } },
      },
      animation: { rise: "rise .5s cubic-bezier(.2,.7,.2,1) both", pop: "pop .3s ease both", marquee: "marquee 28s linear infinite", orbit: "orbit 3s linear infinite",
                   breathe: "breathe 2.4s ease-in-out infinite", bob: "bob 5s ease-in-out infinite", blink: "blink 5s infinite", spin: "spin 1s linear infinite" },
    },
  },
};
