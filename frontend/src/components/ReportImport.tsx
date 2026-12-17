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
  participants_count: number | null;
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
  registered?: { registered_at: string | null; book_year: number | null };
  physical_assignments?: Array<{
    person_name: string;
    person_type: string;
    sequence_number: number;
    volume_number: number;
    folio_number: number;
    position_number: number;
  }>;
};

type ReportSummary = {
  id: number;
  title: string | null;
  academic_year: string | null;
  status: "DRAFT" | "REGISTERED";
  professors_count: number;
  students_count: number;
  corrections_count?: number;
  created_at: string;
  registered_at: string | null;
  book_year: number | null;
  first_position: { volume: number; folio: number; position: number } | null;
  last_position: { volume: number; folio: number; position: number } | null;
};

type ValidationIssue = { path: string; message: string };
type ListTab = "pending" | "registered";
type ReportImportProps = { onWorkingChange?: (working: boolean) => void };

type ApiError = { detail?: string | Array<{ msg?: string; loc?: Array<string | number> }> };
const FIELD_LABELS: Record<string,string> = {academic_year:"curso académico",activity_type:"tipo de actividad",title:"título",executing_cems:"CEMS que ejecutó",venue:"sede",execution_level:"nivel de ejecución",teaching_hours:"horas impartidas",student_credits:"créditos de los cursistas",participants_count:"número de participantes",declared_participants:"número de participantes",start_date:"fecha de inicio",end_date:"fecha de terminación",ruling:"dictamen",full_name:"nombres y apellidos",identity_card:"carné de identidad",origin:"procedencia",grade:"nota",specialty:"especialidad",credits_awarded:"créditos del profesor"};
function translateFieldNames(message:string):string{let result=message;for(const [key,label] of Object.entries(FIELD_LABELS))result=result.replaceAll(key,label);return result;}
function calculateCredits(hours:string|null):string|null{if(!hours?.trim())return null;const value=Number(hours.replace(",", "."));return Number.isFinite(value)&&value>=0?String(Math.floor(value/30)):null;}
function isValidAcademicYear(value:string|null):boolean{const normalized=value?.trim()??"";if(/^\d{4}$/.test(normalized))return true;const parts=normalized.split("-");return Boolean(parts.length===2&&/^\d{4}$/.test(parts[0])&&/^\d{4}$/.test(parts[1])&&Number(parts[1])===Number(parts[0])+1);}
function todayIsoDate():string{const date=new Date();return [date.getFullYear(),String(date.getMonth()+1).padStart(2,"0"),String(date.getDate()).padStart(2,"0")].join("-");}
function yesterdayIsoDate():string{const date=new Date();date.setDate(date.getDate()-1);return [date.getFullYear(),String(date.getMonth()+1).padStart(2,"0"),String(date.getDate()).padStart(2,"0")].join("-");}
function sanitizeNumericInput(value:string,allowDecimal=true):string{const cleaned=value.replace(allowDecimal?/[^0-9.,]/g:/[^0-9]/g,"");if(!allowDecimal)return cleaned;const separator=cleaned.search(/[.,]/);return separator<0?cleaned:cleaned.slice(0,separator+1)+cleaned.slice(separator+1).replace(/[.,]/g,"");}

const PAGE_SIZE = 25;

const generalFields: Array<{
  key: keyof Omit<GeneralFields, "participants_count">;
  label: string;
  type?: "number" | "date" | "text";
}> = [
  { key: "title", label: "Título" },
  { key: "academic_year", label: "Curso académico" },
  { key: "activity_type", label: "Tipo de actividad" },
  { key: "execution_level", label: "Nivel de ejecución" },
  { key: "executing_cems", label: "CEMS que ejecutó" },
  { key: "venue", label: "Sede" },
  { key: "ruling", label: "Dictamen" },
  { key: "teaching_hours", label: "No. de horas impartidas", type: "number" },
  { key: "student_credits", label: "Créditos a otorgar a los cursistas", type: "number" },
  { key: "start_date", label: "Fecha de inicio", type: "date" },
  { key: "end_date", label: "Fecha de terminación", type: "date" },
];

function formatDate(value: string | null): string {
  if (!value) return "No disponible";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "No disponible";
  return new Intl.DateTimeFormat("es", { dateStyle: "medium", timeStyle: "short" }).format(date);
}

function formatNumber(value: string | null): string {
  if (value === null || value.trim() === "") return "";
  const normalized = value.trim().replace(",", ".");
  if (!/^-?\d+(?:\.\d+)?$/.test(normalized)) return value;
  return normalized.replace(/(\.\d*?[1-9])0+$/, "$1").replace(/\.0+$/, "");
}

function decimalPayload(value: string | null): string | null {
  if (value === null || value.trim() === "") return null;
  const normalized = value.trim().replace(",", ".");
  return /^-?\d+(?:\.\d+)?$/.test(normalized) && Number.isFinite(Number(normalized))
    ? normalized
    : null;
}

function buildDraftPayload(preview: ImportPreview) {
  const report = preview.data.report;
  return {
    ...report,
    teaching_hours: decimalPayload(report.teaching_hours),
    student_credits: decimalPayload(calculateCredits(report.teaching_hours)),
    participants_count: preview.data.students.length,
    start_date: report.start_date || null,
    end_date: report.end_date || null,
    professors: preview.data.professors.map(({ full_name, identity_card, teaching_hours, credits_awarded }) => ({
      full_name, identity_card, teaching_hours: decimalPayload(teaching_hours),
      credits_awarded: decimalPayload(credits_awarded),
    })),
    students: preview.data.students.map(({ full_name, identity_card, origin, grade, specialty }) => ({
      full_name, identity_card, origin, grade, specialty,
    })),
    vice_director_name: preview.data.approval.vice_director_name,
  };
}

async function apiError(response: Response, fallback: string): Promise<string> {
  const payload = (await response.json().catch(() => ({}))) as ApiError;
  if (typeof payload.detail === "string") return translateFieldNames(payload.detail);
  if (Array.isArray(payload.detail)) return payload.detail.map((item) => { const field=item.loc?.[item.loc.length-1]; const label=typeof field==="string"?FIELD_LABELS[field]:undefined; return label ? "El campo «"+label+"» contiene un valor no válido." : "Hay un dato que no tiene un formato válido."; }).join(" ");
  return fallback;
}

