import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5192,
    proxy: { "^/agent/": "http://localhost:8200" },
  },
  preview: {
    host: "127.0.0.1",
    port: 5192,
    proxy: { "^/agent/": "http://localhost:8200" },
  },
});
