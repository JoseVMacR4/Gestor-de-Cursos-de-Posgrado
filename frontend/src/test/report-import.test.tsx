// Pruebo la interfaz de importación y revisión del CR-03.

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { delay, http, HttpResponse } from "msw";

import ReportImport from "../components/ReportImport";
import { server } from "./setup";

const api = "http://localhost";
const emptyDrafts = http.get(`${api}/api/reports/drafts`, () => HttpResponse.json([]));
const emptyRegistered = http.get(`${api}/api/reports/registered`, () => HttpResponse.json([]));

function makePreview(professorCount = 1, studentCount = 1) {
  return {
    format: "CR-03",
    data: {
      report: {
        academic_year: "2026-2027",
        activity_type: "Curso",
        title: "Actividad inicial",
        executing_cems: "Facultad",
        venue: "Hospital",
        execution_level: "Provincial",
        teaching_hours: "40",
        start_date: "2026-02-01",
        end_date: "2026-02-10",
        student_credits: "1",
        ruling: "Aprobado",
        participants_count: studentCount,
      },
      professors: Array.from({ length: professorCount }, (_, index) => ({
        table_number: index + 1,
        full_name: `Profesor ${index + 1}`,
        identity_card: String(index + 1).padStart(11, "0"),
        teaching_hours: "40",
        credits_awarded: "3",
      })),
      students: Array.from({ length: studentCount }, (_, index) => ({
        table_number: index + 1,
        full_name: `Cursista ${index + 1}`,
        identity_card: String(index + 100001).padStart(11, "0"),
        origin: "Hospital",
        grade: "5",
        specialty: "Medicina",
      })),
      approval: {
        vice_director_name: "Dra. Directora",
        coordinator_name: "Profesor 1",
      },
    },
    warnings: [],
  };
}

function selectDocx() {
  return new File(["contenido docx simulado"], "informe.docx", {
    type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  });
}

