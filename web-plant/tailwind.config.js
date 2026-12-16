import preset from "../design/tailwind.preset.js";
/** @type {import('tailwindcss').Config} */
export default { presets: [preset], content: ["./index.html", "./src/**/*.{ts,tsx}", "../design/**/*.ts"] };
