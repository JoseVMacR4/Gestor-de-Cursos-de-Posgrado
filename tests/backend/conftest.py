"""Preparo recursos aislados para las pruebas de persistencia."""

import pytest

from backend.src.core.database import (
    create_database_engine,
    create_session_factory,
)


@pytest.fixture
def engine(tmp_path):
    # Cada prueba recibe su propio archivo para no compartir datos entre ejecuciones.
    database_path = tmp_path / "test.db"
    engine = create_database_engine(
        f"sqlite:///{database_path.as_posix()}"
    )
    yield engine
    # Libero las conexiones y el archivo temporal al terminar la prueba.
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    # Reutilizo la misma configuración de sesiones que usará la aplicación.
    return create_session_factory(engine)
