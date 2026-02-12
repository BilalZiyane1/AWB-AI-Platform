import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/chat": "http://localhost:8000",
      "/health": "http://localhost:8000",
      "/analyze-loan": "http://localhost:8000",
      "/audit-logs": "http://localhost:8000",
    },
  },
});
