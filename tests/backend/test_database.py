"""Compruebo la configuración básica de SQLite y la creación de sesiones."""

from sqlalchemy import inspect, text

from backend.migrations.runner import apply_migrations
from backend.src.core.database import (
    get_schema_version,
    set_schema_version,
)
from backend.src.models import Base


def test_sqlite_foreign_keys_are_enabled(engine):
    # Verifico que SQLite tenga activa la validación de claves foráneas.
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA foreign_keys")
        ).scalar_one()

    assert result == 1


def test_sqlite_uses_write_ahead_logging(engine):
    # Compruebo que el motor trabaje con el modo WAL definido para el proyecto.
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA journal_mode")
        ).scalar_one()

    assert result.lower() == "wal"


def test_schema_version_starts_at_zero(engine):
    # Una base SQLite recién creada todavía no tiene migraciones aplicadas.
    assert get_schema_version(engine) == 0


def test_schema_version_can_be_updated(engine):
    # Compruebo que puedo registrar una versión de esquema.
    set_schema_version(engine, 1)

    assert get_schema_version(engine) == 1


def test_session_factory_creates_sessions(session_factory):
    # Verifico que la fábrica entregue una sesión lista para utilizarse.
    with session_factory() as session:
        assert session.is_active


def test_initial_migration_creates_all_ten_model_tables(engine):
    """Ejecuto la migración real y verifico las diez tablas del proyecto."""
    # Uso la metadata real, no una tabla ficticia, en una base temporal.
    version = apply_migrations(engine, Base.metadata)

    assert version == 7
    assert get_schema_version(engine) == 7
    with engine.connect() as connection:
        report_columns = {row["name"] for row in connection.exec_driver_sql("PRAGMA table_info('reports')").mappings()}
        person_columns = {row["name"]: bool(row["notnull"]) for row in connection.exec_driver_sql("PRAGMA table_info('report_persons')").mappings()}
        assert "participants_count" in report_columns
        assert person_columns["full_name"] is False
        assert person_columns["identity_card"] is False

    # Compruebo que la migración haya creado todas las entidades registradas.
    assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)


def test_initial_migration_is_not_applied_twice(engine):
    """Compruebo que la migración inicial no se repita sobre el mismo esquema."""
    apply_migrations(engine, Base.metadata)
    version = apply_migrations(engine, Base.metadata)

    assert version == 7
    assert get_schema_version(engine) == 7
    assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)


