import { useEffect, useState, type FormEvent } from "react";
import ReportImport from "./components/ReportImport";

const navigationItems = [
  "Inicio",
  "Informes",
  "Registro físico",
  "Certificados",
  "Configuración",
] as const;

type Section = (typeof navigationItems)[number];

const sectionQueryValues: Record<Section, string> = {
  "Inicio": "inicio", "Informes": "informes", "Registro físico": "registro-fisico",
  "Certificados": "certificados", "Configuración": "configuracion",
};
function sectionFromLocation(): Section {
  const value = new URLSearchParams(window.location.search).get("section");
  return navigationItems.find((item) => sectionQueryValues[item] === value) ?? "Inicio";
}
type AuthStatus = {
  setup_required: boolean;
  authenticated: boolean;
  username: string | null;
};
type ApiError = { detail?: string };
type AuthenticatedState = { username: string; recoveryCode?: string };
type PhysicalPosition = { id: number; number: number; occupied: boolean; closed: boolean };
type PhysicalFolio = { id: number; number: number; side: "FOLIO" | "VUELTA"; label: string; positions: PhysicalPosition[] };
type PhysicalVolume = { id: number; number: number; folios: PhysicalFolio[] };
type PhysicalBook = { id: number; year: number; volumes: PhysicalVolume[] };
type PositionDetail = { id: number; occupied: boolean; closed: boolean; person?: { full_name: string; type: string; sequence_number: number }; report?: { title: string; academic_year: string }; location?: { book_year: number; volume_number: number; folio_number: number; folio_side: "FOLIO" | "VUELTA"; position_number: number } };


async function readApiError(response: Response, fallback: string) {
  const result = (await response.json().catch(() => ({}))) as ApiError;
  if (response.status === 429) {
    const seconds = response.headers.get("Retry-After");
    return seconds
      ? `Demasiados intentos. Inténtalo de nuevo en ${seconds} segundos.`
      : result.detail ?? fallback;
  }
  return result.detail ?? fallback;
}

function InstitutionalHeader() {
  return (
    <div className="auth-brand">
      <span className="brand-mark" aria-hidden="true">FCM</span>
      <div className="auth-institutional">
        <span className="institution-faculty">Facultad de Ciencias Médicas</span>
        <span className="institution-name">“Mariana Grajales Cuello”</span>
        <span className="institution-department">Departamento de Investigación y Posgrado</span>
      </div>
    </div>
  );
}


type PasswordInputProps = {
  id: string;
  autoComplete: string;
  value: string;
  onChange: (value: string) => void;
  minLength?: number;
  required?: boolean;
};

// Campo reutilizable: la contraseña permanece oculta hasta que se pulse el icono.
function PasswordInput({ id, autoComplete, value, onChange, minLength, required = false }: PasswordInputProps) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="password-input-wrapper">
      <input
        className="password-input"
        id={id}
        type={visible ? "text" : "password"}
        autoComplete={autoComplete}
        minLength={minLength}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        required={required}
      />
      <button
        className="password-visibility-button"
        type="button"
        aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
        aria-pressed={visible}
        title={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
        onClick={() => setVisible((current) => !current)}
      >
        {visible ? (
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M3 3l18 18M10.6 10.6a2 2 0 002.8 2.8" />
            <path d="M9.9 5.2A10.8 10.8 0 0112 5c5 0 8.5 4.5 9.5 7-.4 1-1.2 2.1-2.3 3.1M6.2 6.2C3.9 7.7 2.8 10 2.5 12c1 2.5 4.5 7 9.5 7 1.2 0 2.3-.2 3.3-.7" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7z" />
            <circle cx="12" cy="12" r="3" />
          </svg>
        )}
      </button>
    </div>
  );
}

