"""Creo y configuro la aplicación FastAPI del sistema."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from backend.migrations.runner import apply_migrations
from backend.src.api.routes.auth import router as auth_router
from backend.src.api.routes.physical_registry import router as physical_registry_router
from backend.src.api.routes.reports import router as reports_router
from backend.src.core.database import (
    create_database_file,
    create_session_factory,
)
from backend.src.core.paths import get_database_path
from backend.src.models import Base
from backend.src.security.local_request_guard import LocalRequestGuard
from backend.src.security.login_limiter import LoginAttemptLimiter
from backend.src.security.sessions import SessionStore
from backend.src.services.physical_registry import ensure_current_book


def create_app(database_path: Path | None = None) -> FastAPI:
    """Construyo la aplicación para reutilizarla en pruebas y producción."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Preparo los recursos locales y los libero al cerrar."""

        # Mantengo las sesiones autenticadas solo durante la vida de la API.
        session_store = SessionStore()
        app.state.session_store = session_store
        app.state.login_limiter = LoginAttemptLimiter()
        app.state.recovery_limiter = LoginAttemptLimiter()
        engine = None

        try:
            # Permito utilizar una ruta temporal durante las pruebas automatizadas.
            selected_database_path = database_path or get_database_path()

            # Creo el archivo y configuro SQLite mediante la infraestructura SYS-01.
            engine = create_database_file(selected_database_path)

            # Registro los modelos y aplico únicamente las migraciones pendientes.
            apply_migrations(engine, Base.metadata)

            # Comparto los recursos con los endpoints de la aplicación.
            app.state.session_factory = create_session_factory(engine)
            # Creo el libro del año y su primer tomo antes de aceptar consultas.
            with app.state.session_factory() as session:
                ensure_current_book(session)
            app.state.database_engine = engine
            app.state.database_path = selected_database_path

            yield
        finally:
            # Invalido todas las sesiones incluso si el inicio o el cierre falla.
            session_store.clear()

            # Libero las conexiones si el motor llegó a crearse.
            if engine is not None:
                engine.dispose()

    app = FastAPI(
        title="Gestor de Cursos de Posgrado",
        description="API local para gestionar los cursos de posgrado.",
        lifespan=lifespan,
    )
    app.add_middleware(LocalRequestGuard)

    app.include_router(auth_router)
    app.include_router(physical_registry_router)
    app.include_router(reports_router)

    @app.get("/api/health", tags=["health"])
    def health_check() -> dict[str, str]:
        """Compruebo que el servidor HTTP está respondiendo."""
        return {"status": "ok"}

    return app


# Expongo una instancia para que Uvicorn pueda localizar la aplicación.
app = create_app()
