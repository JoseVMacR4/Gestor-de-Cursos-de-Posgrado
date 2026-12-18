import { expect, test, type Page } from "@playwright/test";

const unauthenticatedStatus = {
  setup_required: false,
  authenticated: false,
  username: null,
};

const authenticatedStatus = {
  setup_required: false,
  authenticated: true,
  username: "admin",
};

const books = [
  {
    id: 1,
    year: 2026,
    volumes: [
      {
        id: 11,
        number: 1,
        folios: [
          {
            id: 101,
            number: 1,
            side: "FOLIO",
            label: "Folio 1",
            positions: Array.from({ length: 25 }, (_, index) => ({
              id: index + 1,
              number: index + 1,
              occupied: index === 0,
              closed: false,
            })),
          },
          {
            id: 102,
            number: 1,
            side: "VUELTA",
            label: "Folio 1 vuelta",
            positions: Array.from({ length: 25 }, (_, index) => ({
              id: index + 26,
              number: index + 26,
              occupied: false,
              closed: false,
            })),
          },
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
    book_year: 2026,
    volume_number: 1,
    folio_number: 1,
    folio_side: "FOLIO",
    position_number: 1,
  },
};

const cr03Preview = {
  format: "CR-03",
  data: {
    report: {
      academic_year: "2026-2027",
      activity_type: "Curso",
      title: "Informe E2E",
      executing_cems: "Facultad",
      venue: "Hospital",
      execution_level: "Provincial",
      teaching_hours: "40",
      start_date: "2026-02-01",
      end_date: "2026-02-10",
      student_credits: "1",
      ruling: "Aprobado",
      participants_count: 1,
    },
    professors: [{
      table_number: 1,
      full_name: "Profesora Principal",
      identity_card: "00000000001",
      teaching_hours: "40",
      credits_awarded: "1",
    }],
    students: [{
      table_number: 1,
      full_name: "Cursista Uno",
      identity_card: "00000000002",
      origin: "Hospital",
      grade: "5",
      specialty: "Medicina",
    }],
    approval: {
      vice_director_name: "Dra. Directora",
      coordinator_name: "Profesora Principal",
    },
  },
  warnings: [],
};

// Simulo la API local para que las pruebas no dependan de FastAPI ni de datos reales.
async function mockApi(page: Page, status = authenticatedStatus) {
  let currentStatus = status;
  let savedDrafts: Array<{ id: number; title: string; academic_year: string; status: string; professors_count: number; students_count: number; created_at: string }> = [];
  await page.route("**/api/**", async (route) => {
    const { pathname } = new URL(route.request().url());

    if (pathname === "/api/auth/status") {
      return route.fulfill({ json: currentStatus });
    }
    if (pathname === "/api/auth/login") {
      currentStatus = authenticatedStatus;
      return route.fulfill({ json: { authenticated: true, username: "admin" } });
    }
    if (pathname === "/api/auth/setup") {
      currentStatus = authenticatedStatus;
      return route.fulfill({ json: { username: "admin", recovery_code: "CODIGO-E2E-PRUEBA" } });
    }
    if (pathname === "/api/auth/logout") {
      return route.fulfill({ json: { message: "Sesión cerrada." } });
    }
    if (pathname === "/api/auth/change-password") {
      return route.fulfill({ json: { message: "La contraseña se cambió correctamente." } });
    }
    if (pathname === "/api/physical-registry/books") {
      return route.fulfill({ json: books });
    }
    if (pathname.startsWith("/api/physical-registry/positions/")) {
      const id = Number(pathname.split("/").at(-1));
      return route.fulfill({
        json: id === 1 ? occupiedPosition : { id, occupied: false, closed: false },
      });
    }
    if (pathname === "/api/reports/drafts" && route.request().method() === "GET") {
      return route.fulfill({ json: savedDrafts });
    }
    if (pathname === "/api/reports/registered" && route.request().method() === "GET") {
      return route.fulfill({ json: [] });
    }
    if (pathname === "/api/reports/drafts/9" && route.request().method() === "GET") {
      return route.fulfill({ json: cr03Preview });
    }
    if (pathname === "/api/reports/import/preview" && route.request().method() === "POST") {
      return route.fulfill({ json: cr03Preview });
    }
    if (pathname === "/api/reports/drafts" && route.request().method() === "POST") {
      savedDrafts = [{
        id: 9,
        title: "Informe E2E",
        academic_year: "2026-2027",
        status: "DRAFT",
        professors_count: 1,
        students_count: 1,
        created_at: "2026-12-07T10:00:00",
      }];
      return route.fulfill({
        status: 201,
        json: { id: 9, status: "DRAFT", physical_assignments_created: 0 },
      });
    }
    if (pathname === "/api/reports/drafts/9" && route.request().method() === "PUT") {
      return route.fulfill({
        json: { id: 9, status: "DRAFT", physical_assignments_created: 0 },
      });
    }

    return route.fulfill({
      status: 404,
      json: { detail: "Ruta no simulada en la prueba E2E." },
    });
  });
}

test("permite configurar la cuenta administradora en el primer acceso", async ({ page }) => {
  await mockApi(page, {
    setup_required: true,
    authenticated: false,
    username: null,
  });
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Crear cuenta administradora" })).toBeVisible();
  await page.getByLabel("Usuario").fill("admin");
  await page.getByLabel("Contraseña", { exact: true }).fill("ClaveSegura123");
  await page.getByLabel("Confirmar contraseña", { exact: true }).fill("ClaveSegura123");
  await page.getByRole("button", { name: "Crear cuenta" }).click();

  await expect(page.getByRole("heading", { name: "Guarda tu código de recuperación" })).toBeVisible();
  await expect(page.getByLabel("Código de recuperación")).toContainText("CODIGO-E2E-PRUEBA");
  await page.getByRole("button", { name: "Ya he guardado el código" }).click();
  await expect(page.getByRole("heading", { name: "Inicio" })).toBeVisible();
});

test("permite iniciar sesión y consultar el registro físico sin modificarlo", async ({ page }) => {
  await mockApi(page, unauthenticatedStatus);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Iniciar sesión" })).toBeVisible();
  await expect(page.getByText("Facultad de Ciencias Médicas")).toBeVisible();
  await expect(page.getByText("“Mariana Grajales Cuello”")).toBeVisible();
  await expect(page.getByText("Departamento de Investigación y Posgrado")).toBeVisible();
  await page.getByLabel("Usuario").fill("admin");
  await page.getByLabel("Contraseña", { exact: true }).fill("ClaveSegura123");
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(page.getByText("Sesión: admin")).toBeVisible();
  await expect(page.getByText("Gestor de Actividades de Superación Profesional")).toBeVisible();
  await page.getByRole("button", { name: "Abrir registro físico" }).click();
  await expect(page).toHaveURL(/section=registro-fisico/);
  await page.reload();
  await expect(page.getByRole("button", { name: "Registro físico" })).toHaveAttribute("aria-current", "page");
  await expect(page.locator(".physical-page")).toHaveClass(/page-transition/);
  await expect(page.getByRole("heading", { name: "Folio 1" })).toBeVisible();
  await expect(page.locator(".folio-occupancy")).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "Ocupación de Folio 1: 4%" })).toBeVisible();

  await page.getByRole("button", { name: /1 Ocupada/ }).click();
  await expect(page.getByRole("heading", { name: "Ana Pérez" })).toBeVisible();
  await expect(page.getByText("Actividad de posgrado de prueba")).toBeVisible();
  await expect(page.getByText(/carné|identidad/i)).toHaveCount(0);

  await page.getByRole("button", { name: "2 Libre", exact: true }).click();
  await expect(page.getByText("Posición libre")).toBeVisible();
  await expect(page.getByText("Ana Pérez")).toHaveCount(0);
  await expect(page.getByRole("button", { name: /crear|editar|eliminar|reasignar/i })).toHaveCount(0);
});

