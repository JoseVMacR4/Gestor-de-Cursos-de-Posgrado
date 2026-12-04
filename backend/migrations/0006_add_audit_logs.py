"""Creo la tabla para conservar eventos de seguridad de la aplicación."""

from sqlalchemy import Connection, MetaData, inspect


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Añado el registro de auditoría sin modificar los datos existentes."""

    # Admito bases donde la tabla ya se haya creado desde la metadata actual.
    if inspect(connection).has_table("audit_logs"):
        return

    connection.exec_driver_sql(
        """
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            event_type VARCHAR(50) NOT NULL,
            username VARCHAR(100),
            occurred_at DATETIME NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
        )
        """
    )
    connection.exec_driver_sql(
        "CREATE INDEX ix_audit_logs_occurred_at ON audit_logs (occurred_at)"
    )
