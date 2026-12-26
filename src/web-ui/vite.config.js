import { resolve } from "node:path";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig({
  appType: "mpa",
  plugins: [vue()],
  server: {
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: {
    rollupOptions: {
      input: ["index.html", "tasks.html", "torrent-details.html", "logs.html", "settings.html"].map(
        page => resolve(import.meta.dirname, page),
      ),
    },
  },
});