def test_second_migration_preserves_existing_reports_and_assignments(engine):
    """Migro una base antigua y conservo informes, personas y asignaciones físicas."""
    # Creo todas las tablas actuales excepto reports, que simulo con el esquema anterior.
    for table in Base.metadata.sorted_tables:
        if table.name != "reports":
            table.create(engine, checkfirst=True)

    with engine.begin() as connection:
        # Esta es la estructura NOT NULL que tenía reports antes de la migración.
        connection.exec_driver_sql(
            """
            CREATE TABLE reports (
                id INTEGER NOT NULL PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id),
                academic_year VARCHAR(50) NOT NULL,
                activity_type VARCHAR(150) NOT NULL,
                title VARCHAR(500) NOT NULL,
                executing_cems VARCHAR(250) NOT NULL,
                venue VARCHAR(250) NOT NULL,
                execution_level VARCHAR(150) NOT NULL,
                teaching_hours NUMERIC NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                student_credits NUMERIC NOT NULL,
                ruling VARCHAR(250) NOT NULL,
                status VARCHAR(20) NOT NULL,
                registered_at DATETIME,
                created_at DATETIME NOT NULL,
                CONSTRAINT ck_reports_status
                    CHECK (status IN ('DRAFT', 'REGISTERED')),
                CONSTRAINT ck_reports_date_order
                    CHECK (end_date >= start_date)
            )
            """
        )

        book_id = connection.execute(
            text(
                "INSERT INTO books (year, created_at) "
                "VALUES (2026, CURRENT_TIMESTAMP) RETURNING id"
            )
        ).scalar_one()
        report_id = connection.execute(
            text(
                "INSERT INTO reports "
                "(book_id, academic_year, activity_type, title, executing_cems, "
                "venue, execution_level, teaching_hours, start_date, end_date, "
                "student_credits, ruling, status, created_at) "
                "VALUES (:book_id, '2026', 'Curso', 'Informe conservado', 'CEMS', "
                "'Sede', 'Nacional', 10, '2026-01-01', '2026-01-02', 2, "
                "'Dictamen', 'DRAFT', CURRENT_TIMESTAMP) RETURNING id"
            ),
            {"book_id": book_id},
        ).scalar_one()
        person_id = connection.execute(
            text(
                "INSERT INTO report_persons "
                "(report_id, person_type, sequence_number, full_name, identity_card) "
                "VALUES (:report_id, 'PROFESSOR', 1, 'Profesor conservado', 'ID-OLD') "
                "RETURNING id"
            ),
            {"report_id": report_id},
        ).scalar_one()
        volume_id = connection.execute(
            text(
                "INSERT INTO volumes (book_id, volume_number, created_at) "
                "VALUES (:book_id, 1, CURRENT_TIMESTAMP) RETURNING id"
            ),
            {"book_id": book_id},
        ).scalar_one()
        folio_id = connection.execute(
            text(
                "INSERT INTO folios (volume_id, folio_number) "
                "VALUES (:volume_id, 1) RETURNING id"
            ),
            {"volume_id": volume_id},
        ).scalar_one()
        slot_id = connection.execute(
            text(
                "INSERT INTO folio_slots (folio_id, slot_number) "
                "VALUES (:folio_id, 1) RETURNING id"
            ),
            {"folio_id": folio_id},
        ).scalar_one()
        connection.execute(
            text(
                "INSERT INTO folio_entries "
                "(report_id, report_person_id, folio_slot_id) "
                "VALUES (:report_id, :person_id, :slot_id)"
            ),
            {
                "report_id": report_id,
                "person_id": person_id,
                "slot_id": slot_id,
            },
        )
        # Simulo que la migración inicial ya fue aplicada en esta base antigua.
        connection.exec_driver_sql("PRAGMA user_version = 1")

    # La migración debe permitir los campos opcionales sin perder las relaciones.
    assert apply_migrations(engine, Base.metadata) == 7

    with engine.connect() as connection:
        report = connection.execute(
            text(
                "SELECT title, book_id FROM reports WHERE id = :report_id"
            ),
            {"report_id": report_id},
        ).one()
        person = connection.execute(
            text(
                "SELECT full_name FROM report_persons WHERE id = :person_id"
            ),
            {"person_id": person_id},
        ).scalar_one()
        entry_count = connection.execute(
            text(
                "SELECT COUNT(*) FROM folio_entries "
                "WHERE report_id = :report_id AND report_person_id = :person_id"
            ),
            {"report_id": report_id, "person_id": person_id},
        ).scalar_one()
        violations = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
        foreign_keys_enabled = connection.exec_driver_sql(
            "PRAGMA foreign_keys"
        ).scalar_one()
        report_columns = connection.exec_driver_sql(
            "PRAGMA table_info('reports')"
        ).mappings().all()

    assert report.title == "Informe conservado"
    assert report.book_id == book_id
    assert person == "Profesor conservado"
    assert entry_count == 1
    assert violations == []
    assert foreign_keys_enabled == 1
    assert all(
        not column["notnull"]
        for column in report_columns
        if column["name"] in {
            "book_id", "academic_year", "activity_type", "title",
            "executing_cems", "venue", "execution_level", "teaching_hours",
            "start_date", "end_date", "student_credits", "ruling",
        }
    )


def test_later_migrations_add_report_draft_fields_to_an_existing_database(engine):
    """Añado auditoría a una base que ya tenía las cinco migraciones anteriores."""
    # Simulo una instalación existente sin la tabla incorporada en SYS-03.
    for table in Base.metadata.sorted_tables:
        if table.name != "audit_logs":
            table.create(engine, checkfirst=True)

    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA user_version = 5")

    assert apply_migrations(engine, Base.metadata) == 7
    assert "audit_logs" in inspect(engine).get_table_names()
