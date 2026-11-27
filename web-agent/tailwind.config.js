/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // two26.studio-inspired: warm blush canvas, vermilion accent, warm ink, playful.
        canvas: "#F6E7E2",   // blush background
        cream: "#FBEFEA",    // warm panel tint
        card: "#FFFFFF",     // white card
        line: "#EAD7D0",     // warm border
        ink: "#1B1310",      // warm near-black
        sub: "#6E5D57",      // muted warm text
        faint: "#A2897F",    // faint warm text
        iris: "#E8551F",     // vermilion — the primary accent (kept name for compatibility)
        iris2: "#C8440F",    // vermilion hover
        orange: "#E8551F",
        rose: "#D8381C",     // critical / found
        amber: "#E07A1C",    // high
        gold: "#C2922B",     // medium
        slate: "#8A756C",    // low / neutral
        mint: "#2E8B57",     // secure / passed
        sky: "#3A6CA8",      // info
      },
      fontFamily: {
        display: ["Fredoka", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      borderRadius: { "4xl": "2rem" },
      boxShadow: {
        soft: "0 2px 4px rgba(120,60,30,0.05), 0 18px 40px -22px rgba(120,60,30,0.28)",
        lift: "0 4px 10px rgba(120,60,30,0.08), 0 30px 60px -26px rgba(120,60,30,0.38)",
        pop: "0 10px 0 0 #1B1310",
      },
      keyframes: {
        rise: { "0%": { opacity: "0", transform: "translateY(12px)" }, "100%": { opacity: "1", transform: "translateY(0)" } },
        pop: { "0%": { opacity: "0", transform: "scale(0.96)" }, "100%": { opacity: "1", transform: "scale(1)" } },
        marquee: { "0%": { transform: "translateX(0)" }, "100%": { transform: "translateX(-50%)" } },
        orbit: { "0%": { transform: "rotate(0deg)" }, "100%": { transform: "rotate(360deg)" } },
        breathe: { "0%,100%": { transform: "scale(1)", opacity: "0.85" }, "50%": { transform: "scale(1.08)", opacity: "1" } },
        bob: { "0%,100%": { transform: "translateY(0) rotate(var(--rot,0deg))" }, "50%": { transform: "translateY(-7px) rotate(var(--rot,0deg))" } },
        spin: { to: { transform: "rotate(360deg)" } },
      },
      animation: {
        rise: "rise .55s cubic-bezier(.2,.7,.2,1) both",
        pop: "pop .3s ease both",
        marquee: "marquee 22s linear infinite",
        orbit: "orbit 3s linear infinite",
        breathe: "breathe 2.4s ease-in-out infinite",
        bob: "bob 4s ease-in-out infinite",
        spin: "spin 1s linear infinite",
      },
    },
  },
  plugins: [],
};
