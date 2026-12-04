import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Configuro Vite para desarrollar y compilar la interfaz React.
export default defineConfig({
  plugins: [react()],
});
