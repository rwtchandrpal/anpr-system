import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Keep the browser's Host header (changeOrigin: false). The API's CSRF check accepts a
      // write when Origin matches Host, so this works on any dev port, not only the one in
      // CORS_ORIGINS. The short form ("/api": url) rewrites Host and every write gets a 403.
      "/api": { target: "http://localhost:8000", changeOrigin: false },
    },
  },
});
