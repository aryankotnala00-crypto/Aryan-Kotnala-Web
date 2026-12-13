import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: the browser talks to :5173 only and Vite forwards /api to FastAPI, so cookies stay same-site.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://localhost:8000" } },
  build: { sourcemap: false },
});