describe("Importación CR-03 (INF-01)", () => {

  it("acepta un documento CR-03 heredado .doc y lo envía al analizador local", async () => {
    const user = userEvent.setup();
    let requestWasSent = false;
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => {
        requestWasSent = true;
        return HttpResponse.json(makePreview());
      }),
    );

    render(<ReportImport />);
    const fileInput = screen.getByLabelText("Documento CR-03 (.doc o .docx)") as HTMLInputElement;
    expect(fileInput.accept).toContain(".doc");
    await user.upload(fileInput, new File(["DOC de prueba"], "informe.doc", { type: "application/msword" }));
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));

    expect(await screen.findByRole("heading", { name: "Actividad inicial" })).toBeTruthy();
    expect(requestWasSent).toBe(true);
  });

  it("acepta el documento mediante arrastre y muestra el estado activo de la zona", async () => {
    server.use(emptyDrafts, emptyRegistered);
    const { container } = render(<ReportImport />);
    const dropzone = container.querySelector(".upload-dropzone");
    expect(dropzone).toBeTruthy();

    fireEvent.dragOver(dropzone!);
    expect(dropzone?.classList.contains("upload-dropzone-active")).toBe(true);

    fireEvent.drop(dropzone!, { dataTransfer: { files: [selectDocx()] } });
    expect(dropzone?.classList.contains("upload-dropzone-active")).toBe(false);
    expect(screen.getByText("Archivo seleccionado: informe.docx")).toBeTruthy();
  });

  it("permite analizar, corregir y guardar un borrador sin registro físico", async () => {
    const user = userEvent.setup();
    const savedPayload: { value: Record<string, unknown> | null } = { value: null };

    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () =>
        HttpResponse.json(makePreview()),
      ),
      http.post(`${api}/api/reports/drafts`, async ({ request }) => {
        savedPayload.value = await request.json() as Record<string, unknown>;
        return HttpResponse.json(
          { id: 7, status: "DRAFT", physical_assignments_created: 0 },
          { status: 201 },
        );
      }),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));

    expect(await screen.findByRole("heading", { name: "Actividad inicial" })).toBeTruthy();
    await user.clear(screen.getByLabelText("Título"));
    await user.type(screen.getByLabelText("Título"), "Título corregido");
    await user.click(screen.getByRole("button", { name: "Guardar como pendiente" }));

    expect(await screen.findByRole("status")).toBeTruthy();
    expect((await screen.findByRole("status")).textContent).toContain("pendiente N.º 7");
    await waitFor(() => expect(savedPayload).not.toBeNull());
    expect(savedPayload.value?.title).toBe("Título corregido");
    expect(savedPayload.value?.book_id).toBeUndefined();
    expect(savedPayload.value?.professors).toHaveLength(1);
    expect(savedPayload.value?.students).toHaveLength(1);
    expect(savedPayload.value?.student_credits).toBe("1");
    expect(savedPayload.value?.participants_count).toBe(1);
    expect((savedPayload.value?.professors as Array<Record<string, unknown>>)[0].credits_awarded).toBe("3");
  });

  it("no permite guardar como pendiente si faltan profesor, cursista o datos generales", async () => {
    const user = userEvent.setup();
    const preview = makePreview();
    preview.data.professors = [];
    preview.data.students = [];
    preview.data.report.title = "";
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(preview)),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Informe CR-03 sin título" });
    await user.click(screen.getByRole("button", { name: "Guardar como pendiente" }));

    const blockingMessage = await screen.findByText(/No se puede guardar como pendiente/);
    expect(blockingMessage.textContent).toContain("al menos un profesor");
    expect(blockingMessage.textContent).toContain("al menos un cursista");
    expect(blockingMessage.textContent).toContain("datos generales");
  });

  it("permite revisar más de 30 profesores y cursistas", async () => {
    const user = userEvent.setup();
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () =>
        HttpResponse.json(makePreview(32, 31)),
      ),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));

    expect(await screen.findByText("32 profesores")).toBeTruthy();
    expect(screen.getByText("31 cursistas")).toBeTruthy();
    expect(screen.getByText("Validación correcta")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Profesores que impartieron la actividad" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Relación de cursistas con evaluación satisfactoria" })).toBeTruthy();
    expect(screen.getAllByLabelText(/Nombres y apellidos del (profesor|cursista)/)).toHaveLength(50);
    const nextButtons = screen.getAllByRole("button", { name: "Siguiente" });
    await user.click(nextButtons[0]);
    expect(screen.getByLabelText("Nombres y apellidos del profesor 26")).toBeTruthy();
    await user.click(nextButtons[1]);
    expect(screen.getByLabelText("Nombres y apellidos del cursista 26")).toBeTruthy();
  });

  it("marca el carné incorrecto y retira el error y la observación al corregirlo", async () => {
    const user = userEvent.setup();
    const preview = makePreview();
    preview.data.professors[0].identity_card = "";
    (preview.warnings as string[]).push(
      "El carné de identidad de la fila 1 de profesores debe contener exactamente 11 dígitos.",
    );
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(preview)),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Actividad inicial" });

    const identityInput = screen.getByLabelText("Carné de identidad del profesor 1");
    expect(identityInput.className).toContain("report-input-invalid");
    expect(document.querySelector(".report-validation-summary")?.textContent).toContain(
      "exactamente 11 dígitos",
    );
    expect(document.querySelector(".report-import-observations")?.textContent ?? "").not.toContain(
      "exactamente 11 dígitos",
    );

    await user.type(identityInput, "00000000001");
    expect(identityInput.className).not.toContain("report-input-invalid");
    expect(document.querySelector(".report-validation-summary")).toBeNull();
    expect(document.querySelector(".report-import-observations")).toBeNull();
  });

  it("impide una fecha de inicio futura y limita el selector al día actual", async () => {
    const user = userEvent.setup();
    const preview = makePreview();
    preview.data.report.start_date = "2099-12-31";
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(preview)),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));

    const startDate = await screen.findByLabelText("Fecha de inicio") as HTMLInputElement;
    const today = new Date();
    const expectedMaximum = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    expect(startDate.max).toBe(expectedMaximum);
    expect(await screen.findAllByText("La fecha de inicio no puede ser posterior al día de hoy.")).toHaveLength(2);
  });

  it("muestra el error devuelto por la API cuando el DOCX no es compatible", async () => {
    const user = userEvent.setup();
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () =>
        HttpResponse.json({ detail: "No se reconoce el formato CR-03." }, { status: 422 }),
      ),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));

    expect((await screen.findByRole("alert")).textContent).toContain(
      "No se reconoce el formato CR-03.",
    );
  });

  it("muestra estados de espera al cargar y abrir borradores", async () => {
    const user = userEvent.setup();
    server.use(
      http.get(`${api}/api/reports/drafts`, async () => {
        await delay(100);
        return HttpResponse.json([{
          id: 7, title: "Borrador existente", academic_year: "2026-2027",
          status: "DRAFT", professors_count: 1, students_count: 1, corrections_count: 4, created_at: "2026-12-10T10:00:00",
        }]);
      }),
      emptyRegistered,
      http.get(`${api}/api/reports/drafts/7`, async () => {
        await delay(100);
        return HttpResponse.json(makePreview());
      }),
    );

    render(<ReportImport />);
    expect(screen.getByRole("status").textContent).toContain("Cargando informes");
    const openButton = await screen.findByRole("button", { name: "Abrir y editar: Borrador existente" });
    expect(document.querySelector(".draft-created")?.textContent).toContain("Importado el");
    expect(screen.getByText("4 correcciones pendientes")).toBeTruthy();
    await user.click(openButton);
    expect(screen.getByRole("button", { name: "Abriendo Borrador existente" }).hasAttribute("disabled")).toBe(true);
    expect(await screen.findByRole("heading", { name: "Actividad inicial" })).toBeTruthy();
  });
  it("recupera un borrador guardado, permite corregirlo y actualiza sus datos", async () => {
    const user = userEvent.setup();
    const updatedPayload: { value: Record<string, unknown> | null } = { value: null };
    server.use(
      emptyRegistered,
      http.get(`${api}/api/reports/drafts`, () => HttpResponse.json([{
        id: 7,
        title: "Borrador existente",
        academic_year: "2026-2027",
        status: "DRAFT",
        professors_count: 1,
        students_count: 1,
        created_at: "2026-12-07T10:00:00",
      }])),
      http.get(`${api}/api/reports/drafts/7`, () => HttpResponse.json(makePreview())),
      http.put(`${api}/api/reports/drafts/7`, async ({ request }) => {
        updatedPayload.value = await request.json() as Record<string, unknown>;
        return HttpResponse.json({
          id: 7,
          status: "DRAFT",
          physical_assignments_created: 0,
        });
      }),
    );

    render(<ReportImport />);
    await user.click(await screen.findByRole("button", { name: "Abrir y editar: Borrador existente" }));
    expect(await screen.findByRole("heading", { name: "Actividad inicial" })).toBeTruthy();

    await user.clear(screen.getByLabelText("Título"));
    await user.type(screen.getByLabelText("Título"), "Borrador corregido");
    await user.click(screen.getByRole("button", { name: "Guardar como pendiente" }));

    expect(await screen.findByRole("status")).toBeTruthy();
    expect((await screen.findByRole("status")).textContent).toContain("pendiente N.º 7 se actualizó");
    await waitFor(() => expect(updatedPayload).not.toBeNull());
    expect(updatedPayload.value?.title).toBe("Borrador corregido");
  });

});


