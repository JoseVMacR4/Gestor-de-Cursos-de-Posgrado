"""Compruebo la API y su integración con la base de datos SQLite."""

from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.src.api.app import create_app
from backend.src.api.dependencies import get_db_session
from backend.src.models import Base


def test_health_endpoint_returns_success(tmp_path: Path):
    """Verifico que la API responda correctamente durante su ciclo de vida."""

    app = create_app(database_path=tmp_path / "health.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_application_creates_database_and_applies_migrations(
    tmp_path: Path,
):
    """Compruebo que el inicio cree SQLite y aplique el esquema SYS-01."""

    database_path = tmp_path / "application.db"
    app = create_app(database_path=database_path)

    with TestClient(app, base_url="http://127.0.0.1:80"):
        # Compruebo que se haya creado el archivo en la ruta indicada.
        assert database_path.exists()

        # Verifico que las migraciones hayan creado todas las tablas del modelo.
        table_names = inspect(app.state.database_engine).get_table_names()
        assert set(Base.metadata.tables).issubset(set(table_names))

        # Compruebo que la base de datos tenga aplicada la última migración.
        with app.state.database_engine.connect() as connection:
            schema_version = connection.exec_driver_sql(
                "PRAGMA user_version"
            ).scalar_one()

        assert schema_version == 6


def test_database_session_dependency_provides_a_working_session(
    tmp_path: Path,
):
    """Verifico que un endpoint pueda utilizar la sesión de SQLAlchemy."""

    app = create_app(database_path=tmp_path / "session.db")

    # Añado una ruta de prueba para comprobar la dependencia sin crear
    # un endpoint de negocio que no pertenece todavía a SYS-02.
    @app.get("/api/test-session")
    def read_schema_version(
        session: Session = Depends(get_db_session),
    ) -> dict[str, int]:
        schema_version = session.execute(
            text("PRAGMA user_version")
        ).scalar_one()

        return {"schema_version": schema_version}

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.get("/api/test-session")

    assert response.status_code == 200
    assert response.json() == {"schema_version": 6}


def test_application_clears_sessions_when_lifespan_closes(
    tmp_path: Path,
):
    """Compruebo que el cierre normal invalide todas las sesiones locales."""

    app = create_app(database_path=tmp_path / "sessions-close.db")

    with TestClient(app, base_url="http://127.0.0.1:80"):
        session_store = app.state.session_store
        token = session_store.create_session(user_id=1)

        assert session_store.get_user_id(token) == 1

    assert session_store.get_user_id(token) is None


def test_application_clears_sessions_after_request_exception(
    tmp_path: Path,
):
    """Compruebo que una excepción durante el uso no conserve sesiones."""

    app = create_app(database_path=tmp_path / "sessions-error.db")

    @app.get("/api/test-error")
    def raise_test_error() -> None:
        """Provoco un error controlado para probar el cierre de la API."""
        raise RuntimeError("Error de prueba.")

    with TestClient(
        app,
        base_url="http://127.0.0.1:80",
        raise_server_exceptions=False,
    ) as client:
        session_store = app.state.session_store
        token = session_store.create_session(user_id=1)

        response = client.get("/api/test-error")

        assert response.status_code == 500
        assert session_store.get_user_id(token) == 1

    assert session_store.get_user_id(token) is None
