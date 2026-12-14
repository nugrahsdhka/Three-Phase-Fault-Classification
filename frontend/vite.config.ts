import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react(), tailwindcss()],
    server: {
      // Saat pengembangan, /api diteruskan ke backend sehingga tetap satu origin.
      // changeOrigin false: backend membandingkan Origin dengan Host.
      proxy: {
        "/api": { target: env.API_PROXY_TARGET || "http://localhost:8000", changeOrigin: false },
      },
    },
  };
});
