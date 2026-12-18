import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { delay, http, HttpResponse } from "msw";
import App from "../App";
import { server } from "./setup";

type AuthStatus = {
  setup_required: boolean;
  authenticated: boolean;
  username: string | null;
};

const authenticatedStatus: AuthStatus = {
  setup_required: false,
  authenticated: true,
  username: "admin",
};

const unauthenticatedStatus: AuthStatus = {
  setup_required: false,
  authenticated: false,
  username: null,
};

function makePositions(startId: number, occupiedId?: number, closedId?: number, numberOffset = 0) {
  return Array.from({ length: 25 }, (_, index) => ({
    id: startId + index,
    number: index + 1 + numberOffset,
    occupied: startId + index === occupiedId,
    closed: closedId !== undefined && startId + index >= closedId,
  }));
}

const physicalBooks = [
  {
    id: 1,
    year: 2025,
    volumes: [
      {
        id: 11,
        number: 1,
        folios: [
          { id: 111, number: 1, side: "FOLIO", label: "Folio 1", positions: makePositions(1, 1, 3) },
          { id: 112, number: 1, side: "VUELTA", label: "Folio 1 vuelta", positions: makePositions(101, undefined, undefined, 25) },
        ],
      },
      {
        id: 12,
        number: 2,
        folios: [
          { id: 121, number: 1, side: "FOLIO", label: "Folio 1", positions: makePositions(201) },
          { id: 122, number: 1, side: "VUELTA", label: "Folio 1 vuelta", positions: makePositions(226, undefined, undefined, 25) },
        ],
      },
    ],
  },
  {
    id: 2,
    year: 2026,
    volumes: [
      {
        id: 21,
        number: 1,
        folios: [
          { id: 211, number: 1, side: "FOLIO", label: "Folio 1", positions: makePositions(301) },
          { id: 212, number: 1, side: "VUELTA", label: "Folio 1 vuelta", positions: makePositions(326, undefined, undefined, 25) },
        ],
      },
      {
        id: 22,
        number: 2,
        folios: [
          { id: 221, number: 1, side: "FOLIO", label: "Folio 1", positions: makePositions(401) },
          { id: 222, number: 1, side: "VUELTA", label: "Folio 1 vuelta", positions: makePositions(426, undefined, undefined, 25) },
        ],
      },
    ],
  },
];

const occupiedPosition = {
  id: 1,
  occupied: true,
  closed: false,
  person: {
    full_name: "Ana Pérez",
    type: "TEACHER",
    sequence_number: 1,
  },
  report: {
    title: "Actividad de posgrado de prueba",
    academic_year: "2025-2026",
  },
  location: {
    book_year: 2025,
    volume_number: 1,
    folio_number: 1,
    folio_side: "FOLIO",
    position_number: 1,
  },
};

type FetchSpy = { mock: { calls: Array<[RequestInfo | URL, RequestInit?]> } };
let fetchMock: FetchSpy;

const api = "http://localhost";

function installApiHandlers(initialStatus: AuthStatus = authenticatedStatus) {
  server.use(
    http.get(`${api}/api/auth/status`, () => HttpResponse.json(initialStatus)),
    http.post(`${api}/api/auth/login`, () => HttpResponse.json({ authenticated: true, username: "admin" })),
    http.post(`${api}/api/auth/setup`, () => HttpResponse.json({ username: "admin", recovery_code: "CODIGO-PRUEBA" })),
    http.post(`${api}/api/auth/recover`, () => HttpResponse.json({
      message: "La contraseña se restableció correctamente.",
      recovery_code: "CODIGO-RENOVADO",
    })),
    http.post(`${api}/api/auth/logout`, () => HttpResponse.json({ message: "Sesión cerrada." })),
    http.post(`${api}/api/auth/change-password`, () => HttpResponse.json({ message: "La contraseña se cambió correctamente." })),
    http.get(`${api}/api/physical-registry/books`, () => HttpResponse.json(physicalBooks)),
    http.get(`${api}/api/physical-registry/positions/:id`, ({ params }) => {
      const id = Number(params.id);
      if (id === 1) return HttpResponse.json(occupiedPosition);
      if (id === 3) return HttpResponse.json({ id, occupied: false, closed: true });
      return HttpResponse.json({ id, occupied: false, closed: false });
    }),
  );
}

