"""Garantizo que la base de datos solo pueda tener una cuenta local."""

from sqlalchemy import Connection, MetaData


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Impido insertar una segunda cuenta administradora."""
    # Compruebo que no existan datos duplicados antes de activar la protección.
    user_count = connection.exec_driver_sql(
        "SELECT COUNT(*) FROM users"
    ).scalar_one()

    if user_count > 1:
        raise RuntimeError(
            "No se puede aplicar la protección: existen varias cuentas locales."
        )

    # SQLite evalúa este trigger al insertar, incluso si hay operaciones simultáneas.
    connection.exec_driver_sql(
        """
        CREATE TRIGGER prevent_multiple_users
        BEFORE INSERT ON users
        WHEN EXISTS (SELECT 1 FROM users)
        BEGIN
            SELECT RAISE(ABORT, 'Solo se permite una cuenta local.');
        END
        """
    )
