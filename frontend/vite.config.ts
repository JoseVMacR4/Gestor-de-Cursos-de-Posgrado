import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Configuro Vite para desarrollar y compilar la interfaz React.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        configure: (proxy) => {
          proxy.on("proxyReq", (_proxyReq, req) => {
            if (req.headers.origin) {
              req.headers.origin = "http://127.0.0.1:8000";
            }
          });
        },
      },
    },
  },
});
