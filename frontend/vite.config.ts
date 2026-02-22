import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Proxy REST calls; WebSocket is handled via direct ws:// URL in the hook
      "/health": "http://localhost:8000",
    },
  },
  // Ensure the AudioWorklet script in /public is served as-is (not bundled)
  publicDir: "public",
});