function collectValidationIssues(preview: ImportPreview): ValidationIssue[] {
  const issues: ValidationIssue[] = [];
  const report = preview.data.report;
  const requiredFields: Array<keyof Omit<GeneralFields, "participants_count">> = [
    "academic_year", "activity_type", "title", "executing_cems", "venue",
    "execution_level", "start_date", "end_date", "ruling",
  ];
  requiredFields.forEach((field) => { if(!report[field]?.trim()) issues.push({path:`report.${field}`,message:"Falta completar el campo "+FIELD_LABELS[field]+"."}); });
  if(report.academic_year?.trim()&&!isValidAcademicYear(report.academic_year)) issues.push({path:"report.academic_year",message:"Introduce un año de cuatro cifras o dos años consecutivos separados por un guion."});
  for (const field of ["teaching_hours"] as const) {
    const raw = report[field];
    const value = raw === null || raw.trim() === "" ? Number.NaN : Number(raw.replace(",", "."));
    if (!Number.isFinite(value) || value < 0) {
      issues.push({ path: `report.${field}`, message: field === "teaching_hours"
        ? "Las horas de la actividad deben ser un número igual o mayor que cero."
        : "Los créditos a otorgar a los cursistas deben ser un número igual o mayor que cero." });
    }
  }
  if(report.participants_count!==preview.data.students.length) issues.push({path:"report.participants_count",message:"El número de participantes se calcula automáticamente contando los cursistas."});
  if(report.student_credits!==calculateCredits(report.teaching_hours)) issues.push({path:"report.student_credits",message:"Los créditos de los cursistas se calculan automáticamente a partir de las horas impartidas."});
  if (report.start_date && report.start_date > todayIsoDate()) {
    issues.push({ path: "report.start_date", message: "La fecha de inicio no puede ser posterior al día de hoy." });
  }
  if (report.start_date && report.end_date && report.end_date < report.start_date) {
    issues.push({ path: "report.end_date", message: "La fecha de terminación no puede ser anterior a la fecha de inicio." });
  }
  if (report.end_date && report.end_date > yesterdayIsoDate()) {
    issues.push({ path: "report.end_date", message: "La fecha de terminación debe ser anterior al día de hoy." });
  }
  if (!preview.data.approval.vice_director_name?.trim()) {
    issues.push({ path: "approval.vice_director_name", message: "Debe completar el nombre del Vice Director Docente para registrar el informe." });
  }
  if (preview.data.professors.length === 0) {
    issues.push({ path: "professors", message: "El informe debe incluir al menos un profesor." });
  }
  preview.data.professors.forEach((person, index) => {
    const prefix = `professors.${index}`;
    if (!person.full_name?.trim()) issues.push({ path: `${prefix}.full_name`, message: `Falta el nombre del profesor ${index + 1}.` });
    if (!/^\d{11}$/.test(person.identity_card ?? "")) issues.push({ path: `${prefix}.identity_card`, message: `El carné del profesor ${index + 1} debe contener exactamente 11 dígitos.` });
    const hours = Number((person.teaching_hours ?? "").replace(",", "."));
    if (!person.teaching_hours?.trim() || !Number.isFinite(hours) || hours < 0) {
      issues.push({ path: `${prefix}.teaching_hours`, message: `Las horas del profesor ${index + 1} deben ser un número igual o mayor que cero.` });
    }
    const professorCredits=Number((person.credits_awarded??"").replace(",","."));
    if(!person.credits_awarded?.trim()||!Number.isFinite(professorCredits)||professorCredits<0) issues.push({path:`${prefix}.credits_awarded`,message:`Los créditos del profesor ${index+1} deben estar informados y ser un número igual o mayor que cero.`});
  });
  preview.data.students.forEach((person, index) => {
    const prefix = `students.${index}`;
    if (!person.full_name?.trim()) issues.push({ path: `${prefix}.full_name`, message: `Falta el nombre del cursista ${index + 1}.` });
    if (!/^\d{11}$/.test(person.identity_card ?? "")) issues.push({ path: `${prefix}.identity_card`, message: `El carné del cursista ${index + 1} debe contener exactamente 11 dígitos.` });
    if (!person.origin?.trim()) issues.push({ path: `${prefix}.origin`, message: `Falta la procedencia del cursista ${index + 1}.` });
    const grade = Number((person.grade ?? "").replace(",", "."));
    if (!person.grade?.trim() || ![3, 4, 5].includes(grade)) {
      issues.push({ path: `${prefix}.grade`, message: `La nota del cursista ${index + 1} solo puede ser 3, 4 o 5.` });
    }
    if (!person.specialty?.trim()) issues.push({ path: `${prefix}.specialty`, message: `Falta la especialidad del cursista ${index + 1}.` });
  });
  return issues;
}

function getIssue(issues: ValidationIssue[], path: string): string | undefined {
  return issues.find((issue) => issue.path === path)?.message;
}

