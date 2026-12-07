"""Compruebo la API y su integración con la base de datos SQLite."""

from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.src.api.app import create_app
from backend.src.api.dependencies import get_db_session
from backend.src.models import Base, Book, Folio, FolioEntry, FolioSlot, Report, ReportPerson, Volume
from backend.src.services.physical_registry import ensure_current_book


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
        assert database_path.exists()
        table_names = inspect(app.state.database_engine).get_table_names()
        assert set(Base.metadata.tables).issubset(set(table_names))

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


def test_physical_position_detail_requires_authentication(tmp_path: Path):
    """Exijo autenticación antes de consultar el detalle de una posición."""
    app = create_app(database_path=tmp_path / "physical-auth.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.get("/api/physical-registry/positions/1")

    assert response.status_code == 401


def test_physical_position_detail_returns_not_found_for_unknown_id(
    tmp_path: Path,
):
    """Devuelvo 404 cuando una cuenta autenticada consulta un ID inexistente."""
    app = create_app(database_path=tmp_path / "physical-not-found.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        setup = client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-segura"},
        )
        assert setup.status_code == 201

        response = client.get("/api/physical-registry/positions/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "La posición física no existe."}


def test_physical_position_detail_returns_occupied_position_without_identity(
    tmp_path: Path,
):
    """Devuelvo el detalle operativo sin exponer el carné de identidad."""
    app = create_app(database_path=tmp_path / "physical-detail.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        setup = client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-segura"},
        )
        assert setup.status_code == 201

        with app.state.session_factory() as session:
            book = ensure_current_book(session, 2026)
            volume = session.scalar(
                __import__("sqlalchemy").select(Volume).where(
                    Volume.book_id == book.id
                )
            )
            folio = session.scalar(
                __import__("sqlalchemy").select(Folio).where(
                    Folio.volume_id == volume.id
                )
            )
            position = session.scalar(
                __import__("sqlalchemy").select(FolioSlot).where(
                    FolioSlot.folio_id == folio.id
                )
            )
            report = Report(
                book_id=book.id,
                academic_year="2026",
                title="Informe de prueba API",
            )
            session.add(report)
            session.flush()
            person = ReportPerson(
                report_id=report.id,
                person_type="PROFESSOR",
                sequence_number=1,
                full_name="Profesor de prueba",
                identity_card="CARNET-NO-EXPONER",
            )
            session.add(person)
            session.flush()
            session.add(
                FolioEntry(
                    report_id=report.id,
                    report_person_id=person.id,
                    folio_slot_id=position.id,
                )
            )
            position_id = position.id
            session.commit()

        response = client.get(
            f"/api/physical-registry/positions/{position_id}"
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["occupied"] is True
    assert payload["person"] == {
        "full_name": "Profesor de prueba",
        "type": "PROFESSOR",
        "sequence_number": 1,
    }
    assert payload["report"] == {
        "title": "Informe de prueba API",
        "academic_year": "2026",
    }
    assert payload["location"] == {
        "book_year": 2026,
        "volume_number": 1,
        "folio_number": 1,
        "position_number": 1,
    }
    assert "CARNET-NO-EXPONER" not in response.text
