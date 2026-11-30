"""Defino la migración inicial que crea las tablas registradas en metadata."""

from sqlalchemy import Connection, MetaData


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Creo las tablas que todavía no existen en la base de datos."""
    # La metadata se construirá al importar los modelos; así evito duplicar el esquema aquí.
    metadata.create_all(bind=connection)
