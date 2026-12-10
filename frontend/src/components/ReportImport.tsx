import { useEffect, useState, type ChangeEvent, type DragEvent, type FormEvent } from "react";

type GeneralFields = {
  academic_year: string | null;
  activity_type: string | null;
  title: string | null;
  executing_cems: string | null;
  venue: string | null;
  execution_level: string | null;
  teaching_hours: string | null;
  start_date: string | null;
  end_date: string | null;
  student_credits: string | null;
  ruling: string | null;
  participants_count: number;
};

type ProfessorRow = {
  table_number: number;
  full_name: string | null;
  identity_card: string | null;
  teaching_hours: string | null;
  credits_awarded: string | null;
};

type StudentRow = {
  table_number: number;
  full_name: string | null;
  identity_card: string | null;
  origin: string | null;
  grade: string | null;
  specialty: string | null;
};

type ImportPreview = {
  format: string;
  data: {
    report: GeneralFields;
    professors: ProfessorRow[];
    students: StudentRow[];
    approval: {
      vice_director_name: string | null;
      coordinator_name: string | null;
    };
  };
  warnings: string[];
};

type DraftSummary = {
  id: number;
  title: string | null;
  academic_year: string | null;
  status: string;
  professors_count: number;
  students_count: number;
  created_at: string;
};

type ApiError = { detail?: string | Array<{ msg?: string }> };

function formatDraftDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Fecha no disponible";
  return new Intl.DateTimeFormat("es", { dateStyle: "medium", timeStyle: "short" }).format(date);
}

async function apiError(response: Response, fallback: string): Promise<string> {
  const payload = (await response.json().catch(() => ({}))) as ApiError;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail)) {
    return payload.detail.map((item) => item.msg ?? "Dato no válido").join(" ");
  }
  return fallback;
}

const generalFields: Array<{ key: keyof Omit<GeneralFields, "participants_count">; label: string; type?: string }> = [
  { key: "academic_year", label: "Curso académico" },
  { key: "activity_type", label: "Tipo de actividad" },
  { key: "title", label: "Título" },
  { key: "executing_cems", label: "CEMS que ejecutó" },
  { key: "venue", label: "Sede" },
  { key: "execution_level", label: "Nivel de ejecución" },
  { key: "teaching_hours", label: "No. de horas impartidas", type: "number" },
  { key: "start_date", label: "Fecha de inicio", type: "date" },
  { key: "end_date", label: "Fecha de terminación", type: "date" },
  { key: "student_credits", label: "Créditos a otorgar a los cursistas", type: "number" },
  { key: "ruling", label: "Dictamen" },
];

