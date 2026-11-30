"""Creo y configuro la aplicación FastAPI del sistema."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from backend.migrations.runner import apply_migrations
from backend.src.core.database import (
    create_database_file,
    create_session_factory,
)
from backend.src.core.paths import get_database_path
from backend.src.models import Base


def create_app(database_path: Path | None = None) -> FastAPI:
    """Construyo la aplicación para reutilizarla en pruebas y producción."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Preparo SQLite al iniciar y libero sus recursos al cerrar."""

        # Permito utilizar una ruta temporal durante las pruebas automatizadas.
        selected_database_path = database_path or get_database_path()

        # Creo el archivo y configuro SQLite mediante la infraestructura SYS-01.
        engine = create_database_file(selected_database_path)

        try:
            # Registro los modelos y aplico únicamente las migraciones pendientes.
            apply_migrations(engine, Base.metadata)

            # Comparto la fábrica de sesiones con los endpoints de la aplicación.
            app.state.session_factory = create_session_factory(engine)
            app.state.database_engine = engine
            app.state.database_path = selected_database_path

            yield
        finally:
            # Libero las conexiones cuando FastAPI termina su ciclo de vida.
            engine.dispose()


    app = FastAPI(
        title="Gestor de Cursos de Posgrado",
        description="API local para gestionar los cursos de posgrado.",
        lifespan=lifespan,
    )

    @app.get("/api/health", tags=["health"])
    def health_check() -> dict[str, str]:
        """Compruebo que el servidor HTTP está respondiendo."""
        return {"status": "ok"}

    return app


# Expongo una instancia para que Uvicorn pueda localizar la aplicación.
app = create_app()
