"""Creo las tablas iniciales registradas en la metadata."""

from sqlalchemy import Connection, MetaData


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Creo las tablas de los modelos que estén registrados en metadata."""
    # Centralizo la definición de las tablas en los modelos SQLAlchemy.
    # Así evito mantener dos versiones diferentes del mismo esquema.
    metadata.create_all(bind=connection)