test("permite cambiar la contraseña desde configuración", async ({ page }) => {
  await mockApi(page);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Inicio" })).toBeVisible();
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByLabel("Contraseña actual").fill("ClaveActual123");
  await page.getByLabel("Nueva contraseña", { exact: true }).fill("ClaveNueva123");
  await page.getByLabel("Confirmar nueva contraseña", { exact: true }).fill("ClaveNueva123");
  await page.getByRole("button", { name: "Actualizar contraseña" }).click();

  await expect(page.getByRole("status")).toContainText("La contraseña se cambió correctamente.");
});


test("permite importar, revisar y guardar un informe CR-03 como borrador", async ({ page }) => {
  await mockApi(page);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Inicio" })).toBeVisible();
  await page.getByRole("navigation", { name: "Navegación principal" }).getByRole("button", { name: "Informes" }).click();
  await expect(page.getByRole("heading", { name: "Informes", exact: true })).toBeVisible();

  await page.getByLabel("Documento CR-03 (.doc o .docx)").setInputFiles({
    name: "informe.docx",
    mimeType: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    buffer: Buffer.from("DOCX simulado para la prueba"),
  });
  await page.getByRole("button", { name: "Analizar documento" }).click();

  await expect(page.getByRole("heading", { name: "Informe E2E", exact: true })).toBeVisible();
  await page.getByLabel("Título").fill("Informe revisado desde E2E");
  await page.getByRole("button", { name: "Guardar como pendiente" }).click();

  await expect(page.locator(".form-feedback-success")).toContainText("pendiente N.º 9");
  await expect(page.getByText("Informe E2E")).toBeVisible();

  await page.getByRole("button", { name: "Abrir y editar: Informe E2E" }).click();
  await expect(page.getByRole("heading", { name: "Informe E2E", exact: true })).toBeVisible();
  await expect(page.locator(".report-import-panel")).toBeHidden();
  await expect(page.locator(".report-lists-panel")).toBeHidden();
  await expect(page.getByRole("navigation", { name: "Navegación principal" })).toHaveCount(0);
  await page.getByLabel("Título").fill("Informe E2E corregido");
  await page.getByRole("button", { name: "Guardar como pendiente" }).click();
  await expect(page.locator(".form-feedback-success")).toContainText("pendiente N.º 9 se actualizó");
  await expect(page.locator(".report-lists-panel")).toBeVisible();
});