describe("Protección de la revisión activa", () => {
  it("impide seleccionar otro archivo mientras un informe está abierto", async () => {
    const user = userEvent.setup();
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(makePreview())),
    );
    render(<ReportImport />);
    const fileInput = screen.getByLabelText("Documento CR-03 (.doc o .docx)") as HTMLInputElement;
    await user.upload(fileInput, selectDocx());
    expect(fileInput.disabled).toBe(true);
    expect(screen.getByRole("button", { name: "Quitar archivo" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    expect(await screen.findByRole("heading", { name: "Actividad inicial" })).toBeTruthy();
    expect(fileInput.disabled).toBe(true);
    expect(document.querySelector(".reports-page-editor")).toBeTruthy();
    expect(document.querySelector(".report-active-hint")).toBeNull();
  });
});


describe("Selección de documento", () => {
  it("exige quitar el archivo actual antes de seleccionar otro", async () => {
    const user = userEvent.setup();
    server.use(emptyDrafts, emptyRegistered);
    render(<ReportImport />);
    const fileInput = screen.getByLabelText("Documento CR-03 (.doc o .docx)") as HTMLInputElement;
    await user.upload(fileInput, selectDocx());
    expect(fileInput.disabled).toBe(true);
    await user.click(screen.getByRole("button", { name: "Quitar archivo" }));
    expect(fileInput.disabled).toBe(false);
    expect(screen.getByText("Ningún archivo seleccionado")).toBeTruthy();
  });
});


describe("Guardado incompleto y registro del CR-03", () => {
  it("bloquea el guardado si falta un profesor o un dato general", async () => {
    const user = userEvent.setup();
    const preview = makePreview(0, 1);
    preview.data.report.title = "";
    const saved: { payload: Record<string, unknown> | null } = { payload: null };
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(preview)),
      http.post(`${api}/api/reports/drafts`, async ({ request }) => {
        saved.payload = await request.json() as Record<string, unknown>;
        return HttpResponse.json({ id: 22, status: "DRAFT" }, { status: 201 });
      }),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Informe CR-03 sin título" });
    await user.click(screen.getByRole("button", { name: "Guardar como pendiente" }));

    const blockingMessage = await screen.findByText(/No se puede guardar como pendiente/);
    expect(blockingMessage.textContent).toContain("al menos un profesor");
    expect(blockingMessage.textContent).toContain("datos generales");
    expect(saved.payload).toBeNull();
  });

  it("registra un informe completo después de guardar sus correcciones", async () => {
    const user = userEvent.setup();
    let registrationRequested = false;
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(makePreview())),
      http.post(`${api}/api/reports/drafts`, () => HttpResponse.json({ id: 31, status: "DRAFT" }, { status: 201 })),
      http.post(`${api}/api/reports/drafts/31/register`, () => {
        registrationRequested = true;
        return HttpResponse.json({ id: 31, status: "REGISTERED", book_year: 2026 });
      }),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Actividad inicial" });

    const actions = document.querySelectorAll(".report-editor-actions .report-action-button");
    expect(actions).toHaveLength(3);
    actions.forEach((button) => expect(button.classList.contains("report-action-button")).toBe(true));

    await user.click(screen.getByRole("button", { name: "Registrar" }));
    expect((await screen.findByRole("status")).textContent).toContain("se registró correctamente en el Libro 2026");
    expect(registrationRequested).toBe(true);
  });

  it("no permite registrar una nota fuera del intervalo 3 a 5", async () => {
    const user = userEvent.setup();
    const preview = makePreview();
    preview.data.students[0].grade = "2";
    let registrationRequested = false;
    server.use(
      emptyDrafts,
      emptyRegistered,
      http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(preview)),
      http.post(`${api}/api/reports/drafts`, () => HttpResponse.json({ id: 32, status: "DRAFT" }, { status: 201 })),
      http.post(`${api}/api/reports/drafts/32/register`, () => {
        registrationRequested = true;
        return HttpResponse.json({ id: 32, status: "REGISTERED", book_year: 2026 });
      }),
    );

    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Actividad inicial" });
    await user.click(screen.getByRole("button", { name: "Registrar" }));

    expect(await screen.findByText(/No se puede registrar todavía/)).toBeTruthy();
    expect(registrationRequested).toBe(false);
    const grade = screen.getByLabelText("Nota del cursista 1");
    await user.clear(grade);
    await user.type(grade, "4");
    expect((grade as HTMLInputElement).value).toBe("4");
  });
});


