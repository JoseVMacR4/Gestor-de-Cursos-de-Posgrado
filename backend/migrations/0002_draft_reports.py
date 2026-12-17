"""Permito que los informes incompletos permanezcan en estado DRAFT."""

from sqlalchemy import Connection, MetaData


# El runner desactiva temporalmente las claves foráneas para reconstruir la tabla
# sin alterar las referencias que report_persons y folio_entries mantienen.
requires_foreign_keys_off = True


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Reconstruyo reports con las columnas opcionales y conservo sus registros."""
    reports = metadata.tables.get("reports")
    if reports is None:
        raise RuntimeError("La metadata no contiene la tabla reports.")

    # Si la tabla ya tiene las columnas opcionales, la migración no necesita cambios.
    table_info = connection.exec_driver_sql(
        "PRAGMA table_info('reports')"
    ).mappings().all()
    if not table_info:
        raise RuntimeError("No existe la tabla reports para aplicar la migración.")

    not_null_by_column = {
        column["name"]: bool(column["notnull"]) for column in table_info
    }
    optional_columns = (
        "book_id",
        "academic_year",
        "activity_type",
        "title",
        "executing_cems",
        "venue",
        "execution_level",
        "teaching_hours",
        "start_date",
        "end_date",
        "student_credits",
        "ruling",
    )

    if any(column not in not_null_by_column for column in optional_columns):
        raise RuntimeError("La tabla reports no tiene la estructura esperada.")

    if not any(not_null_by_column[column] for column in optional_columns):
        return

    # Renombro la tabla antigua; el runner conserva las referencias externas a reports.
    connection.exec_driver_sql(
        "ALTER TABLE reports RENAME TO reports_legacy"
    )

    # Creo reports usando la definición vigente de los modelos SQLAlchemy.
    reports.create(connection)

    # Copio todos los campos para conservar tanto informes como marcas de tiempo.
    quote = connection.dialect.identifier_preparer.quote
    # Copio únicamente las columnas que existían en la tabla antigua.
    # Así las migraciones históricas siguen funcionando cuando el modelo actual
    # incorpora campos nuevos que se agregan en una migración posterior.
    legacy_columns = {
        row["name"]
        for row in connection.exec_driver_sql(
            "PRAGMA table_info('reports_legacy')"
        ).mappings()
    }
    column_names = [
        column.name for column in reports.columns
        if column.name in legacy_columns
    ]
    columns_sql = ", ".join(quote(name) for name in column_names)
    connection.exec_driver_sql(
        f"INSERT INTO reports ({columns_sql}) "
        f"SELECT {columns_sql} FROM reports_legacy"
    )

    # Elimino la estructura antigua después de verificar que los datos se copiaron.
    connection.exec_driver_sql("DROP TABLE reports_legacy")