// Componente de INF-01: importo, reviso y guardo el informe CR-03 como borrador.
export default function ReportImport() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [drafts, setDrafts] = useState<DraftSummary[]>([]);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [savingDraft, setSavingDraft] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [draftsError, setDraftsError] = useState("");
  const [editingDraftId, setEditingDraftId] = useState<number | null>(null);
  const [isDraggingFile, setIsDraggingFile] = useState(false);
  const [loadingDrafts, setLoadingDrafts] = useState(false);
  const [openingDraftId, setOpeningDraftId] = useState<number | null>(null);

  async function loadDrafts() {
    setDraftsError("");
    setLoadingDrafts(true);
    try {
      const response = await fetch("/api/reports/drafts", { credentials: "include" });
      if (!response.ok) throw new Error(await apiError(response, "No se pudieron consultar los borradores."));
      setDrafts((await response.json()) as DraftSummary[]);
    } catch (reason) {
      setDraftsError(reason instanceof Error ? reason.message : "No se pudieron consultar los borradores.");
    } finally {
      setLoadingDrafts(false);
    }
  }

  useEffect(() => {
    void loadDrafts();
  }, []);

  function selectFile(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
    setPreview(null);
    setEditingDraftId(null);
    setError("");
    setFeedback("");
  }

  async function openDraft(draftId: number) {
    setError("");
    setFeedback("");
    setOpeningDraftId(draftId);
    try {
      const response = await fetch(`/api/reports/drafts/${draftId}`, {
        credentials: "include",
      });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo recuperar el borrador."));
      setPreview((await response.json()) as ImportPreview);
      setEditingDraftId(draftId);
      setSelectedFile(null);
      const fileInput = document.getElementById("cr03-file") as HTMLInputElement | null;
      if (fileInput) fileInput.value = "";
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo recuperar el borrador.");
    } finally {
      setOpeningDraftId(null);
    }
  }

  async function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setFeedback("");
    setPreview(null);
    if (!selectedFile) {
      setError("Selecciona el documento CR-03 en formato DOCX.");
      return;
    }
    if (!selectedFile.name.toLowerCase().endsWith(".docx")) {
      setError("Solo se admite un documento con extensión .docx.");
      return;
    }

    setLoadingPreview(true);
    try {
      const form = new FormData();
      form.append("document", selectedFile);
      const response = await fetch("/api/reports/import/preview", {
        method: "POST",
        credentials: "include",
        body: form,
      });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo analizar el CR-03."));
      setPreview((await response.json()) as ImportPreview);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo analizar el CR-03.");
    } finally {
      setLoadingPreview(false);
    }
  }

  function updateReportField(field: keyof Omit<GeneralFields, "participants_count">, value: string) {
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        report: { ...current.data.report, [field]: value || null },
      },
    }) : current);
  }

  function updateProfessor(index: number, field: keyof Omit<ProfessorRow, "table_number">, value: string) {
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        professors: current.data.professors.map((person, rowIndex) =>
          rowIndex === index ? { ...person, [field]: value || null } : person
        ),
      },
    }) : current);
  }

  function updateStudent(index: number, field: keyof Omit<StudentRow, "table_number">, value: string) {
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        students: current.data.students.map((person, rowIndex) =>
          rowIndex === index ? { ...person, [field]: value || null } : person
        ),
      },
    }) : current);
  }

  function updateViceDirector(value: string) {
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        approval: { ...current.data.approval, vice_director_name: value || null },
      },
    }) : current);
  }

  async function handleSaveDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!preview) return;
    setError("");
    setFeedback("");

    if (preview.data.professors.length === 0) {
      setError("El informe debe incluir al menos un profesor principal.");
      return;
    }

    const incompleteProfessor = preview.data.professors.findIndex((person) =>
      !person.full_name?.trim() || !person.identity_card?.trim()
      || !person.teaching_hours?.trim() || !person.credits_awarded?.trim()
    );
    if (incompleteProfessor >= 0) {
      setError(`Completa nombre, carné, horas y créditos del profesor ${incompleteProfessor + 1}.`);
      return;
    }

    const incompleteStudent = preview.data.students.findIndex((person) =>
      !person.full_name?.trim() || !person.identity_card?.trim()
      || !person.origin?.trim() || !person.grade?.trim() || !person.specialty?.trim()
    );
    if (incompleteStudent >= 0) {
      setError(`Completa nombre, carné, procedencia, nota y especialidad del cursista ${incompleteStudent + 1}.`);
      return;
    }

    const report = preview.data.report;
    const payload = {
      ...report,
      participants_count: undefined,
      teaching_hours: report.teaching_hours || null,
      student_credits: report.student_credits || null,
      start_date: report.start_date || null,
      end_date: report.end_date || null,
      professors: preview.data.professors.map(({ full_name, identity_card, teaching_hours, credits_awarded }) => ({
        full_name, identity_card, teaching_hours, credits_awarded,
      })),
      students: preview.data.students.map(({ full_name, identity_card, origin, grade, specialty }) => ({
        full_name, identity_card, origin, grade, specialty,
      })),
      vice_director_name: preview.data.approval.vice_director_name,
    };

    setSavingDraft(true);
    try {
      const updatingDraft = editingDraftId !== null;
      const response = await fetch(
        updatingDraft ? `/api/reports/drafts/${editingDraftId}` : "/api/reports/drafts",
        {
          method: updatingDraft ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify(payload),
        },
      );
      if (!response.ok) throw new Error(await apiError(response, "No se pudo guardar el borrador."));
      const result = (await response.json()) as { id: number };
      setFeedback(
        updatingDraft
          ? `El borrador N.º ${result.id} se actualizó correctamente.`
          : `El informe se guardó como borrador N.º ${result.id}. No se asignaron posiciones físicas.`,
      );
      setPreview(null);
      setEditingDraftId(null);
      setSelectedFile(null);
      const fileInput = document.getElementById("cr03-file") as HTMLInputElement | null;
      if (fileInput) fileInput.value = "";
      await loadDrafts();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo guardar el borrador.");
    } finally {
      setSavingDraft(false);
    }
  }

  return (
    <section className="page-content reports-page page-transition" aria-labelledby="page-title">
      <div className="page-heading">
        <p className="eyebrow">INF-01 · Importación de informes</p>
        <h1 id="page-title">Informes CR-03</h1>
        <p className="page-description">
          Importa el documento oficial, revisa sus datos y guárdalo como borrador.
          El registro físico se realiza posteriormente.
        </p>
      </div>

      <section className="reports-panel" aria-labelledby="import-title">
        <div>
          <p className="card-kicker">Documento oficial</p>
          <h2 id="import-title">Importar informe CR-03</h2>
          <p>Selecciona un archivo DOCX. El análisis se realiza localmente y no modifica el registro físico.</p>
        </div>
        <form className="report-upload-form" onSubmit={handlePreview} aria-busy={loadingPreview}>
          <div
            className={`upload-dropzone${isDraggingFile ? " upload-dropzone-active" : ""}`}
            onDragOver={(event: DragEvent<HTMLDivElement>) => { event.preventDefault(); setIsDraggingFile(true); }}
            onDragLeave={(event: DragEvent<HTMLDivElement>) => {
              const nextTarget = event.relatedTarget as Node | null;
              if (!nextTarget || !event.currentTarget.contains(nextTarget)) setIsDraggingFile(false);
            }}
            onDrop={(event: DragEvent<HTMLDivElement>) => {
              event.preventDefault();
              setIsDraggingFile(false);
              const file = event.dataTransfer.files[0] ?? null;
              if (file) {
                setSelectedFile(file);
                setPreview(null);
                setEditingDraftId(null);
                setError("");
                setFeedback("");
              }
            }}
          >
            <span className="upload-dropzone-icon" aria-hidden="true">DOCX</span>
            <div className="upload-dropzone-copy">
              <label className="field-label" htmlFor="cr03-file">Documento CR-03 (.docx)</label>
              <p>Arrastra el documento aquí o selecciónalo desde tu equipo.</p>
            </div>
            <input id="cr03-file" type="file" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={selectFile} />
          </div>
          {selectedFile && <p className="field-hint selected-file-status" role="status" aria-live="polite">Archivo seleccionado: {selectedFile.name}</p>}
          <button className="primary-button" type="submit" disabled={loadingPreview}>
            {loadingPreview ? "Analizando documento..." : "Analizar documento"}
          </button>
        </form>
      </section>

      {error && <p className="form-feedback form-feedback-error" role="alert">{error}</p>}
      {feedback && <p className="form-feedback form-feedback-success" role="status">{feedback}</p>}

      {preview && (
        <section className="report-review-panel" aria-labelledby="review-title">
          <div className="report-review-heading">
            <div>
              <p className="card-kicker">Revisión antes de guardar</p>
              <h2 id="review-title">Datos extraídos del CR-03</h2>
              <p>Verifica y corrige los datos. Los campos de libro y folio no se importan.</p>
            </div>
            <div className="report-review-metrics" aria-label="Resumen de datos extraídos">
              <span className="report-count">{preview.data.professors.length} profesores</span>
              <span className="report-count">{preview.data.students.length} cursistas</span>
              <span className={`report-count ${preview.warnings.length > 0 ? "report-count-warning" : "report-count-clear"}`}>
                {preview.warnings.length > 0
                  ? `${preview.warnings.length} observaciones`
                  : "Sin observaciones"}
              </span>
            </div>
          </div>

          {preview.warnings.length > 0 && (
            <div className="report-warnings" role="status">
              <strong>Datos que requieren revisión</strong>
              <ul>{preview.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul>
            </div>
          )}

          <form className="report-review-form" onSubmit={handleSaveDraft} aria-busy={savingDraft}>
            <h3>Datos generales</h3>
            <div className="report-fields-grid">
              {generalFields.map((field) => (
                <label className="report-field" key={field.key}>
                  <span>{field.label}</span>
                  <input
                    type={field.type ?? "text"}
                    step={field.type === "number" ? "any" : undefined}
                    value={preview.data.report[field.key] ?? ""}
                    onChange={(event) => updateReportField(field.key, event.target.value)}
                  />
                </label>
              ))}
              <label className="report-field">
                <span>No. de participantes (calculado)</span>
                <input type="number" value={preview.data.report.participants_count} readOnly />
              </label>
            </div>

            <h3>Profesores que impartieron la actividad ({preview.data.professors.length})</h3>
            {preview.data.professors.length === 0 && <p className="field-hint">No se identificaron profesores.</p>}
            {preview.data.professors.map((person, index) => (
              <fieldset className="report-person-card" key={index}>
                <legend>Profesor {index + 1}{index === 0 ? " · Principal" : ""}</legend>
                <div className="report-fields-grid">
                  <label className="report-field"><span>Nombres y apellidos</span><input value={person.full_name ?? ""} onChange={(event) => updateProfessor(index, "full_name", event.target.value)} /></label>
                  <label className="report-field"><span>Carné de identidad</span><input value={person.identity_card ?? ""} onChange={(event) => updateProfessor(index, "identity_card", event.target.value)} /></label>
                  <label className="report-field"><span>Horas impartidas</span><input type="number" step="any" value={person.teaching_hours ?? ""} onChange={(event) => updateProfessor(index, "teaching_hours", event.target.value)} /></label>
                  <label className="report-field"><span>Créditos otorgados</span><input type="number" step="any" value={person.credits_awarded ?? ""} onChange={(event) => updateProfessor(index, "credits_awarded", event.target.value)} /></label>
                </div>
              </fieldset>
            ))}

            <h3>Relación de cursistas con evaluación satisfactoria ({preview.data.students.length})</h3>
            {preview.data.students.length === 0 && <p className="field-hint">No se identificaron cursistas.</p>}
            {preview.data.students.map((person, index) => (
              <fieldset className="report-person-card" key={index}>
                <legend>Cursista {index + 1}</legend>
                <div className="report-fields-grid">
                  <label className="report-field"><span>Nombres y apellidos</span><input value={person.full_name ?? ""} onChange={(event) => updateStudent(index, "full_name", event.target.value)} /></label>
                  <label className="report-field"><span>Carné de identidad</span><input value={person.identity_card ?? ""} onChange={(event) => updateStudent(index, "identity_card", event.target.value)} /></label>
                  <label className="report-field"><span>Procedencia</span><input value={person.origin ?? ""} onChange={(event) => updateStudent(index, "origin", event.target.value)} /></label>
                  <label className="report-field"><span>Nota</span><input value={person.grade ?? ""} onChange={(event) => updateStudent(index, "grade", event.target.value)} /></label>
                  <label className="report-field"><span>Especialidad</span><input value={person.specialty ?? ""} onChange={(event) => updateStudent(index, "specialty", event.target.value)} /></label>
                </div>
              </fieldset>
            ))}

            <h3>Visto bueno</h3>
            <label className="report-field report-approval-field">
              <span>Vice Director Docente de la Institución Sede</span>
              <input value={preview.data.approval.vice_director_name ?? ""} onChange={(event) => updateViceDirector(event.target.value)} />
            </label>
            <p className="field-hint">
              El coordinador o profesor principal se toma del primer profesor. Las firmas no se importan automáticamente.
            </p>
            <button className="primary-button" type="submit" disabled={savingDraft}>
              {savingDraft ? "Guardando borrador..." : editingDraftId !== null ? "Actualizar borrador" : "Guardar como borrador"}
            </button>
          </form>
        </section>
      )}

      <section className="reports-panel drafts-panel" aria-labelledby="drafts-title">
        <div className="report-review-heading">
          <div>
            <p className="card-kicker">Informes pendientes</p>
            <h2 id="drafts-title">Borradores guardados</h2>
          </div>
          <button className="logout-button" type="button" onClick={() => void loadDrafts()} disabled={loadingDrafts || savingDraft}>
            {loadingDrafts ? "Actualizando..." : "Actualizar"}
          </button>
        </div>
        {draftsError && <p className="registry-error" role="alert">{draftsError}</p>}
        {loadingDrafts && drafts.length === 0 ? (
          <p className="detail-placeholder" role="status">Cargando borradores guardados...</p>
        ) : drafts.length === 0 ? (
          <p className="detail-placeholder">Todavía no hay borradores guardados.</p>
        ) : (
          <ul className="draft-list">
            {drafts.map((draft) => (
              <li key={draft.id}>
                <div>
                  <strong>{draft.title || "Informe sin título"}</strong>
                  <span>{draft.academic_year || "Curso académico pendiente"} · {draft.professors_count} profesores · {draft.students_count} cursistas</span>
                  <time className="draft-created" dateTime={draft.created_at}>Creado el {formatDraftDate(draft.created_at)}</time>
                </div>
                <div className="draft-actions">
                  <span className="draft-status">Borrador</span>
                  <button className="text-button" type="button" aria-label={openingDraftId === draft.id ? `Abriendo ${draft.title || `informe ${draft.id}`}` : `Abrir y editar: ${draft.title || `informe ${draft.id}`}`} onClick={() => void openDraft(draft.id)} disabled={openingDraftId !== null || savingDraft}>
                    {openingDraftId === draft.id ? "Abriendo..." : "Abrir y editar"}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </section>
  );
}
