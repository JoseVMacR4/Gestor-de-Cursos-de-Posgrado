"""Configuro SQLite, el motor SQLAlchemy y las sesiones de trabajo."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, make_url
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine(database_url: str | URL) -> Engine:
    """Creo el motor y aplico las opciones necesarias para SQLite."""
    # Identifico el tipo de base de datos sin depender del formato de la URL.
    is_sqlite = make_url(database_url).get_backend_name() == "sqlite"

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False} if is_sqlite else {},
    )

    if is_sqlite:
        @event.listens_for(engine, "connect")
        def configure_sqlite(dbapi_connection, _connection_record):
            # Activo las claves foráneas en cada conexión SQLite.
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.close()

        # WAL se configura una sola vez al preparar el motor, no en cada conexión.
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA journal_mode = WAL")

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Preparo una fábrica para abrir sesiones vinculadas al motor recibido."""
    return sessionmaker(
        bind=engine,
        autoflush=False,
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
    """Creo la carpeta de datos y preparo el motor del archivo SQLite."""
    path.parent.mkdir(parents=True, exist_ok=True)

    # URL.create evita errores con espacios y caracteres especiales en Windows.
    database_url = URL.create(
        "sqlite",
        database=str(path.resolve()),
    )
    return create_database_engine(database_url)
