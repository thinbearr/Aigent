import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5191,
    proxy: {
      "/api": "http://localhost:8000",
      "^/evidence/": "http://localhost:8000",
      "^/dev/": "http://localhost:8100",
    },
  },
  preview: {
    host: "127.0.0.1",
    port: 5191,
    proxy: {
      "/api": "http://localhost:8000",
      "^/evidence/": "http://localhost:8000",
      "^/dev/": "http://localhost:8100",
    },
  },
});