test("permite seleccionar un CR-03 heredado en formato DOC", async ({ page }) => {
  await mockApi(page);
  await page.goto("/");
  await page.getByRole("navigation", { name: "Navegación principal" }).getByRole("button", { name: "Informes" }).click();

  await page.getByLabel("Documento CR-03 (.doc o .docx)").setInputFiles({
    name: "informe-antiguo.doc",
    mimeType: "application/msword",
    buffer: Buffer.from("DOC simulado para la prueba"),
  });
  await expect(page.getByText("Archivo seleccionado: informe-antiguo.doc")).toBeVisible();
  await page.getByRole("button", { name: "Analizar documento" }).click();
  await expect(page.getByRole("heading", { name: "Informe E2E", exact: true })).toBeVisible();
});

test("mantiene la interfaz utilizable en móvil y permite saltar al contenido", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await mockApi(page);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Inicio" })).toBeVisible();
  await page.keyboard.press("Tab");
  const skipLink = page.getByRole("link", { name: "Saltar a contenido principal" });
  await expect(skipLink).toBeFocused();
  await expect(skipLink).toBeVisible();
  await skipLink.click();
  await expect(page).toHaveURL(/#page-title$/);

  const pageHasNoHorizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth <= window.innerWidth,
  );
  expect(pageHasNoHorizontalOverflow).toBe(true);

  await page.getByRole("button", { name: "Abrir registro físico" }).click();
  await expect(page.getByRole("heading", { name: "Folio 1" })).toBeVisible();
  await expect(page.locator(".position-grid")).toBeVisible();
});
