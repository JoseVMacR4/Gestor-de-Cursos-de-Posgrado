import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Limpio el DOM después de cada prueba para evitar que los casos se afecten entre sí.
afterEach(() => {
  cleanup();
});
