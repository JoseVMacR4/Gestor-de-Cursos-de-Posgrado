import { setupServer } from "msw/node";

// Comparto un servidor MSW para interceptar las llamadas HTTP en las pruebas.
export const server = setupServer();
