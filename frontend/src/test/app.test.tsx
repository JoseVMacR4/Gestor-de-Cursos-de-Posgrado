import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

type AuthStatus = {
  setup_required: boolean;
  authenticated: boolean;
  username: string | null;
};

function jsonResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
    headers: { get: () => null },
  } as unknown as Response;
}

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

function makePositions(startId: number, occupiedId?: number) {
  return Array.from({ length: 25 }, (_, index) => ({
    id: startId + index,
    number: index + 1,
    occupied: startId + index === occupiedId,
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
          { number: 1, positions: makePositions(1, 1) },
          { number: 2, positions: makePositions(101) },
        ],
      },
      {
        id: 12,
        number: 2,
        folios: [{ number: 1, positions: makePositions(201) }],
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
        folios: [{ number: 1, positions: makePositions(301) }],
      },
      {
        id: 22,
        number: 2,
        folios: [
          { number: 1, positions: makePositions(401) },
          { number: 2, positions: makePositions(426) },
        ],
      },
    ],
  },
];

const occupiedPosition = {
  id: 1,
  occupied: true,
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
    position_number: 1,
  },
};

let fetchMock: ReturnType<typeof vi.fn>;

function installFetchMock(initialStatus: AuthStatus = authenticatedStatus) {
  fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = init?.method ?? "GET";

    if (url === "/api/auth/status") return jsonResponse(initialStatus);
    if (url === "/api/auth/login") {
      return jsonResponse({ authenticated: true, username: "admin" });
    }
    if (url === "/api/auth/setup") {
      return jsonResponse({ username: "admin", recovery_code: "CODIGO-PRUEBA" });
    }
    if (url === "/api/auth/recover") {
      return jsonResponse({
        message: "La contraseña se restableció correctamente.",
        recovery_code: "CODIGO-RENOVADO",
      });
    }
    if (url === "/api/auth/logout" && method === "POST") {
      return jsonResponse({ message: "Sesión cerrada." });
    }
    if (url === "/api/auth/change-password") {
      return jsonResponse({ message: "La contraseña se cambió correctamente." });
    }
    if (url === "/api/physical-registry/books") return jsonResponse(physicalBooks);
    if (url.startsWith("/api/physical-registry/positions/")) {
      const id = Number(url.split("/").at(-1));
      if (id === 1) return jsonResponse(occupiedPosition);
      return jsonResponse({ id, occupied: false });
    }

    return jsonResponse({ detail: "Ruta no simulada en la prueba." }, 404);
  });

  vi.stubGlobal("fetch", fetchMock);
}

async function openAuthenticatedApp() {
  render(<App />);
  await screen.findByRole("heading", { name: "Inicio" });
}

beforeEach(() => {
  installFetchMock();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe("Acceso y autenticación local (SYS-03)", () => {
  it("muestra la configuración inicial y crea la cuenta administradora", async () => {
    installFetchMock({ setup_required: true, authenticated: false, username: null });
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
    installFetchMock({ setup_required: true, authenticated: false, username: null });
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
    installFetchMock(unauthenticatedStatus);
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: "Iniciar sesión" });
    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "ClaveSegura123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Sesión: admin")).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("muestra el error devuelto cuando las credenciales no son válidas", async () => {
    installFetchMock(unauthenticatedStatus);
    fetchMock.mockImplementation(async (input: RequestInfo | URL) => {
      if (String(input) === "/api/auth/status") return jsonResponse(unauthenticatedStatus);
      if (String(input) === "/api/auth/login") {
        return jsonResponse({ detail: "Usuario o contraseña incorrectos." }, 401);
      }
      return jsonResponse({});
    });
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
    installFetchMock(unauthenticatedStatus);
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
    fetchMock.mockImplementation(async () => jsonResponse({ detail: "Servicio no disponible." }, 503));
    render(<App />);

    expect((await screen.findByRole("alert")).textContent).toContain(
      "No se pudo comprobar el estado de la cuenta local.",
    );
    fetchMock.mockImplementation(async () => jsonResponse(unauthenticatedStatus));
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

  it("muestra los estados vacío y de error al cargar los libros", async () => {
    fetchMock.mockImplementation(async (input: RequestInfo | URL) => {
      if (String(input) === "/api/auth/status") return jsonResponse(authenticatedStatus);
      if (String(input) === "/api/physical-registry/books") return jsonResponse([]);
      return jsonResponse({});
    });
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect(await screen.findByText("Todavía no hay libros disponibles en el registro físico.")).toBeTruthy();

    fetchMock.mockImplementation(async (input: RequestInfo | URL) => {
      if (String(input) === "/api/auth/status") return jsonResponse(authenticatedStatus);
      if (String(input) === "/api/physical-registry/books") {
        return jsonResponse({ detail: "No se pudo cargar el registro físico." }, 500);
      }
      return jsonResponse({});
    });
    await user.click(screen.getByRole("button", { name: "Inicio" }));
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "No se pudo cargar el registro físico.",
    );
  });

  it("permite seleccionar libro, tomo y folio", async () => {
    const user = userEvent.setup();
    await openAuthenticatedApp();
    await user.click(screen.getByRole("button", { name: "Registro físico" }));

    await screen.findByRole("heading", { name: "Folio 1" });
    await user.selectOptions(screen.getByLabelText("Libro"), "2");
    expect((screen.getByLabelText("Libro") as HTMLSelectElement).value).toBe("2");

    await user.selectOptions(screen.getByLabelText("Tomo"), "22");
    await user.selectOptions(screen.getByLabelText("Folio"), "1");
    expect(screen.getByRole("heading", { name: "Folio 1" })).toBeTruthy();
    expect(screen.getByText("25 posiciones")).toBeTruthy();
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
