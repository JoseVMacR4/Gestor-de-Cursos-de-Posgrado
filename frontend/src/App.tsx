// Componente raíz inicial: por ahora solo confirma que React está funcionando.
export default function App() {
  return (
    <main className="app-shell">
      <section className="welcome-panel" aria-labelledby="welcome-title">
        <p className="eyebrow">Aplicación de escritorio</p>
        <h1 id="welcome-title">Gestor de Cursos de Posgrado</h1>
        <p className="welcome-message">
          La interfaz inicial está preparada. En los siguientes bloques
          incorporaremos las pantallas y funcionalidades del sistema.
        </p>
        <div className="status-indicator" role="status">
          <span className="status-dot" aria-hidden="true" />
          Interfaz React iniciada
        </div>
      </section>
    </main>
  );
}
