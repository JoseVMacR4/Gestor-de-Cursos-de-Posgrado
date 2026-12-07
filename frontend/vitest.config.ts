import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Mantengo Vitest alineado con la configuración de Vite y React del proyecto.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    clearMocks: true,
    restoreMocks: true,
  },
});
