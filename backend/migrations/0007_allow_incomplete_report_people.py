"""Permito conservar personas incompletas y el número declarado de participantes."""

from sqlalchemy import Connection, MetaData


requires_foreign_keys_off = True


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Amplío el modelo de borradores y mantengo las protecciones SQLite existentes."""
    report_columns = {
        row["name"]
        for row in connection.exec_driver_sql("PRAGMA table_info('reports')").mappings()
    }
    if "participants_count" not in report_columns:
        connection.exec_driver_sql(
            "ALTER TABLE reports ADD COLUMN participants_count INTEGER"
        )

    # Completo el dato de informes anteriores con la cantidad real de cursistas guardados.
    connection.exec_driver_sql(
        """
        UPDATE reports
        SET participants_count = (
            SELECT COUNT(*)
            FROM report_persons
            WHERE report_persons.report_id = reports.id
              AND report_persons.person_type = 'STUDENT'
        )
        WHERE participants_count IS NULL
        """
    )

    # Guardo los triggers antes de reconstruir la tabla: SQLite los elimina al borrar la antigua.
    person_triggers = [
        row["sql"]
        for row in connection.exec_driver_sql(
            "SELECT sql FROM sqlite_master "
            "WHERE type = 'trigger' AND tbl_name = 'report_persons' AND sql IS NOT NULL"
        ).mappings()
    ]

    table_info = connection.exec_driver_sql(
        "PRAGMA table_info('report_persons')"
    ).mappings().all()
    if not table_info:
        raise RuntimeError("No existe la tabla report_persons para aplicar la migración.")

    people = metadata.tables.get("report_persons")
    if people is None:
        raise RuntimeError("La metadata no contiene la tabla report_persons.")

    # Reconstruyo la tabla para que tanto bases nuevas como existentes tengan
    # la misma nulabilidad y para verificar la restauración de sus triggers.
    connection.exec_driver_sql(
        "ALTER TABLE report_persons RENAME TO report_persons_legacy"
    )
    people.create(connection)

    quote = connection.dialect.identifier_preparer.quote
    column_names = [column.name for column in people.columns]
    columns_sql = ", ".join(quote(name) for name in column_names)
    connection.exec_driver_sql(
        f"INSERT INTO report_persons ({columns_sql}) "
        f"SELECT {columns_sql} FROM report_persons_legacy"
    )
    connection.exec_driver_sql("DROP TABLE report_persons_legacy")

    # Restauro las protecciones que bloquean cambios estructurales en informes registrados.
    for trigger_sql in person_triggers:
        connection.exec_driver_sql(trigger_sql)

    # El trigger original también debe proteger el nuevo dato del encabezado.
    connection.exec_driver_sql("DROP TRIGGER IF EXISTS protect_registered_report_update")
    connection.exec_driver_sql(
        """
        CREATE TRIGGER protect_registered_report_update
        BEFORE UPDATE ON reports
        WHEN OLD.status = 'REGISTERED' AND (
            OLD.book_id IS NOT NEW.book_id OR
            OLD.academic_year IS NOT NEW.academic_year OR
            OLD.activity_type IS NOT NEW.activity_type OR
            OLD.executing_cems IS NOT NEW.executing_cems OR
            OLD.venue IS NOT NEW.venue OR
            OLD.execution_level IS NOT NEW.execution_level OR
            OLD.teaching_hours IS NOT NEW.teaching_hours OR
            OLD.start_date IS NOT NEW.start_date OR
            OLD.end_date IS NOT NEW.end_date OR
            OLD.student_credits IS NOT NEW.student_credits OR
            OLD.participants_count IS NOT NEW.participants_count OR
            OLD.ruling IS NOT NEW.ruling OR
            OLD.status IS NOT NEW.status OR
            OLD.registered_at IS NOT NEW.registered_at OR
            OLD.created_at IS NOT NEW.created_at
        )
        BEGIN
            SELECT RAISE(ABORT, 'Solo se permite modificar el título de un informe registrado.');
        END
        """
    )