function getActiveImportWarnings(preview: ImportPreview): string[] {
  return preview.warnings.filter((warning) => {
    const generalMissing = warning.match(/^Falta completar el campo general: (.+)[.]$/);
    if(generalMissing){const field=Object.entries(FIELD_LABELS).find(([,label])=>label===generalMissing[1])?.[0] as keyof Omit<GeneralFields,"participants_count">|undefined;return field?!preview.data.report[field]?.trim():true;}

    if (warning.startsWith("El valor de las horas impartidas no es un número válido:")) {
      const hours = Number((preview.data.report.teaching_hours ?? "").replace(",", "."));
      return !Number.isFinite(hours) || hours < 0;
    }

    const identityIssue = warning.match(/El carné de identidad de la fila (\d+) de (profesores|cursistas) debe contener exactamente 11 dígitos/i);
    if (identityIssue) {
      const rowNumber = Number(identityIssue[1]);
      const people = identityIssue[2].toLowerCase() === "profesores"
        ? preview.data.professors
        : preview.data.students;
      const person = people.find((item) => item.table_number === rowNumber);
      return !/^\d{11}$/.test(person?.identity_card ?? "");
    }

    const incompleteRow = warning.match(/^La fila (\d+) de (profesores|cursistas) necesita completar: (.+)\.$/i);
    if (incompleteRow) {
      const rowNumber = Number(incompleteRow[1]);
      const fields = incompleteRow[3].split(",").map((label) => {const normalized=label.trim().toLowerCase();if(normalized==="créditos"||normalized==="creditos")return "credits_awarded";return Object.entries(FIELD_LABELS).find(([,translated])=>translated.toLowerCase()===normalized)?.[0]??normalized;});
      const people = incompleteRow[2].toLowerCase() === "profesores"
        ? preview.data.professors
        : preview.data.students;
      const person = people.find((item) => item.table_number === rowNumber);
      if (!person) return true;
      return fields.some((field) => {
        const value = person[field as keyof typeof person];
        return typeof value !== "string" || !value.trim();
      });
    }

    const invalidProfessorCredits = warning.match(/^El profesor (\d+) tiene créditos no válidos\.$/i);
    if (invalidProfessorCredits) {
      const person = preview.data.professors.find((item) => item.table_number === Number(invalidProfessorCredits[1]));
      const credits = Number((person?.credits_awarded ?? "").replace(",", "."));
      return !person?.credits_awarded?.trim() || !Number.isFinite(credits) || credits < 0;
    }

    const invalidProfessorHours = warning.match(/^El profesor (\d+) tiene horas impartidas no válidas\.$/i);
    if (invalidProfessorHours) {
      const person = preview.data.professors.find((item) => item.table_number === Number(invalidProfessorHours[1]));
      const hours = Number((person?.teaching_hours ?? "").replace(",", "."));
      return !Number.isFinite(hours) || hours < 0;
    }

    if (warning === "El número de participantes declarado no coincide con la cantidad de cursistas identificados.") {
      return preview.data.report.participants_count !== preview.data.students.length;
    }

    const invalidGeneralNumber = warning.match(/^El valor de ([a-z_]+) no es un número válido:/);
    if (invalidGeneralNumber?.[1] === "declared_participants") return preview.data.report.participants_count === null;
    if (invalidGeneralNumber && invalidGeneralNumber[1] !== "declared_participants") {
      const field = invalidGeneralNumber[1] as keyof Omit<GeneralFields, "participants_count">;
      const value = preview.data.report[field];
      const number = Number((value ?? "").replace(",", "."));
      return !Number.isFinite(number) || number < 0;
    }

    const invalidDate = warning.match(/^La fecha (de inicio|de terminación) no se pudo interpretar:/);
    if (invalidDate) {
      const value = preview.data.report[invalidDate[1] as "start_date" | "end_date"];
      return !value || !/^\d{4}-\d{2}-\d{2}$/.test(value);
    }

    if (warning === "La fecha de terminación es anterior a la fecha de inicio.") {
      const { start_date, end_date } = preview.data.report;
      return Boolean(start_date && end_date && end_date < start_date);
    }
    if (warning.includes("curso académico")) return Boolean(preview.data.report.academic_year?.trim()&&!isValidAcademicYear(preview.data.report.academic_year));
    if (warning.toLowerCase().includes("vicedirector") || warning.toLowerCase().includes("vice director")) return !preview.data.approval.vice_director_name?.trim();

    return true;
  });
}


function isWarningCoveredByValidation(warning: string): boolean {
  // Las incidencias de campos se presentan en el resumen de validación, que además enlaza visualmente con el campo afectado.
  return /^(Falta completar el campo general:|El valor de las horas impartidas no es un número válido:|El carné de identidad de la fila \d+ de (profesores|cursistas) debe contener exactamente 11 dígitos\.|La fila \d+ de (profesores|cursistas) necesita completar:|El profesor \d+ tiene (créditos|horas impartidas) no válidos\.|La fecha (start_date|end_date) no se pudo interpretar:|La fecha de terminación es anterior a la fecha de inicio\.)/i.test(warning)
    || warning.toLowerCase().includes("curso académico")
    || warning.toLowerCase().includes("vicedirector")
    || warning.toLowerCase().includes("vice director");
}

function locationLabel(position: ReportSummary["first_position"]): string {
  return position
    ? `Tomo ${position.volume} · Folio ${position.folio} · Posición ${position.position}`
    : "Sin ubicación disponible";
}

