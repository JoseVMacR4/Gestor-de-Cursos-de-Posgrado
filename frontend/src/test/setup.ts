import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";
import { setupServer } from "msw/node";

export const server = setupServer();
let interceptedFetch: typeof fetch = globalThis.fetch;

// Activo MSW para interceptar las solicitudes HTTP reales que realiza la interfaz.
beforeAll(() => {
  server.listen({ onUnhandledRequest: "error" });

  // En el navegador las rutas relativas funcionan directamente; en jsdom las convierto
  // a una URL local absoluta antes de pasarlas al fetch interceptado por MSW.
  interceptedFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
    const requestUrl = input instanceof Request
      ? input.url
      : input instanceof URL
        ? input.href
        : String(input);
    return interceptedFetch(new URL(requestUrl, "http://localhost"), init);
  }) as typeof fetch;
});

afterEach(() => {
  cleanup();
  server.resetHandlers();
});

afterAll(() => {
  globalThis.fetch = interceptedFetch;
  server.close();
});
