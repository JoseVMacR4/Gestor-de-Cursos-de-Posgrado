// Componente raíz: presenta la pantalla de inicio y los accesos previstos para esta entrega.
export default function App() {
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
        <span className="nav-item nav-item-active" aria-current="page">Inicio</span>
        <span className="nav-item">Informes</span>
        <span className="nav-item">Registro físico</span>
        <span className="nav-item">Certificados</span>
        <span className="nav-item">Configuración</span>
      </nav>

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
    </main>
  );
}
