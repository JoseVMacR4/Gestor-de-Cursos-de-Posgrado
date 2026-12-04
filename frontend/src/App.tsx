import { useState, type FormEvent } from "react";

const navigationItems = [
  "Inicio",
  "Informes",
  "Registro físico",
  "Certificados",
  "Configuración",
] as const;

type Section = (typeof navigationItems)[number];

// Componente raíz: permite acceder al inicio y a la configuración local.
export default function App() {
  const [activeSection, setActiveSection] = useState<Section>("Inicio");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [feedback, setFeedback] = useState("");
  const [feedbackType, setFeedbackType] = useState<"success" | "error" | "">("");
  const [isSaving, setIsSaving] = useState(false);

  async function handlePasswordChange(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback("");
    setFeedbackType("");

    if (newPassword.length < 8) {
      setFeedback("La nueva contraseña debe tener al menos 8 caracteres.");
      setFeedbackType("error");
      return;
    }

    if (newPassword !== confirmPassword) {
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
      const result = (await response.json()) as {
        message?: string;
        detail?: string;
      };

      if (!response.ok) {
        throw new Error(result.detail ?? "No se pudo cambiar la contraseña.");
      }

      setFeedback(result.message ?? "La contraseña se cambió correctamente.");
      setFeedbackType("success");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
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

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">GP</span>
          <span className="brand-name">Gestor de Cursos de Posgrado</span>
        </div>
        <span className="local-status">Aplicación local</span>
      </header>

      <nav className="main-nav" aria-label="Navegación principal">
        {navigationItems.map((item) => {
          const isAvailable = item === "Inicio" || item === "Configuración";
          return isAvailable ? (
            <button
              className={`nav-item nav-button${activeSection === item ? " nav-item-active" : ""}`}
              type="button"
              key={item}
              aria-current={activeSection === item ? "page" : undefined}
              onClick={() => {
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

      {activeSection === "Configuración" ? (
        <section className="page-content" aria-labelledby="page-title">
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
              <label className="field-label" htmlFor="current-password">
                Contraseña actual
              </label>
              <input
                id="current-password"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                required
              />

              <label className="field-label" htmlFor="new-password">
                Nueva contraseña
              </label>
              <input
                id="new-password"
                type="password"
                autoComplete="new-password"
                minLength={8}
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
                required
              />
              <p className="field-hint">Debe contener al menos 8 caracteres.</p>

              <label className="field-label" htmlFor="confirm-password">
                Confirmar nueva contraseña
              </label>
              <input
                id="confirm-password"
                type="password"
                autoComplete="new-password"
                minLength={8}
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                required
              />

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
        <section className="page-content" aria-labelledby="page-title">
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
                Consulta visual del registro físico. La información se mostrará
                cuando esté disponible en el sistema.
              </p>
              <span className="card-note">Consulta del registro</span>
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
                Esta área se incorporará cuando se implemente el flujo de
                informes. No se muestran registros de ejemplo.
              </p>
            </div>
            <span className="planned-label">Previsto</span>
          </section>
        </section>
      )}
    </main>
  );
}