// Mantengo un solo informe activo para evitar que una nueva importación sustituya una revisión en curso.
export default function ReportImport({ onWorkingChange }: ReportImportProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [drafts, setDrafts] = useState<ReportSummary[]>([]);
  const [registered, setRegistered] = useState<ReportSummary[]>([]);
  const [tab, setTab] = useState<ListTab>("pending");
  const [loadingLists, setLoadingLists] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [savingDraft, setSavingDraft] = useState(false);
  const [registering, setRegistering] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [listsError, setListsError] = useState("");
  const [editingDraftId, setEditingDraftId] = useState<number | null>(null);
  const [isReadOnly, setIsReadOnly] = useState(false);
  const [isDraggingFile, setIsDraggingFile] = useState(false);
  const [openingReportId, setOpeningReportId] = useState<number | null>(null);
  const [deletingDraftId, setDeletingDraftId] = useState<number | null>(null);
  const [isDirty, setIsDirty] = useState(false);
  const [professorPage, setProfessorPage] = useState(0);
  const [studentPage, setStudentPage] = useState(0);
  const [validationAttempted, setValidationAttempted] = useState(false);

  const hasActiveReport = selectedFile !== null || preview !== null;
  const isReportOpen = preview !== null;
  const activeList = tab === "pending" ? drafts : registered;
  const validationIssues = preview ? collectValidationIssues(preview) : [];
  const activeImportWarnings = preview ? getActiveImportWarnings(preview).filter((warning) => !isWarningCoveredByValidation(warning)) : [];
  const visibleValidationIssues = validationIssues;

  useEffect(() => {
    onWorkingChange?.(isReportOpen);
    return () => onWorkingChange?.(false);
  }, [isReportOpen, onWorkingChange]);

  async function loadReports() {
    setListsError("");
    setLoadingLists(true);
    try {
      const [draftResponse, registeredResponse] = await Promise.all([
        fetch("/api/reports/drafts", { credentials: "include" }),
        fetch("/api/reports/registered", { credentials: "include" }),
      ]);
      if (!draftResponse.ok) throw new Error(await apiError(draftResponse, "No se pudieron consultar los informes pendientes."));
      if (!registeredResponse.ok) throw new Error(await apiError(registeredResponse, "No se pudieron consultar los informes registrados."));
      setDrafts((await draftResponse.json()) as ReportSummary[]);
      setRegistered((await registeredResponse.json()) as ReportSummary[]);
    } catch (reason) {
      setListsError(reason instanceof Error ? reason.message : "No se pudieron consultar las listas de informes.");
    } finally {
      setLoadingLists(false);
    }
  }

  useEffect(() => {
    void loadReports();
  }, []);

  function clearActiveReport() {
    setSelectedFile(null);
    setPreview(null);
    setEditingDraftId(null);
    setIsReadOnly(false);
    setIsDirty(false);
    setValidationAttempted(false);
    setError("");
    const fileInput = document.getElementById("cr03-file") as HTMLInputElement | null;
    if (fileInput) fileInput.value = "";
  }

  function closeActiveReport() {
    if ((isDirty || selectedFile) && !window.confirm("Hay cambios o un documento sin guardar. ¿Deseas salir y descartarlos?")) return;
    clearActiveReport();
  }

  function selectFile(event: ChangeEvent<HTMLInputElement>) {
    if (hasActiveReport) return;
    setSelectedFile(event.target.files?.[0] ?? null);
    setError("");
    setFeedback("");
    setEditingDraftId(null);
    setIsDirty(false);
  }

  function dropFile(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDraggingFile(false);
    if (hasActiveReport || event.dataTransfer.files.length === 0) return;
    setSelectedFile(event.dataTransfer.files[0]);
    setError("");
    setFeedback("");
    setIsDirty(false);
  }

  async function openDraft(draftId: number) {
    if (hasActiveReport) return;
    setError("");
    setFeedback("");
    setOpeningReportId(draftId);
    try {
      const response = await fetch(`/api/reports/drafts/${draftId}`, { credentials: "include" });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo recuperar el informe pendiente."));
      setPreview((await response.json()) as ImportPreview);
      setEditingDraftId(draftId);
      setSelectedFile(null);
      setIsReadOnly(false);
      setIsDirty(false);
      setValidationAttempted(false);
      setProfessorPage(0);
      setStudentPage(0);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo recuperar el informe pendiente.");
    } finally {
      setOpeningReportId(null);
    }
  }

  async function openRegistered(reportId: number) {
    if (hasActiveReport) return;
    setError("");
    setOpeningReportId(reportId);
    try {
      const response = await fetch(`/api/reports/registered/${reportId}`, { credentials: "include" });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo consultar el informe registrado."));
      setPreview((await response.json()) as ImportPreview);
      setEditingDraftId(null);
      setSelectedFile(null);
      setIsReadOnly(true);
      setIsDirty(false);
      setProfessorPage(0);
      setStudentPage(0);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo consultar el informe registrado.");
    } finally {
      setOpeningReportId(null);
    }
  }

  async function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setFeedback("");
    if (preview) {
      setError("Cierra el informe actual antes de importar otro documento.");
      return;
    }
    if (!selectedFile) {
      setError("Selecciona el documento CR-03 en formato DOCX.");
      return;
    }
    const extension = selectedFile.name.split(".").pop()?.toLowerCase();
    if (extension !== "doc" && extension !== "docx") {
      setError("Solo se admiten documentos con extensión .doc o .docx.");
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
      setIsReadOnly(false);
      setIsDirty(false);
      setValidationAttempted(false);
      setProfessorPage(0);
      setStudentPage(0);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo analizar el CR-03.");
    } finally {
      setLoadingPreview(false);
    }
  }

  function updateReportField(field: keyof Omit<GeneralFields, "participants_count">, value: string) {
    setIsDirty(true);
    setPreview((current) => {
      if (!current) return current;
      const report = { ...current.data.report, [field]: value || null };
      if(field==="teaching_hours") report.student_credits=calculateCredits(value||null);
      return { ...current, data: { ...current.data, report } };
    });
  }

  function updateProfessor(index: number, field: keyof Omit<ProfessorRow, "table_number">, value: string) {
    setIsDirty(true);
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        professors: current.data.professors.map((person, rowIndex) => {
          if (rowIndex !== index) return person;
          const updated = { ...person, [field]: value || null };
          if (field === "identity_card") updated.identity_card = value.replace(/\D/g, "").slice(0, 11);
          return updated;
        }),
      },
    }) : current);
  }

  function updateStudent(index: number, field: keyof Omit<StudentRow, "table_number">, value: string) {
    setIsDirty(true);
    setPreview((current) => current ? ({
      ...current,
      data: {
        ...current.data,
        students: current.data.students.map((person, rowIndex) =>
          rowIndex === index
            ? { ...person, [field]: field === "identity_card" ? value.replace(/\D/g, "").slice(0, 11) || null : value || null }
            : person
        ),
      },
    }) : current);
  }

  function updateViceDirector(value: string) {
    setIsDirty(true);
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
    if (!preview || isReadOnly) return;
    setError("");
    setFeedback("");
    setValidationAttempted(true);
    const missingGroups = [
      ...(preview.data.professors.length === 0 ? ["al menos un profesor"] : []),
      ...(preview.data.students.length === 0 ? ["al menos un cursista"] : []),
    ];
    const missingGeneralFields = validationIssues.filter((issue) => issue.path.startsWith("report."));
    if (missingGroups.length > 0 || missingGeneralFields.length > 0) {
      const requirements = [
        ...missingGroups,
        ...(missingGeneralFields.length > 0 ? ["completar los datos generales de la parte superior"] : []),
      ];
      setError(`No se puede guardar como pendiente. Se requiere ${requirements.join(" y ")}.`);
      return;
    }
    setSavingDraft(true);
    try {
      const updatingDraft = editingDraftId !== null;
      const response = await fetch(
        updatingDraft ? `/api/reports/drafts/${editingDraftId}` : "/api/reports/drafts",
        {
          method: updatingDraft ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify(buildDraftPayload(preview)),
        },
      );
      if (!response.ok) throw new Error(await apiError(response, "No se pudo guardar el informe pendiente."));
      const result = (await response.json()) as { id: number };
      const remaining = validationIssues.length;
      setFeedback(
        updatingDraft
          ? `El informe pendiente N.º ${result.id} se actualizó. Quedan ${remaining} correcciones por completar.`
          : `El informe se guardó como pendiente N.º ${result.id}. Quedan ${remaining} correcciones por completar.`,
      );
      clearActiveReport();
      await loadReports();
      setTab("pending");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo guardar el informe pendiente.");
    } finally {
      setSavingDraft(false);
    }
  }

  async function handleRegister() {
    if (!preview || isReadOnly || savingDraft) return;
    setError("");
    setFeedback("");
    setValidationAttempted(true);
    if (validationIssues.length > 0) {
      setError(`No se puede registrar todavía. Hay ${validationIssues.length} correcciones pendientes; revisa los campos señalados.`);
      return;
    }

    setSavingDraft(true);
    setRegistering(true);
    try {
      const updatingDraft = editingDraftId !== null;
      const saveResponse = await fetch(
        updatingDraft ? `/api/reports/drafts/${editingDraftId}` : "/api/reports/drafts",
        {
          method: updatingDraft ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify(buildDraftPayload(preview)),
        },
      );
      if (!saveResponse.ok) throw new Error(await apiError(saveResponse, "No se pudieron guardar las correcciones antes del registro."));
      const saved = (await saveResponse.json()) as { id: number };
      setEditingDraftId(saved.id);

      const response = await fetch(`/api/reports/drafts/${saved.id}/register`, {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo registrar el informe."));
      const result = (await response.json()) as { id: number; book_year: number };
      setFeedback(`El informe N.º ${result.id} se registró correctamente en el Libro ${result.book_year}.`);
      clearActiveReport();
      await loadReports();
      setTab("registered");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo registrar el informe.");
    } finally {
      setSavingDraft(false);
      setRegistering(false);
    }
  }

  async function deleteDraft(draft: ReportSummary) {
    if (hasActiveReport || deletingDraftId !== null) return;
    const title = draft.title || `informe N.º ${draft.id}`;
    if (!window.confirm(`¿Eliminar definitivamente el informe pendiente «${title}»? Esta acción no se puede deshacer.`)) return;
    setError("");
    setFeedback("");
    setDeletingDraftId(draft.id);
    try {
      const response = await fetch(`/api/reports/drafts/${draft.id}`, {
        method: "DELETE",
        credentials: "include",
      });
      if (!response.ok) throw new Error(await apiError(response, "No se pudo eliminar el informe pendiente."));
      setFeedback(`El informe pendiente N.º ${draft.id} se eliminó correctamente.`);
      await loadReports();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo eliminar el informe pendiente.");
    } finally {
      setDeletingDraftId(null);
    }
  }

  const draftCount = drafts.length;
  const registeredCount = registered.length;
  const professorStart = professorPage * PAGE_SIZE;
  const studentStart = studentPage * PAGE_SIZE;
  const visibleProfessors = preview?.data.professors.slice(professorStart, professorStart + PAGE_SIZE) ?? [];
  const visibleStudents = preview?.data.students.slice(studentStart, studentStart + PAGE_SIZE) ?? [];
  const professorPages = Math.max(1, Math.ceil((preview?.data.professors.length ?? 0) / PAGE_SIZE));
  const studentPages = Math.max(1, Math.ceil((preview?.data.students.length ?? 0) / PAGE_SIZE));

  return (
    <section className={`page-content reports-page page-transition${isReportOpen ? " reports-page-editor" : ""}`} aria-labelledby="page-title">
      <div className="page-heading">
        <p className="eyebrow">Gestión de informes CR-03</p>
        <h1 id="page-title">Informes</h1>
        <p className="page-description">
          Importa, revisa y administra los informes CR-03. Los informes pendientes todavía no ocupan posiciones del registro físico.
        </p>
      </div>

      <section className="report-overview" aria-label="Resumen de informes">
        <article className="report-overview-card">
          <span>Total de informes</span>
          <strong>{draftCount + registeredCount}</strong>
          <small>Todos los estados</small>
        </article>
        <article className="report-overview-card">
          <span>Pendientes</span>
          <strong>{draftCount}</strong>
          <small>En revisión o preparación</small>
        </article>
        <article className="report-overview-card report-overview-registered">
          <span>Registrados</span>
          <strong>{registeredCount}</strong>
          <small>Con asignación física</small>
        </article>
      </section>

      <section className="reports-panel report-import-panel" aria-labelledby="import-title">
        <div className="report-import-intro">
          <p className="card-kicker">Documento oficial</p>
          <h2 id="import-title">Importar informe CR-03</h2>
          <p>Selecciona un archivo .doc o .docx, o arrástralo hasta esta área. Ambos formatos se analizan localmente y no modifican el registro físico.</p>
        </div>
        <form className="report-upload-form report-upload-form-compact" onSubmit={handlePreview} aria-busy={loadingPreview}>
          <div
            className={`upload-dropzone upload-dropzone-compact${isDraggingFile ? " upload-dropzone-active" : ""}${hasActiveReport ? " upload-dropzone-locked" : ""}`}
            onDragOver={(event: DragEvent<HTMLDivElement>) => {
              if (!hasActiveReport) { event.preventDefault(); setIsDraggingFile(true); }
            }}
            onDragLeave={(event: DragEvent<HTMLDivElement>) => {
              const nextTarget = event.relatedTarget as Node | null;
              if (!nextTarget || !event.currentTarget.contains(nextTarget)) setIsDraggingFile(false);
            }}
            onDrop={dropFile}
          >
            <span className="upload-dropzone-icon" aria-hidden="true">DOCX</span>
            <div className="upload-dropzone-copy">
              <label className="field-label" htmlFor="cr03-file">Documento CR-03 (.doc o .docx)</label>
              <div className="report-file-picker">
                <span className="report-file-name" title={selectedFile?.name ?? undefined}>
                  {selectedFile?.name ?? "Ningún archivo seleccionado"}
                </span>
                <label className={`report-file-button${hasActiveReport ? " report-file-button-disabled" : ""}`} htmlFor="cr03-file" aria-disabled={hasActiveReport}>
                  Seleccionar archivo
                </label>
                <input
                  id="cr03-file"
                  className="report-file-input"
                  type="file"
                  accept=".doc,.docx,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  onChange={selectFile}
                  disabled={hasActiveReport || loadingPreview}
                  aria-label="Documento CR-03 (.doc o .docx)"
                />
              </div>
            </div>
            <button className="primary-button report-analyze-button" type="submit" disabled={loadingPreview || !selectedFile || preview !== null}>
              {loadingPreview ? "Analizando..." : "Analizar documento"}
            </button>
          </div>
          {selectedFile && !preview && (
            <div className="report-selected-file-row">
              <p className="field-hint selected-file-status" role="status" aria-live="polite">
                Archivo seleccionado: {selectedFile.name}
              </p>
              <button className="text-button" type="button" onClick={() => { setSelectedFile(null); const input = document.getElementById("cr03-file") as HTMLInputElement | null; if (input) input.value = ""; }}>
                Quitar archivo
              </button>
            </div>
          )}
        </form>
      </section>

      {error && <p className="form-feedback form-feedback-error" role="alert">{error}</p>}
      {feedback && <p className="form-feedback form-feedback-success" role="status">{feedback}</p>}

      {preview && (
        <section className="report-review-panel" aria-labelledby="review-title">
          <div className="report-review-heading">
            <div>
              <p className="card-kicker">{isReadOnly ? "Consulta de informe registrado" : editingDraftId !== null ? "Edición de informe pendiente" : "Revisión antes de guardar"}</p>
              <h2 id="review-title">{preview.data.report.title || "Informe CR-03 sin título"}</h2>
              <p>{isReadOnly ? "Este informe ya tiene asignaciones físicas y se muestra en modo de solo lectura." : "Comprueba los datos extraídos y corrige los campos que lo necesiten."}</p>
            </div>
            <div className="report-review-actions">
              <div className="report-review-metrics" aria-label="Resumen de datos extraídos">
                <span className="report-count">{preview.data.professors.length} profesores</span>
                <span className="report-count">{preview.data.students.length} cursistas</span>
                <span className={`report-count ${validationIssues.length > 0 ? "report-count-warning" : "report-count-clear"}`}>
                  {validationIssues.length > 0 ? `${validationIssues.length} campos por corregir` : "Validación correcta"}
                </span>
              </div>
              <button className="logout-button" type="button" onClick={closeActiveReport}>Cerrar informe</button>
            </div>
          </div>

          {validationIssues.length > 0 && (
            <div className="report-warnings report-validation-summary" role="alert">
              <strong>Campos que requieren corrección</strong>
              <ul>
                {visibleValidationIssues.map((issue) => <li key={issue.path}>{issue.message}</li>)}
              </ul>
            </div>
          )}
          {activeImportWarnings.length > 0 && (
            <div className="report-warnings report-import-observations" role="status">
              <strong>Observaciones de la importación</strong>
              <ul>{activeImportWarnings.map((warning, index) => <li key={index}>{translateFieldNames(warning)}</li>)}</ul>
            </div>
          )}

          <form className="report-review-form" onSubmit={handleSaveDraft} aria-busy={savingDraft}>
            <div className="report-editor-section">
              <h3>Datos generales</h3>
              <div className="report-fields-grid report-general-grid">
                {generalFields.map((field) => {
                  const path = `report.${field.key}`;
                  const message = getIssue(validationIssues, path);
                  return (
                    <label className={`report-field report-field-${field.key} ${message ? "report-field-invalid" : ""}`} key={field.key}>
                      <span>{field.label}</span>
                      {field.key === "title" ? (
                        <textarea className="report-title-input" rows={3} aria-label={field.label} value={preview.data.report.title ?? ""} readOnly={isReadOnly} aria-invalid={Boolean(message)} onChange={(event) => updateReportField("title", event.target.value)} />
                      ) : <input
                        type={field.type === "number" || field.key === "academic_year" ? "text" : field.type ?? "text"}
                        aria-label={field.label}
                        inputMode={field.key === "academic_year" ? "text" : field.type === "number" ? "decimal" : undefined}
                        max={field.key === "end_date" ? yesterdayIsoDate() : field.key === "start_date" ? todayIsoDate() : undefined}
                        placeholder={field.key === "academic_year" ? "2025 o 2025-2026" : undefined}
                        value={field.type === "number" ? formatNumber(preview.data.report[field.key]) : preview.data.report[field.key] ?? ""}
                        readOnly={isReadOnly||field.key==="student_credits"}
                        aria-invalid={Boolean(message)}
                        aria-describedby={message ? `${field.key}-error` : undefined}
                        onChange={(event) => updateReportField(field.key, field.key === "academic_year" ? event.target.value.replace(/[^0-9-]/g, "").slice(0, 9) : field.type === "number" ? sanitizeNumericInput(event.target.value) : event.target.value)}
                      />}
                      {message && <small id={`${field.key}-error`} className="report-field-error">{message}</small>}
                    </label>
                  );
                })}
                <label className={`report-field report-field-participants ${getIssue(validationIssues, "report.participants_count") ? "report-field-invalid" : ""}`}>
                  <span>No. de participantes</span>
                  <input aria-label="No. de participantes" type="number" min="0" step="1" value={preview.data.students.length} readOnly />
                  {getIssue(validationIssues, "report.participants_count") && <small className="report-field-error">{getIssue(validationIssues, "report.participants_count")}</small>}
                </label>
              </div>
            </div>

            <div className="report-editor-section">
              <div className="report-section-heading">
                <div>
                  <h3>Profesores que impartieron la actividad</h3>
                  <p>{preview.data.professors.length} profesores · {PAGE_SIZE} filas por página</p>
                </div>
                <span className="report-count">{professorPage + 1} de {professorPages}</span>
              </div>
              {preview.data.professors.length === 0 ? (
                <p className="field-hint">No se identificaron profesores.</p>
              ) : (
                <>
                  <div className="report-table-scroll">
                    <table className="report-people-table">
                      <thead><tr><th>N.º</th><th>Nombres y apellidos</th><th>Carné de identidad</th><th>Horas impartidas</th><th>Créditos</th></tr></thead>
                      <tbody>
                        {visibleProfessors.map((person, index) => {
                          const rowIndex = professorStart + index;
                          const prefix = `professors.${rowIndex}`;
                          const nameError = getIssue(validationIssues, `${prefix}.full_name`);
                          const idError = getIssue(validationIssues, `${prefix}.identity_card`);
                          const hoursError = getIssue(validationIssues, `${prefix}.teaching_hours`);
                          const creditsError = getIssue(validationIssues, `${prefix}.credits_awarded`);
                          return (
                            <tr key={rowIndex}>
                              <td><span className="report-row-number">{String(rowIndex + 1).padStart(2, "0")}</span>{rowIndex === 0 && <small className="report-principal-tag">Principal</small>}</td>
                              <td><input aria-label={`Nombres y apellidos del profesor ${rowIndex + 1}`} className={nameError ? "report-input-invalid" : ""} value={person.full_name ?? ""} readOnly={isReadOnly} onChange={(event) => updateProfessor(rowIndex, "full_name", event.target.value)} /></td>
                              <td><input aria-label={`Carné de identidad del profesor ${rowIndex + 1}`} className={idError ? "report-input-invalid" : ""} value={person.identity_card ?? ""} maxLength={11} inputMode="numeric" readOnly={isReadOnly} onChange={(event) => updateProfessor(rowIndex, "identity_card", event.target.value)} /></td>
                              <td><input aria-label={`Horas impartidas del profesor ${rowIndex + 1}`} className={hoursError ? "report-input-invalid" : ""} type="text" inputMode="decimal" value={formatNumber(person.teaching_hours)} readOnly={isReadOnly} onChange={(event) => updateProfessor(rowIndex, "teaching_hours", sanitizeNumericInput(event.target.value))} /></td>
                              <td><input aria-label={`Créditos otorgados al profesor ${rowIndex + 1}`} className={creditsError ? "report-input-invalid" : ""} type="text" inputMode="decimal" value={formatNumber(person.credits_awarded)} readOnly={isReadOnly} onChange={(event) => updateProfessor(rowIndex, "credits_awarded", sanitizeNumericInput(event.target.value))} /></td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  <div className="report-pagination">
                    <button type="button" className="text-button" onClick={() => setProfessorPage((page) => Math.max(0, page - 1))} disabled={professorPage === 0}>Anterior</button>
                    <span>Página {professorPage + 1} de {professorPages}</span>
                    <button type="button" className="text-button" onClick={() => setProfessorPage((page) => Math.min(professorPages - 1, page + 1))} disabled={professorPage >= professorPages - 1}>Siguiente</button>
                  </div>
                </>
              )}
            </div>

            <div className="report-editor-section">
              <div className="report-section-heading">
                <div>
                  <h3>Relación de cursistas con evaluación satisfactoria</h3>
                  <p>{preview.data.students.length} cursistas · {PAGE_SIZE} filas por página</p>
                </div>
                <span className="report-count">{studentPage + 1} de {studentPages}</span>
              </div>
              {preview.data.students.length === 0 ? (
                <p className="field-hint">No se identificaron cursistas.</p>
              ) : (
                <>
                  <div className="report-table-scroll">
                    <table className="report-people-table report-students-table">
                      <thead><tr><th>N.º</th><th>Nombres y apellidos</th><th>Carné de identidad</th><th>Procedencia</th><th>Nota</th><th>Especialidad</th></tr></thead>
                      <tbody>
                        {visibleStudents.map((person, index) => {
                          const rowIndex = studentStart + index;
                          const prefix = `students.${rowIndex}`;
                          const fields: Array<keyof Omit<StudentRow, "table_number">> = ["full_name", "identity_card", "origin", "grade", "specialty"];
                          const errors = fields.map((field) => getIssue(validationIssues, `${prefix}.${field}`));
                          return (
                            <tr key={rowIndex}>
                              <td><span className="report-row-number">{String(rowIndex + 1).padStart(2, "0")}</span></td>
                              <td><input aria-label={`Nombres y apellidos del cursista ${rowIndex + 1}`} className={errors[0] ? "report-input-invalid" : ""} value={person.full_name ?? ""} readOnly={isReadOnly} onChange={(event) => updateStudent(rowIndex, "full_name", event.target.value)} /></td>
                              <td><input aria-label={`Carné de identidad del cursista ${rowIndex + 1}`} className={errors[1] ? "report-input-invalid" : ""} value={person.identity_card ?? ""} maxLength={11} inputMode="numeric" readOnly={isReadOnly} onChange={(event) => updateStudent(rowIndex, "identity_card", event.target.value)} /></td>
                              <td><input aria-label={`Procedencia del cursista ${rowIndex + 1}`} className={errors[2] ? "report-input-invalid" : ""} value={person.origin ?? ""} readOnly={isReadOnly} onChange={(event) => updateStudent(rowIndex, "origin", event.target.value)} /></td>
                              <td><input aria-label={`Nota del cursista ${rowIndex + 1}`} className={errors[3] ? "report-input-invalid" : ""} type="text" inputMode="numeric" maxLength={1} value={person.grade ?? ""} readOnly={isReadOnly} onChange={(event) => { const value = event.target.value; if (value === "" || /^[345]$/.test(value)) updateStudent(rowIndex, "grade", value); }} /></td>
                              <td><input aria-label={`Especialidad del cursista ${rowIndex + 1}`} className={errors[4] ? "report-input-invalid" : ""} value={person.specialty ?? ""} readOnly={isReadOnly} onChange={(event) => updateStudent(rowIndex, "specialty", event.target.value)} /></td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  <div className="report-pagination">
                    <button type="button" className="text-button" onClick={() => setStudentPage((page) => Math.max(0, page - 1))} disabled={studentPage === 0}>Anterior</button>
                    <span>Página {studentPage + 1} de {studentPages}</span>
                    <button type="button" className="text-button" onClick={() => setStudentPage((page) => Math.min(studentPages - 1, page + 1))} disabled={studentPage >= studentPages - 1}>Siguiente</button>
                  </div>
                </>
              )}
            </div>

            <div className="report-editor-section">
              <h3>Visto bueno</h3>
              <label className={`report-field report-approval-field ${getIssue(validationIssues, "approval.vice_director_name") ? "report-field-invalid" : ""}`}>
                <span>Vice Director Docente de la Institución Sede *</span>
                <input aria-label="Vice Director Docente de la Institución Sede" aria-required="true" value={preview.data.approval.vice_director_name ?? ""} readOnly={isReadOnly} onChange={(event) => updateViceDirector(event.target.value)} />
                {getIssue(validationIssues, "approval.vice_director_name") && <small className="report-field-error">{getIssue(validationIssues, "approval.vice_director_name")}</small>}
              </label>
              <p className="field-hint">El coordinador o profesor principal se toma del primer profesor. Las firmas no se importan automáticamente.</p>
            </div>

            {isReadOnly && preview.registered && (
              <div className="report-editor-section">
                <h3>Registro físico</h3>
                <p>Libro del año {preview.registered.book_year ?? "no disponible"} · Registrado el {formatDate(preview.registered.registered_at)}</p>
                <div className="report-table-scroll">
                  <table className="report-people-table">
                    <thead><tr><th>Persona</th><th>Tipo</th><th>Correlativo interno</th><th>Ubicación física</th></tr></thead>
                    <tbody>
                      {(preview.physical_assignments ?? []).map((item) => (
                        <tr key={item.sequence_number}>
                          <td>{item.person_name}</td>
                          <td>{item.person_type === "PROFESSOR" ? "Profesor" : "Cursista"}</td>
                          <td>{item.sequence_number}</td>
                          <td>Tomo {item.volume_number} · Folio {item.folio_number} · Posición {item.position_number}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {!isReadOnly && (
              <div className="report-editor-actions">
                <button className="primary-button report-action-button report-save-button" type="submit" disabled={savingDraft}>
                  {savingDraft && !registering ? "Guardando..." : "Guardar como pendiente"}
                </button>
                <button className="primary-button report-action-button report-register-button" type="button" onClick={() => void handleRegister()} disabled={savingDraft}>
                  {registering ? "Registrando..." : "Registrar"}
                </button>
                <button className="primary-button report-action-button report-exit-button" type="button" onClick={closeActiveReport} disabled={savingDraft}>Salir de revisión</button>
              </div>
            )}
          </form>
        </section>
      )}

      <section className="reports-panel drafts-panel report-lists-panel" aria-labelledby="reports-list-title">
        <div className="report-review-heading">
          <div>
            <p className="card-kicker">Seguimiento de informes</p>
            <h2 id="reports-list-title">Listado de informes</h2>
            <p>Consulta los informes pendientes y los que ya tienen registro físico.</p>
          </div>
          <button className="logout-button" type="button" onClick={() => void loadReports()} disabled={loadingLists || savingDraft || deletingDraftId !== null}>
            {loadingLists ? "Actualizando..." : "Actualizar listas"}
          </button>
        </div>
        <div className="report-list-tabs" role="tablist" aria-label="Estado de los informes">
          <button type="button" role="tab" aria-selected={tab === "pending"} className={tab === "pending" ? "report-list-tab report-list-tab-active" : "report-list-tab"} onClick={() => setTab("pending")}>
            Pendientes <span>{draftCount}</span>
          </button>
          <button type="button" role="tab" aria-selected={tab === "registered"} className={tab === "registered" ? "report-list-tab report-list-tab-active" : "report-list-tab"} onClick={() => setTab("registered")}>
            Registrados <span>{registeredCount}</span>
          </button>
        </div>
        {listsError && <p className="registry-error" role="alert">{listsError}</p>}
        {loadingLists && activeList.length === 0 ? (
          <p className="detail-placeholder" role="status">Cargando informes...</p>
        ) : activeList.length === 0 ? (
          <p className="detail-placeholder">{tab === "pending" ? "No hay informes pendientes de revisión." : "Todavía no hay informes registrados."}</p>
        ) : (
          <ul className="draft-list report-list">
            {activeList.map((item) => (
              <li key={item.id} className={item.status === "REGISTERED" ? "report-list-item-registered" : ""}>
                <div className="report-list-main">
                  <strong>{item.title || "Informe sin título"}</strong>
                  <span>{item.academic_year || "Curso académico pendiente"} · {item.professors_count} profesores · {item.students_count} cursistas</span>
                  {item.status === "DRAFT" && (
                    <span className={item.corrections_count ? "report-corrections-pending" : "report-corrections-clear"}>
                      {item.corrections_count ?? 0} {item.corrections_count === 1 ? "corrección pendiente" : "correcciones pendientes"}
                    </span>
                  )}
                  <time className="draft-created" dateTime={item.created_at}>Importado el {formatDate(item.created_at)}</time>
                  {item.status === "REGISTERED" && (
                    <span className="report-list-location">
                      Libro {item.book_year ?? "—"} · Inicio: {locationLabel(item.first_position)} · Fin: {locationLabel(item.last_position)}
                    </span>
                  )}
                </div>
                <div className="draft-actions">
                  {item.status === "REGISTERED" && <span className="draft-status report-status-registered">Registrado</span>}
                  {tab === "pending" ? (
                    <>
                      <button className="text-button" type="button" aria-label={openingReportId === item.id ? `Abriendo ${item.title || `informe ${item.id}`}` : `Abrir y editar: ${item.title || `informe ${item.id}`}`} onClick={() => void openDraft(item.id)} disabled={openingReportId !== null || deletingDraftId !== null || hasActiveReport}>
                        {openingReportId === item.id ? "Abriendo..." : "Abrir y editar"}
                      </button>
                      <button className="text-button report-delete-button" type="button" onClick={() => void deleteDraft(item)} disabled={deletingDraftId !== null || openingReportId !== null || hasActiveReport} aria-label={`Eliminar informe pendiente: ${item.title || item.id}`}>
                        {deletingDraftId === item.id ? "Eliminando..." : "Eliminar"}
                      </button>
                    </>
                  ) : (
                    <button className="text-button" type="button" aria-label={`Consultar informe registrado: ${item.title || item.id}`} onClick={() => void openRegistered(item.id)} disabled={openingReportId !== null || hasActiveReport}>
                      {openingReportId === item.id ? "Consultando..." : "Consultar"}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </section>
  );
}
