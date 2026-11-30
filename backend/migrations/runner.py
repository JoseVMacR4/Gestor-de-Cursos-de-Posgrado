"""Ejecuto las migraciones pendientes de la base de datos."""

from importlib import import_module

from sqlalchemy import Engine, MetaData

# Mantengo las migraciones ordenadas por su número de versión.
MIGRATIONS = (
    (1, "backend.migrations.0001_initial_schema"),
)


def apply_migrations(engine: Engine, metadata: MetaData) -> int:
    """Aplico en orden las migraciones que todavía no tiene la base de datos."""
    with engine.begin() as connection:
        # Consulto qué versión del esquema está instalada actualmente.
        current_version = int(
            connection.exec_driver_sql("PRAGMA user_version").scalar_one()
        )

        latest_version = MIGRATIONS[-1][0] if MIGRATIONS else 0

        if current_version > latest_version:
            raise RuntimeError(
                "La base de datos tiene una versión de esquema "
                "más reciente que la soportada por esta aplicación."
            )

        for version, module_path in MIGRATIONS:
            # No vuelvo a ejecutar migraciones que ya fueron aplicadas.
            if version <= current_version:
                continue

            # Cargo la migración correspondiente a la siguiente versión.
            migration = import_module(module_path)
            migration.upgrade(connection, metadata)

            # Registro la versión dentro de la misma transacción.
            connection.exec_driver_sql(
                f"PRAGMA user_version = {version}"
            )
            current_version = version

    return current_version
