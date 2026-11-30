"""Configuro SQLite, el motor SQLAlchemy y las sesiones de trabajo."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Registro la versión inicial del esquema; las migraciones posteriores la incrementarán.
SCHEMA_VERSION = 1


def create_database_engine(database_url: str) -> Engine:
    """Creo el motor y aplico las opciones necesarias para SQLite."""
    engine = create_engine(
        database_url,
        # SQLite necesita esta opción cuando la sesión puede usarse desde otro hilo.
        connect_args={"check_same_thread": False}
        if database_url.startswith("sqlite")
        else {},
    )

    if database_url.startswith("sqlite"):
        # Ejecuto estas instrucciones cada vez que SQLAlchemy abre una conexión.
        @event.listens_for(engine, "connect")
        def configure_sqlite(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            # Obligo a SQLite a respetar las claves foráneas definidas en los modelos.
            cursor.execute("PRAGMA foreign_keys = ON")
            # Activo WAL para mejorar la convivencia entre lecturas y escrituras.
            cursor.execute("PRAGMA journal_mode = WAL")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Preparo una fábrica para abrir sesiones vinculadas al motor recibido."""
    return sessionmaker(
        bind=engine,
        # Evito escrituras automáticas antes de que el servicio decida confirmarlas.
        autoflush=False,
        # Mantengo disponibles los atributos después de cerrar la sesión.
        expire_on_commit=False,
    )


def get_session(
    session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Entrego una sesión y garantizo su cierre al terminar de utilizarla."""
    session = session_factory()
    try:
        yield session
    finally:
        # Cierro siempre la sesión, incluso si la operación que la usa falla.
        session.close()


def get_schema_version(engine: Engine) -> int:
    """Consulto la versión de esquema guardada por SQLite."""
    with engine.connect() as connection:
        return int(
            connection.exec_driver_sql("PRAGMA user_version").scalar_one()
        )


def set_schema_version(engine: Engine, version: int) -> None:
    """Guardo la versión aplicada para controlar futuras migraciones."""
    with engine.begin() as connection:
        # Convierto el valor a entero antes de incorporarlo a la instrucción PRAGMA.
        connection.exec_driver_sql(f"PRAGMA user_version = {int(version)}")


def create_database_file(path: Path) -> Engine:
    """Creo la carpeta de datos si falta y preparo el motor del archivo SQLite."""
    # La base de datos debe vivir en una ruta escribible fuera de los recursos empaquetados.
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_database_engine(f"sqlite:///{path.as_posix()}")