describe("Cálculos automáticos y curso académico", () => {
  it("calcula créditos generales, conserva créditos de profesores y participantes", async () => {
    const user = userEvent.setup();
    server.use(emptyDrafts, emptyRegistered, http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(makePreview(1, 2))));
    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Actividad inicial" });
    const studentCredits = screen.getByLabelText("Créditos a otorgar a los cursistas") as HTMLInputElement;
    const participantCount = screen.getByLabelText("No. de participantes") as HTMLInputElement;
    const professorCredits = screen.getByLabelText("Créditos otorgados al profesor 1") as HTMLInputElement;
    expect(studentCredits.readOnly).toBe(true);
    expect(participantCount.readOnly).toBe(true);
    expect(participantCount.value).toBe("2");
    expect(professorCredits.readOnly).toBe(false);
    await user.clear(screen.getByLabelText("No. de horas impartidas"));
    await user.type(screen.getByLabelText("No. de horas impartidas"), "65");
    expect(studentCredits.value).toBe("2");
    expect(professorCredits.value).toBe("3");
    await user.clear(professorCredits);
    await user.type(professorCredits, "4");
    expect(professorCredits.value).toBe("4");
  });

  it("rechaza cursos académicos que no sean dos años consecutivos", async () => {
    const user = userEvent.setup();
    server.use(emptyDrafts, emptyRegistered, http.post(`${api}/api/reports/import/preview`, () => HttpResponse.json(makePreview())));
    render(<ReportImport />);
    await user.upload(screen.getByLabelText("Documento CR-03 (.doc o .docx)"), selectDocx());
    await user.click(screen.getByRole("button", { name: "Analizar documento" }));
    await screen.findByRole("heading", { name: "Actividad inicial" });
    const year = screen.getByLabelText("Curso académico");
    await user.clear(year);
    await user.type(year, "2025-2027");
    await user.click(screen.getByRole("button", { name: "Guardar como pendiente" }));
    expect((await screen.findAllByText(/dos años consecutivos/)).length).toBeGreaterThan(0);
  });
});