async function openAuthenticatedApp() {
  render(<App />);
  await screen.findByRole("heading", { name: "Inicio" });
}

beforeEach(() => {
  // Cada prueba comienza en Inicio; otras pruebas pueden haber modificado la URL.
  window.history.replaceState({}, "", "/");
  installApiHandlers();
  fetchMock = vi.spyOn(globalThis, "fetch") as unknown as FetchSpy;
});

afterEach(() => {
  server.resetHandlers();
  vi.restoreAllMocks();
});

describe("Acceso y autenticación local (SYS-03)", () => {
  it("muestra la configuración inicial y crea la cuenta administradora", async () => {
    installApiHandlers({ setup_required: true, authenticated: false, username: null });
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Crear cuenta administradora" });
    await user.type(screen.getByLabelText("Usuario"), " admin ");
    await user.type(screen.getByLabelText("Contraseña"), "ClaveSegura123");
    await user.type(screen.getByLabelText("Confirmar contraseña"), "ClaveSegura123");
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect(await screen.findByRole("heading", { name: "Guarda tu código de recuperación" })).toBeTruthy();
    expect(screen.getByLabelText("Código de recuperación").textContent).toBe("CODIGO-PRUEBA");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/setup",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ username: "admin", password: "ClaveSegura123" }),
      }),
    );

    await user.click(screen.getByRole("button", { name: "Ya he guardado el código" }));
    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeTruthy();
  });

  it("impide crear la cuenta si la confirmación de contraseña no coincide", async () => {
    installApiHandlers({ setup_required: true, authenticated: false, username: null });
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Crear cuenta administradora" });
    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "ClaveSegura123");
    await user.type(screen.getByLabelText("Confirmar contraseña"), "OtraClave123");
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "La confirmación no coincide con la contraseña.",
    );
    expect(fetchMock).not.toHaveBeenCalledWith("/api/auth/setup", expect.anything());
  });

  it("permite iniciar sesión y muestra el usuario autenticado", async () => {
    installApiHandlers(unauthenticatedStatus);
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Iniciar sesión" });
    expect(screen.getByText("Facultad de Ciencias Médicas")).toBeTruthy();
    expect(screen.getByText("“Mariana Grajales Cuello”")).toBeTruthy();
    expect(screen.getByText("Departamento de Investigación y Posgrado")).toBeTruthy();
    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "ClaveSegura123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Sesión: admin")).toBeTruthy();
    expect(screen.getByText("Gestor de Actividades de Superación Profesional")).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("muestra el error devuelto cuando las credenciales no son válidas", async () => {
    installApiHandlers(unauthenticatedStatus);
    server.use(
      http.post(`${api}/api/auth/login`, () =>
        HttpResponse.json({ detail: "Usuario o contraseña incorrectos." }, { status: 401 }),
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Iniciar sesión" });
    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "incorrecta");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "Usuario o contraseña incorrectos.",
    );
  });

  it("permite abrir la recuperación y valida que las contraseñas coincidan", async () => {
    installApiHandlers(unauthenticatedStatus);
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Iniciar sesión" });
    await user.click(screen.getByRole("button", { name: "¿Olvidaste tu contraseña?" }));
    expect(screen.getByRole("heading", { name: "Restablecer contraseña" })).toBeTruthy();

    await user.type(screen.getByLabelText("Código de recuperación"), "CODIGO-PRUEBA");
    await user.type(screen.getByLabelText("Nueva contraseña"), "ClaveNueva123");
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "NoCoincide123");
    await user.click(screen.getByRole("button", { name: "Restablecer contraseña" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "La confirmación no coincide con la nueva contraseña.",
    );
    expect(fetchMock).not.toHaveBeenCalledWith("/api/auth/recover", expect.anything());
  });

  it("cierra la sesión y vuelve al formulario de acceso", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Cerrar sesión" }));

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/logout",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("muestra el estado de error si no puede comprobar la sesión y permite reintentar", async () => {
    let statusRequests = 0;
    server.use(
      http.get(`${api}/api/auth/status`, () => {
        statusRequests += 1;
        return statusRequests === 1
          ? HttpResponse.json({ detail: "Servicio no disponible." }, { status: 503 })
          : HttpResponse.json(unauthenticatedStatus);
      }),
    );
    render(<App />);

    expect((await screen.findByRole("alert")).textContent).toContain(
      "No se pudo comprobar el estado de la cuenta local.",
    );
    await userEvent.setup().click(screen.getByRole("button", { name: "Reintentar conexión" }));

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeTruthy();
  });
});

