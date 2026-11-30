"""Compruebo la configuración básica de SQLite y la creación de sesiones."""

from sqlalchemy import Column, Integer, MetaData, Table, text

from backend.migrations.runner import apply_migrations
from backend.src.core.database import (
    get_schema_version,
    set_schema_version,
)


def test_sqlite_foreign_keys_are_enabled(engine):
    # Verifico que SQLite tenga activa la validación de claves foráneas.
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA foreign_keys")
        ).scalar_one()

    assert result == 1


def test_sqlite_uses_write_ahead_logging(engine):
    # Compruebo que el motor trabaje con el modo WAL definido para el proyecto.
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA journal_mode")
        ).scalar_one()

    assert result.lower() == "wal"


def test_schema_version_starts_at_zero(engine):
    # Una base SQLite recién creada todavía no tiene migraciones aplicadas.
    assert get_schema_version(engine) == 0


def test_schema_version_can_be_updated(engine):
    # Compruebo que puedo registrar una versión de esquema.
    set_schema_version(engine, 1)

    assert get_schema_version(engine) == 1


def test_session_factory_creates_sessions(session_factory):
    # Verifico que la fábrica entregue una sesión lista para utilizarse.
    with session_factory() as session:
        assert session.is_active


def test_migrations_update_schema_version(engine):
    """Compruebo que el ejecutor aplique la migración inicial."""
    metadata = MetaData()

    # Simulo una tabla registrada para comprobar que se crea correctamente.
    Table("migration_test", metadata, Column("id", Integer, primary_key=True))

    version = apply_migrations(engine, metadata)

    assert version == 1
    assert get_schema_version(engine) == 1


def test_migrations_are_not_applied_twice(engine):
    """Compruebo que una migración aplicada no se ejecute nuevamente."""
    metadata = MetaData()

    Table("migration_test", metadata, Column("id", Integer, primary_key=True))

    apply_migrations(engine, metadata)
    version = apply_migrations(engine, metadata)

    assert version == 1
