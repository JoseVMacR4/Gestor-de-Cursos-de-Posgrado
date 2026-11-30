"""Creo y configuro la aplicación FastAPI del sistema."""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Construyo la aplicación para poder reutilizarla en pruebas y producción."""

    app = FastAPI(
        title="Gestor de Cursos de Posgrado",
        description="API local para gestionar los cursos de posgrado.",
    )

    @app.get("/api/health", tags=["health"])
    def health_check() -> dict[str, str]:
        """Compruebo que el servidor HTTP está respondiendo."""
        return {"status": "ok"}

    return app


# Expongo una instancia para que Uvicorn pueda localizar la aplicación.
app = create_app()
