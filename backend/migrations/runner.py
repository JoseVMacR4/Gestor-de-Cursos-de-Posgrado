"""Ejecuto las migraciones pendientes de la base de datos."""

from importlib import import_module

from sqlalchemy import Engine, MetaData

# Mantengo las migraciones ordenadas por su número de versión.
MIGRATIONS = (
    (1, "backend.migrations.0001_initial_schema"),
    (2, "backend.migrations.0002_draft_reports"),
    (3, "backend.migrations.0003_protect_registered_reports"),
    (4, "backend.migrations.0004_add_user_recovery"),
    (5, "backend.migrations.0005_enforce_single_user"),
    (6, "backend.migrations.0006_add_audit_logs"),
    (7, "backend.migrations.0007_allow_incomplete_report_people"),
    (8, "backend.migrations.0008_close_unused_folio_slots"),
)


def apply_migrations(engine: Engine, metadata: MetaData) -> int:
    """Aplico en orden las migraciones que todavía no tiene la base de datos."""
    with engine.connect() as connection:
        # Consulto la versión y cierro la transacción de lectura.
        current_version = int(
            connection.exec_driver_sql("PRAGMA user_version").scalar_one()
        )
        connection.commit()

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

            migration = import_module(module_path)
            needs_foreign_keys_off = getattr(
                migration, "requires_foreign_keys_off", False
            )

            if needs_foreign_keys_off:
                # SQLite solo permite cambiar esta opción fuera de una transacción.
                connection.exec_driver_sql("PRAGMA foreign_keys = OFF")
                connection.commit()
                # Evito que el renombrado temporal cambie las referencias existentes.
                connection.exec_driver_sql("PRAGMA legacy_alter_table = ON")
                connection.commit()

            try:
                # Cada versión y su número quedan confirmados en una sola transacción.
                with connection.begin():
                    migration.upgrade(connection, metadata)

                    if needs_foreign_keys_off:
                        # Verifico que la reconstrucción no haya dejado referencias rotas.
                        violations = connection.exec_driver_sql(
                            "PRAGMA foreign_key_check"
                        ).all()
                        if violations:
                            raise RuntimeError(
                                "La migración produjo referencias foráneas inválidas."
                            )

                    connection.exec_driver_sql(
                        f"PRAGMA user_version = {version}"
                    )
                current_version = version
            finally:
                if needs_foreign_keys_off:
                    # Restauro la configuración normal incluso si la migración falla.
                    connection.exec_driver_sql("PRAGMA legacy_alter_table = OFF")
                    connection.commit()
                    connection.exec_driver_sql("PRAGMA foreign_keys = ON")
                    connection.commit()

    return current_version