// Componente raíz: compruebo la sesión antes de mostrar las áreas de trabajo.
export default function App() {
  const [authStatus, setAuthStatus] = useState<AuthStatus | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [authenticatedUser, setAuthenticatedUser] = useState("");
  const [recoveryCode, setRecoveryCode] = useState("");
  const [recoveryMode, setRecoveryMode] = useState(false);
  const [recoveryCodeInput, setRecoveryCodeInput] = useState("");
  const [recoveryPassword, setRecoveryPassword] = useState("");
  const [confirmRecoveryPassword, setConfirmRecoveryPassword] = useState("");
  const [newRecoveryCode, setNewRecoveryCode] = useState("");
  const [activeSection, setActiveSectionState] = useState<Section>(sectionFromLocation);

  // Sincronizo la sección con la URL para conservarla al refrescar y permitir Atrás/Adelante.
  function setActiveSection(section: Section) {
    setActiveSectionState(section);
    const url = new URL(window.location.href);
    if (section === "Inicio") url.searchParams.delete("section");
    else url.searchParams.set("section", sectionQueryValues[section]);
    window.history.pushState({ section }, "", `${url.pathname}${url.search}${url.hash}`);
  }
  // Mantengo el aviso de revisión activa para proteger los datos antes de cambiar de sección.
  const [reportWorkActive, setReportWorkActive] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [feedback, setFeedback] = useState("");
  const [feedbackType, setFeedbackType] = useState<"success" | "error" | "">("");
  const [isSaving, setIsSaving] = useState(false);
  const [physicalBooks, setPhysicalBooks] = useState<PhysicalBook[]>([]);
  const [physicalLoading, setPhysicalLoading] = useState(false);
  const [physicalError, setPhysicalError] = useState("");
  const [selectedBookId, setSelectedBookId] = useState<number | null>(null);
  const [selectedVolumeId, setSelectedVolumeId] = useState<number | null>(null);
  const [selectedFolioId, setSelectedFolioId] = useState<number | null>(null);
  const [selectedPositionId, setSelectedPositionId] = useState<number | null>(null);
  const [positionDetail, setPositionDetail] = useState<PositionDetail | null>(null);
  const [positionLoading, setPositionLoading] = useState(false);
  const [positionError, setPositionError] = useState("");


  async function refreshAuthStatus() {
    setAuthLoading(true);
    setAuthError("");
    try {
      const response = await fetch("/api/auth/status", {
        credentials: "include",
      });
      if (!response.ok) {
        throw new Error("No se pudo comprobar el estado de la cuenta local.");
      }
      const status = (await response.json()) as AuthStatus;
      setAuthStatus(status);
      setAuthenticatedUser(status.username ?? "");
    } catch (error) {
      setAuthError(
        error instanceof Error
          ? error.message
          : "No se pudo conectar con el servicio local.",
      );
    } finally {
      setAuthLoading(false);
    }
  }

  useEffect(() => {
    void refreshAuthStatus();
  }, []);

  useEffect(() => {
    const syncSectionFromLocation = () => setActiveSectionState(sectionFromLocation());
    window.addEventListener("popstate", syncSectionFromLocation);
    return () => window.removeEventListener("popstate", syncSectionFromLocation);
  }, []);

  async function handleSetup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    if (password.length < 8) {
      setAuthError("La contraseña debe tener al menos 8 caracteres.");
      return;
    }
    if (password !== confirmPassword) {
      setAuthError("La confirmación no coincide con la contraseña.");
      return;
    }

    setAuthBusy(true);
    try {
      const response = await fetch("/api/auth/setup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username: username.trim(), password }),
      });
      if (!response.ok) {
        throw new Error(
          await readApiError(response, "No se pudo crear la cuenta local."),
        );
      }
      const result = (await response.json()) as {
        username: string;
        recovery_code: string;
      };
      setAuthenticatedUser(result.username);
      setRecoveryCode(result.recovery_code);
      setAuthStatus({
        setup_required: false,
        authenticated: true,
        username: result.username,
      });
      setPassword("");
      setConfirmPassword("");
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "No se pudo crear la cuenta.",
      );
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    setAuthBusy(true);
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username: username.trim(), password }),
      });
      if (!response.ok) {
        throw new Error(
          await readApiError(response, "Usuario o contraseña incorrectos."),
        );
      }
      const result = (await response.json()) as {
        authenticated: boolean;
        username: string;
      };
      setAuthenticatedUser(result.username);
      setAuthStatus({
        setup_required: false,
        authenticated: true,
        username: result.username,
      });
      setPassword("");
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "No se pudo iniciar sesión.",
      );
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleRecovery(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    if (recoveryPassword.length < 8) {
      setAuthError("La nueva contraseña debe tener al menos 8 caracteres.");
      return;
    }
    if (recoveryPassword !== confirmRecoveryPassword) {
      setAuthError("La confirmación no coincide con la nueva contraseña.");
      return;
    }

    setAuthBusy(true);
    try {
      const response = await fetch("/api/auth/recover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          recovery_code: recoveryCodeInput.trim(),
          new_password: recoveryPassword,
        }),
      });
      if (!response.ok) {
        throw new Error(
          await readApiError(response, "No se pudo recuperar la cuenta."),
        );
      }
      const result = (await response.json()) as {
        message: string;
        recovery_code: string;
      };
      setNewRecoveryCode(result.recovery_code);
      setRecoveryCodeInput("");
      setRecoveryPassword("");
      setConfirmRecoveryPassword("");
      setRecoveryMode(false);
      setAuthStatus({
        setup_required: false,
        authenticated: false,
        username: null,
      });
      setPassword("");
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "No se pudo recuperar la cuenta.",
      );
    } finally {
      setAuthBusy(false);
    }
  }

  function acknowledgeNewRecoveryCode() {
    setNewRecoveryCode("");
    setRecoveryMode(false);
    setAuthError("");
    setUsername("");
    setPassword("");
  }

  async function handleLogout() {
    setAuthBusy(true);
    setAuthError("");
    try {
      const response = await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) {
        throw new Error("No se pudo cerrar la sesión.");
      }
      setAuthStatus({
        setup_required: false,
        authenticated: false,
        username: null,
      });
      setAuthenticatedUser("");
      setUsername("");
      setPassword("");
      setActiveSection("Inicio");
      setFeedback("");
      setFeedbackType("");
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "No se pudo cerrar la sesión.",
      );
    } finally {
      setAuthBusy(false);
    }
  }

  function acknowledgeRecoveryCode() {
    setRecoveryCode("");
  }

  async function handlePasswordChange(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback("");
    setFeedbackType("");

    if (newPassword.length < 8) {
      setFeedback("La nueva contraseña debe tener al menos 8 caracteres.");
      setFeedbackType("error");
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setFeedback("La confirmación no coincide con la nueva contraseña.");
      setFeedbackType("error");
      return;
    }

    setIsSaving(true);
    try {
      const response = await fetch("/api/auth/change-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      if (!response.ok) {
        throw new Error(
          await readApiError(response, "No se pudo cambiar la contraseña."),
        );
      }
      const result = (await response.json()) as { message?: string };
      setFeedback(result.message ?? "La contraseña se cambió correctamente.");
      setFeedbackType("success");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmNewPassword("");
    } catch (error) {
      setFeedback(
        error instanceof Error
          ? error.message
          : "No se pudo conectar con el servicio local.",
      );
      setFeedbackType("error");
    } finally {
      setIsSaving(false);
    }
  }

  // Cargo el registro al entrar en la consulta y mantengo la pantalla en solo lectura.
  useEffect(() => {
    if (activeSection !== "Registro físico") return;
    let cancelled = false;
    setPhysicalLoading(true);
    setPhysicalError("");
    fetch("/api/physical-registry/books", { credentials: "include" })
      .then(async (response) => {
        if (!response.ok) throw new Error(await readApiError(response, "No se pudo cargar el registro físico."));
        return (await response.json()) as PhysicalBook[];
      })
      .then((books) => { if (!cancelled) { setPhysicalBooks(books); setSelectedBookId((current) => books.some((book) => book.id === current) ? current : books[0]?.id ?? null); } })
      .catch((error: unknown) => { if (!cancelled) setPhysicalError(error instanceof Error ? error.message : "No se pudo cargar el registro físico."); })
      .finally(() => { if (!cancelled) setPhysicalLoading(false); });
    return () => { cancelled = true; };
  }, [activeSection]);

  const selectedBook = physicalBooks.find((book) => book.id === selectedBookId) ?? physicalBooks[0] ?? null;
  const selectedVolume = selectedBook?.volumes.find((volume) => volume.id === selectedVolumeId) ?? selectedBook?.volumes[0] ?? null;
  const selectedFolio = selectedVolume?.folios.find((folio) => folio.id === selectedFolioId) ?? selectedVolume?.folios[0] ?? null;
  // Resumo las ubicaciones y posiciones recibidas para ofrecer una visión general del registro.
  const selectedFolioOccupiedCount = selectedFolio?.positions.filter((position) => position.occupied).length ?? 0;
  const selectedFolioPositionCount = selectedFolio?.positions.length ?? 0;
  const selectedFolioOccupancy = selectedFolioPositionCount > 0
    ? Math.round((selectedFolioOccupiedCount / selectedFolioPositionCount) * 100)
    : 0;
  const physicalSummary = physicalBooks.reduce((summary, book) => {
    summary.volumes += book.volumes.length;
    book.volumes.forEach((volume) => {
      summary.folios += volume.folios.length / 2;
      volume.folios.forEach((folio) => {
        summary.positions += folio.positions.length;
        summary.occupied += folio.positions.filter((position) => position.occupied).length;
      });
    });
    return summary;
  }, { books: physicalBooks.length, volumes: 0, folios: 0, positions: 0, occupied: 0 });

  useEffect(() => {
    if (activeSection !== "Registro físico" || selectedPositionId === null) { setPositionDetail(null); setPositionError(""); return; }
    let cancelled = false;
    setPositionLoading(true);
    setPositionDetail(null);
    setPositionError("");
    fetch("/api/physical-registry/positions/" + selectedPositionId, { credentials: "include" })
      .then(async (response) => { if (!response.ok) throw new Error(await readApiError(response, "No se pudo consultar la posición.")); return (await response.json()) as PositionDetail; })
      .then((detail) => { if (!cancelled) setPositionDetail(detail); })
      .catch((error: unknown) => { if (!cancelled) setPositionError(error instanceof Error ? error.message : "No se pudo consultar la posición."); })
      .finally(() => { if (!cancelled) setPositionLoading(false); });
    return () => { cancelled = true; };
  }, [activeSection, selectedPositionId]);
  if (authLoading) {
    return (
      <main className="auth-shell">
        <section className="auth-card">
          <span className="brand-mark" aria-hidden="true">FCM</span>
          <p>Comprobando la sesión local...</p>
        </section>
      </main>
    );
  }

  if (authError && authStatus === null) {
    return (
      <main className="auth-shell">
        <section className="auth-card">
          <InstitutionalHeader />
          <p className="auth-error" role="alert">{authError}</p>
          <button className="primary-button" type="button" onClick={() => void refreshAuthStatus()}>
            Reintentar conexión
          </button>
        </section>
      </main>
    );
  }

  if (!authStatus?.authenticated) {
    const isSetup = authStatus?.setup_required ?? false;
    return (
      <main className="auth-shell">
        <section className="auth-card" key={isSetup ? "setup" : recoveryMode ? "recovery" : "login"}>
          <InstitutionalHeader />
          <p className="eyebrow">{isSetup ? "Primera configuración" : recoveryMode ? "Recuperación de acceso" : "Acceso local"}</p>
          <h1>{isSetup ? "Crear cuenta administradora" : recoveryMode ? "Restablecer contraseña" : "Iniciar sesión"}</h1>
          <p className="auth-description">
            {isSetup
              ? "Crea la única cuenta que administrará esta instalación."
              : recoveryMode
                ? "Introduce tu código de recuperación y define una contraseña nueva."
                : "Introduce tus credenciales para continuar."}
          </p>

          <form
            className="auth-form"
            onSubmit={isSetup ? handleSetup : recoveryMode ? handleRecovery : handleLogin}
          >
            {recoveryMode ? (
              <>
                <label className="field-label" htmlFor="recovery-code-input">Código de recuperación</label>
                <input
                  id="recovery-code-input"
                  type="text"
                  autoComplete="off"
                  maxLength={128}
                  value={recoveryCodeInput}
                  onChange={(event) => setRecoveryCodeInput(event.target.value)}
                  required
                />
                <label className="field-label" htmlFor="recovery-new-password">Nueva contraseña</label>
                <PasswordInput id="recovery-new-password" autoComplete="new-password" minLength={8} value={recoveryPassword} onChange={setRecoveryPassword} required />
                <p className="field-hint">Debe contener al menos 8 caracteres.</p>
                <label className="field-label" htmlFor="recovery-confirm-password">Confirmar nueva contraseña</label>
                <PasswordInput id="recovery-confirm-password" autoComplete="new-password" minLength={8} value={confirmRecoveryPassword} onChange={setConfirmRecoveryPassword} required />
              </>
            ) : (
              <>
                <label className="field-label" htmlFor="auth-username">Usuario</label>
                <input
                  id="auth-username"
                  type="text"
                  autoComplete="username"
                  maxLength={100}
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  required
                />
                <label className="field-label" htmlFor="auth-password">Contraseña</label>
                <PasswordInput id="auth-password" autoComplete={isSetup ? "new-password" : "current-password"} minLength={isSetup ? 8 : undefined} value={password} onChange={setPassword} required />
                {isSetup && (
                  <>
                    <p className="field-hint">Debe contener al menos 8 caracteres.</p>
                    <label className="field-label" htmlFor="auth-confirm-password">
                      Confirmar contraseña
                    </label>
                    <PasswordInput id="auth-confirm-password" autoComplete="new-password" minLength={8} value={confirmPassword} onChange={setConfirmPassword} required />
                  </>
                )}
              </>
            )}

            {authError && <p className="form-feedback form-feedback-error" role="alert">{authError}</p>}

            <button className="primary-button auth-submit" type="submit" disabled={authBusy}>
              {authBusy
                ? "Procesando..."
                : isSetup
                  ? "Crear cuenta"
                  : recoveryMode
                    ? "Restablecer contraseña"
                    : "Entrar"}
            </button>
          </form>
          {!isSetup && (
            <div className="auth-secondary-actions">
              <button
                className="text-button"
                type="button"
                onClick={() => {
                  setRecoveryMode(!recoveryMode);
                  setAuthError("");
                  setRecoveryCodeInput("");
                  setRecoveryPassword("");
                  setConfirmRecoveryPassword("");
                }}
              >
                {recoveryMode ? "Volver al inicio de sesión" : "¿Olvidaste tu contraseña?"}
              </button>
            </div>
          )}
          <p className="auth-footnote">Sesión protegida en este equipo. No compartas tus credenciales.</p>
        </section>
      </main>
    );
  }

  if (recoveryCode) {
    return (
      <main className="auth-shell">
        <section className="auth-card recovery-card">
          <p className="eyebrow">Cuenta creada correctamente</p>
          <h1>Guarda tu código de recuperación</h1>
          <p className="auth-description">
            Este código se muestra una sola vez. Guárdalo en un lugar seguro:
            lo necesitarás si pierdes la contraseña.
          </p>
          <div className="recovery-code" aria-label="Código de recuperación">
            {recoveryCode}
          </div>
          <p className="recovery-warning">
            Si cierras esta pantalla sin guardarlo, no podremos volver a mostrar
            este mismo código.
          </p>
          <button className="primary-button auth-submit" type="button" onClick={acknowledgeRecoveryCode}>
            Ya he guardado el código
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <a className="skip-link" href="#page-title">Saltar a contenido principal</a>
      {!reportWorkActive && <>
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">ASP</span>
          <span className="brand-name">Gestor de Actividades de Superación Profesional</span>
        </div>
        <div className="account-actions">
          <span className="local-status">Sesión: {authenticatedUser}</span>
          {authError && (
            <p className="form-feedback form-feedback-error" role="alert">
              {authError}
            </p>
          )}
          <button
            className="logout-button"
            type="button"
            onClick={() => {
              if (reportWorkActive && !window.confirm("Hay un informe abierto sin terminar. ¿Deseas cerrar la sesión y descartar la revisión actual?")) return;
              void handleLogout();
            }}
            disabled={authBusy}
          >
            Cerrar sesión
          </button>
        </div>
      </header>

      <nav className="main-nav" aria-label="Navegación principal">
        {navigationItems.map((item) => {
          const isAvailable = item === "Inicio" || item === "Informes" || item === "Registro físico" || item === "Configuración";
          return isAvailable ? (
            <button
              className={`nav-item nav-button${activeSection === item ? " nav-item-active" : ""}`}
              type="button"
              key={item}
              aria-current={activeSection === item ? "page" : undefined}
              onClick={() => {
                if (
                  activeSection === "Informes"
                  && item !== "Informes"
                  && reportWorkActive
                  && !window.confirm("Hay un informe abierto sin terminar. ¿Deseas salir de Informes y descartar la revisión actual?")
                ) return;
                setActiveSection(item);
                setFeedback("");
                setFeedbackType("");
              }}
            >
              {item}
            </button>
          ) : (
            <span className="nav-item" key={item}>{item}</span>
          );
        })}
      </nav>
      </>}

      {activeSection === "Informes" ? (
        <ReportImport key={activeSection} onWorkingChange={setReportWorkActive} />
      ) : activeSection === "Registro físico" ? (
        <section className="page-content physical-page page-transition" aria-labelledby="page-title" aria-busy={physicalLoading}>
          <div className="page-heading">
            <p className="eyebrow">Consulta de solo lectura</p>
            <h1 id="page-title">Registro físico</h1>
            <p className="page-description">Recorre la ubicación física de los registros y consulta el detalle de cada posición ocupada.</p>
          </div>
          {physicalLoading && <p className="registry-message" role="status">Cargando libros y posiciones...</p>}
          {physicalError && <div className="registry-message registry-error" role="alert">{physicalError}</div>}
          {!physicalLoading && !physicalError && physicalBooks.length === 0 && <div className="registry-message">Todavía no hay libros disponibles en el registro físico.</div>}
          {physicalBooks.length > 0 && (
            <>
              <section className="registry-overview" aria-label="Resumen del registro físico">
                <article className="registry-stat">
                  <span className="registry-stat-label">Libros</span>
                  <strong>{physicalSummary.books}</strong>
                  <small>Años registrados</small>
                </article>
                <article className="registry-stat">
                  <span className="registry-stat-label">Tomos</span>
                  <strong>{physicalSummary.volumes}</strong>
                  <small>Volúmenes disponibles</small>
                </article>
                <article className="registry-stat">
                  <span className="registry-stat-label">Folios</span>
                  <strong>{physicalSummary.folios}</strong>
                  <small>100 folios numerados, con anverso y vuelta</small>
                </article>
                <article className="registry-stat registry-stat-highlight">
                  <span className="registry-stat-label">Posiciones ocupadas</span>
                  <strong>{physicalSummary.occupied}</strong>
                  <small>De {physicalSummary.positions} posiciones · {physicalSummary.positions > 0 ? `${Math.round((physicalSummary.occupied / physicalSummary.positions) * 100)}% de ocupación` : "Sin posiciones disponibles"}</small>
                  <progress
                    className="registry-occupancy"
                    value={physicalSummary.occupied}
                    max={Math.max(physicalSummary.positions, 1)}
                    aria-label="Porcentaje de ocupación del registro"
                  />
                </article>
              </section>
              <section className="registry-selectors" aria-label="Ubicación del registro">
                <label>Libro<select value={selectedBook?.id ?? ""} onChange={(event) => { const id = Number(event.target.value); const next = physicalBooks.find((book) => book.id === id); setSelectedBookId(id); setSelectedVolumeId(next?.volumes[0]?.id ?? null); setSelectedFolioId(next?.volumes[0]?.folios[0]?.id ?? null); setSelectedPositionId(null); }}>
                  {physicalBooks.map((book) => <option key={book.id} value={book.id}>{book.year}</option>)}
                </select></label>
                <label>Tomo<select value={selectedVolume?.id ?? ""} onChange={(event) => { const id = Number(event.target.value); const next = selectedBook?.volumes.find((volume) => volume.id === id); setSelectedVolumeId(id); setSelectedFolioId(next?.folios[0]?.id ?? null); setSelectedPositionId(null); }}>
                  {(selectedBook?.volumes ?? []).map((volume) => <option key={volume.id} value={volume.id}>Tomo {volume.number}</option>)}
                </select></label>
                <label>Folio<select value={selectedFolio?.id ?? ""} onChange={(event) => { setSelectedFolioId(Number(event.target.value)); setSelectedPositionId(null); }}>
                  {(selectedVolume?.folios ?? []).map((folio) => <option key={folio.id} value={folio.id}>{folio.label}</option>)}
                </select></label>
              </section>
              {selectedFolio ? (
                <div className="registry-layout">
                  <section className="positions-panel" aria-labelledby="positions-title">
                    <div className="panel-heading"><div><p className="card-kicker">Tomo {selectedVolume?.number}</p><h2 id="positions-title">{selectedFolio.label}</h2></div><div className="folio-occupancy"><span>{selectedFolioOccupiedCount} de {selectedFolioPositionCount} ocupadas · {selectedFolioOccupancy}%</span><progress value={selectedFolioOccupiedCount} max={Math.max(selectedFolioPositionCount, 1)} aria-label={`Ocupación de ${selectedFolio.label}: ${selectedFolioOccupancy}%`} /></div></div>
                    <div className="position-legend"><span><i className="legend-dot occupied-dot" /> Ocupada</span><span><i className="legend-dot free-dot" /> Libre</span><span><i className="legend-dot closed-dot" /> No disponible</span></div>
                    <div className="position-grid">
                      {selectedFolio.positions.map((position) => {
                        const stateClass = position.occupied ? "position-occupied" : position.closed ? "position-closed" : "position-free";
                        const stateLabel = position.occupied ? "Ocupada" : position.closed ? "No disponible" : "Libre";
                        return <button type="button" key={position.id} className={"position-cell " + stateClass + (selectedPositionId === position.id ? " position-selected" : "")} aria-pressed={selectedPositionId === position.id} onClick={() => setSelectedPositionId(position.id)}><span>{position.number}</span><small>{stateLabel}</small></button>;
                      })}
                    </div>
                  </section>
                  <aside className="position-detail-panel" aria-live="polite" aria-busy={positionLoading}>
                    <p className="card-kicker">Detalle de posición</p>
                    {!selectedPositionId && <p className="detail-placeholder">Selecciona una posición para consultar su estado.</p>}
                    {positionLoading && <p className="detail-placeholder">Consultando posición...</p>}
                    {positionError && <p className="registry-error" role="alert">{positionError}</p>}
                    {!positionLoading && positionDetail?.occupied === false && positionDetail.closed && <p className="closed-detail">Posición no disponible. El lado del folio se cerró al registrar el informe anterior; este espacio no puede reutilizarse.</p>}
                    {!positionLoading && positionDetail?.occupied === false && !positionDetail.closed && <p className="free-detail">Posición libre</p>}
                    {!positionLoading && positionDetail?.occupied && positionDetail.person && positionDetail.report && positionDetail.location && (
                      <><span className="detail-status">Posición ocupada</span><h2>{positionDetail.person.full_name}</h2><dl className="detail-list">
                        <div><dt>Tipo</dt><dd>{/TEACH|PROF/i.test(positionDetail.person.type) ? "Profesor" : "Cursista"}</dd></div>
                        <div><dt>Correlativo en el informe</dt><dd>{positionDetail.person.sequence_number}</dd></div>
                        <div><dt>Actividad / informe</dt><dd>{positionDetail.report.title}</dd></div>
                        <div><dt>Curso académico</dt><dd>{positionDetail.report.academic_year}</dd></div>
                        <div><dt>Ubicación física</dt><dd>Libro {positionDetail.location.book_year} · Tomo {positionDetail.location.volume_number} · Folio {positionDetail.location.folio_number}{positionDetail.location.folio_side === "VUELTA" ? " vuelta" : ""} · Posición {positionDetail.location.position_number}</dd></div>
                      </dl></>)}
                  </aside>
                </div>
              ) : <div className="registry-message">El tomo seleccionado todavía no contiene folios.</div>}
            </>
          )}
          <button className="text-button registry-back" type="button" onClick={() => { setActiveSection("Inicio"); setSelectedPositionId(null); }}>Volver a Inicio</button>
        </section>
      ) : activeSection === "Configuración" ? (
        <section className="page-content page-transition" aria-labelledby="page-title">
          <div className="page-heading">
            <p className="eyebrow">Preferencias y seguridad</p>
            <h1 id="page-title">Configuración</h1>
            <p className="page-description">
              Administra las credenciales de acceso de esta instalación local.
            </p>
          </div>

          <section className="settings-panel" aria-labelledby="password-title">
            <div className="settings-heading">
              <p className="card-kicker">Seguridad de la cuenta</p>
              <h2 id="password-title">Cambiar contraseña</h2>
              <p>
                Para actualizarla, confirma primero tu contraseña actual.
                La clave de recuperación no se modifica.
              </p>
            </div>

            <form className="password-form" onSubmit={handlePasswordChange}>
              <label className="field-label" htmlFor="current-password">Contraseña actual</label>
              <PasswordInput id="current-password" autoComplete="current-password" value={currentPassword} onChange={setCurrentPassword} required />
              <label className="field-label" htmlFor="new-password">Nueva contraseña</label>
              <PasswordInput id="new-password" autoComplete="new-password" minLength={8} value={newPassword} onChange={setNewPassword} required />
              <p className="field-hint">Debe contener al menos 8 caracteres.</p>
              <label className="field-label" htmlFor="confirm-new-password">
                Confirmar nueva contraseña
              </label>
              <PasswordInput id="confirm-new-password" autoComplete="new-password" minLength={8} value={confirmNewPassword} onChange={setConfirmNewPassword} required />
              {feedback && (
                <p className={`form-feedback form-feedback-${feedbackType}`} role="status">
                  {feedback}
                </p>
              )}
              <button className="primary-button" type="submit" disabled={isSaving}>
                {isSaving ? "Guardando..." : "Actualizar contraseña"}
              </button>
            </form>
          </section>
        </section>
      ) : (
        <section className="page-content page-transition" aria-labelledby="page-title">
          <div className="page-heading">
            <p className="eyebrow">Gestión académica</p>
            <h1 id="page-title">Inicio</h1>
            <p className="page-description">
              Acceso al registro físico y a los certificados del sistema.
            </p>
          </div>

          <section className="primary-actions" aria-label="Áreas principales">
            <article className="action-card">
              <span className="card-kicker">Registro físico</span>
              <h2>Libros, tomos, folios y números</h2>
              <p>
                Explora los 100 folios numerados, cada uno con anverso y vuelta de 25 posiciones. Consulta la ocupación, los espacios cerrados y el detalle de cada posición.
              </p>
              <button className="card-action-link" type="button" onClick={() => setActiveSection("Registro físico")}>Abrir registro físico</button>
            </article>
            <article className="action-card">
              <span className="card-kicker">Certificados</span>
              <h2>Consulta de certificados</h2>
              <p>
                Área prevista para consultar los certificados contemplados en
                esta entrega.
              </p>
              <span className="card-note">Área prevista</span>
            </article>
          </section>

          <section className="info-panel" aria-labelledby="reports-title">
            <div>
              <p className="card-kicker">Informes</p>
              <h2 id="reports-title">Gestión de informes</h2>
              <p>
                Importa informes CR-03, revisa los datos extraídos y conserva borradores
                antes de realizar el registro definitivo.
              </p>
            </div>
            <button className="card-action-link" type="button" onClick={() => setActiveSection("Informes")}>Abrir informes CR-03</button>
          </section>
        </section>
      )}
    </main>
  );
}