describe("Navegación y consulta del registro físico (MAE-02)", () => {
  it("navega entre Inicio, Registro físico y Configuración", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();

    await user.click(screen.getByRole("button", { name: "Configuración" }));
    expect(screen.getByRole("heading", { name: "Cambiar contraseña" })).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "Inicio" }));
    expect(screen.getByRole("heading", { name: "Inicio" })).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "Registro físico" }));
    expect(await screen.findByRole("heading", { name: "Registro físico" })).toBeTruthy();
  });

  it("ofrece un enlace para saltar al contenido principal", async () => {
    await openAuthenticatedApp();
    const skipLink = screen.getByRole("link", { name: "Saltar a contenido principal" });
    expect(skipLink.getAttribute("href")).toBe("#page-title");
    expect(document.getElementById("page-title")).toBeTruthy();
  });

  it("muestra en Inicio la descripción actualizada del registro físico", async () => {
    await openAuthenticatedApp();
    expect(screen.getByText("Explora los 100 folios numerados, cada uno con anverso y vuelta de 25 posiciones. Consulta la ocupación, los espacios cerrados y el detalle de cada posición.")).toBeTruthy();
  });

  it("muestra los estados vacío y de error al cargar los libros", async () => {
    server.use(
      http.get(`${api}/api/physical-registry/books`, () => HttpResponse.json([])),
    );
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect(await screen.findByText("Todavía no hay libros disponibles en el registro físico.")).toBeTruthy();

    server.use(
      http.get(`${api}/api/physical-registry/books`, () =>
        HttpResponse.json({ detail: "No se pudo cargar el registro físico." }, { status: 500 }),
      ),
    );
    await user.click(screen.getByRole("button", { name: "Inicio" }));
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "No se pudo cargar el registro físico.",
    );
  });

  it("resume los libros, tomos, folios y posiciones del registro", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    const overview = screen.getByRole("region", { name: "Resumen del registro físico" });
    expect(overview.textContent).toContain("2");
    expect(overview.textContent).toContain("4");
    expect(overview.textContent).toContain("1");
    expect(overview.textContent).toContain("200 posiciones");
    expect(screen.getByRole("progressbar", { name: "Porcentaje de ocupación del registro" })).toBeTruthy();
    expect(screen.getByRole("progressbar", { name: "Ocupación de Folio 1: 4%" })).toBeTruthy();
  });

  it("permite seleccionar libro, tomo y folio", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    await user.selectOptions(screen.getByLabelText("Libro"), "2");
    expect((screen.getByLabelText("Libro") as HTMLSelectElement).value).toBe("2");

    await user.selectOptions(screen.getByLabelText("Tomo"), "22");
    await user.selectOptions(screen.getByLabelText("Folio"), "221");
    expect(screen.getByRole("heading", { name: "Folio 1" })).toBeTruthy();
    expect(screen.getByRole("progressbar", { name: "Ocupación de Folio 1: 0%" })).toBeTruthy();
  });

  it("distingue el folio normal de su vuelta y numera la vuelta del 26 al 50", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    expect(screen.getByRole("option", { name: "Folio 1 vuelta" })).toBeTruthy();
    await user.selectOptions(screen.getByLabelText("Folio"), "112");

    expect(screen.getByRole("heading", { name: "Folio 1 vuelta" })).toBeTruthy();
    expect(screen.getByRole("button", { name: /^26 Libre$/ })).toBeTruthy();
    expect(screen.getByRole("button", { name: /^50 Libre$/ })).toBeTruthy();
  });

  it("muestra las posiciones cerradas como no disponibles y no como libres", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    await user.click(screen.getByRole("button", { name: /^3 No disponible$/ }));

    expect(await screen.findByText(/El lado del folio se cerró al registrar el informe anterior/)).toBeTruthy();
    expect(screen.queryByText("Posición libre")).toBeNull();
  });

  it("consulta el detalle permitido de una posición ocupada", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    await user.click(screen.getByRole("button", { name: /1 Ocupada/ }));

    expect(await screen.findByRole("heading", { name: "Ana Pérez" })).toBeTruthy();
    expect(screen.getByText("Actividad de posgrado de prueba")).toBeTruthy();
    expect(screen.getByText("2025-2026")).toBeTruthy();
    expect(screen.queryByText(/carné|identidad/i)).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/physical-registry/positions/1",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("muestra solo el estado cuando la posición está libre", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    await user.click(screen.getByRole("button", { name: /^2 Libre$/ }));

    expect(await screen.findByText("Posición libre")).toBeTruthy();
    expect(screen.queryByText("Ana Pérez")).toBeNull();
    expect(screen.queryByText("Actividad de posgrado de prueba")).toBeNull();
  });

  it("muestra el error HTTP 404 al consultar una posición inexistente", async () => {
    server.use(
      http.get(`${api}/api/physical-registry/positions/:id`, () =>
        HttpResponse.json({ detail: "La posición solicitada no existe." }, { status: 404 }),
      ),
    );
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));
    await screen.findByRole("heading", { name: "Folio 1" });
    await user.click(screen.getByRole("button", { name: /1 Ocupada/ }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "La posición solicitada no existe.",
    );
  });

  it("muestra un error de conexión cuando la API no responde", async () => {
    server.use(
      http.get(`${api}/api/physical-registry/books`, () => HttpResponse.error()),
    );
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect(await screen.findByRole("alert")).toBeTruthy();
  });

  it("mantiene visible el estado de carga mientras espera la respuesta de la API", async () => {
    server.use(
      http.get(`${api}/api/physical-registry/books`, async () => {
        await delay(150);
        return HttpResponse.json(physicalBooks);
      }),
    );
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect(screen.getByText("Cargando libros y posiciones...")).toBeTruthy();
    expect(await screen.findByRole("heading", { name: "Folio 1" })).toBeTruthy();
  });

  it("no ofrece operaciones de modificación del registro físico", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    expect(screen.queryByRole("button", { name: /crear|editar|eliminar|reasignar/i })).toBeNull();
  });
});

