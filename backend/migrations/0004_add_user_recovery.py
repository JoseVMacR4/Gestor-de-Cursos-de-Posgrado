"""Añado el hash del código de recuperación a las cuentas locales."""

from sqlalchemy import Connection, MetaData, inspect


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Incorporo el campo de recuperación sin alterar las cuentas existentes."""
    # Compruebo la estructura real para admitir bases creadas con versiones previas.
    columns = {
        column["name"]
        for column in inspect(connection).get_columns("users")
    }

    # La creación inicial puede haber utilizado ya la metadata más reciente.
    if "recovery_code_hash" in columns:
        return

    # Mantengo el campo opcional para no invalidar usuarios ya existentes.
    connection.exec_driver_sql(
        "ALTER TABLE users ADD COLUMN recovery_code_hash VARCHAR(255)"
    )