describe("Configuración de la cuenta", () => {
  it("valida la confirmación antes de solicitar el cambio de contraseña", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Configuración" }));

    await user.type(screen.getByLabelText("Contraseña actual"), "ClaveActual123");
    await user.type(screen.getByLabelText("Nueva contraseña"), "ClaveNueva123");
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "OtraClave123");
    await user.click(screen.getByRole("button", { name: "Actualizar contraseña" }));

    expect((await screen.findByRole("status")).textContent).toContain(
      "La confirmación no coincide con la nueva contraseña.",
    );
    expect(fetchMock).not.toHaveBeenCalledWith("/api/auth/change-password", expect.anything());
  });

  it("cambia la contraseña y muestra la confirmación del servicio", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Configuración" }));

    await user.type(screen.getByLabelText("Contraseña actual"), "ClaveActual123");
    await user.type(screen.getByLabelText("Nueva contraseña"), "ClaveNueva123");
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "ClaveNueva123");
    await user.click(screen.getByRole("button", { name: "Actualizar contraseña" }));

    expect((await screen.findByRole("status")).textContent).toContain(
      "La contraseña se cambió correctamente.",
    );
    const request = fetchMock.mock.calls.find(([url]) => String(url) === "/api/auth/change-password");
    expect(request).toBeTruthy();
    expect(JSON.parse(String(request?.[1]?.body))).toEqual({
      current_password: "ClaveActual123",
      new_password: "ClaveNueva123",
    });
  });
});
