"""Compruebo que el modelo SQLAlchemy registra las diez tablas y sus reglas."""

import warnings

from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, SAWarning
from sqlalchemy.orm import configure_mappers

from backend.src.models import (
    AuditLog,
    Base,
    Book,
    Folio,
    FolioEntry,
    FolioSlot,
    Report,
    ReportApproval,
    ReportPerson,
    User,
    Volume,
)


def test_metadata_contains_all_ten_tables():
    """Verifico que la importación del paquete registra todas las entidades."""
    assert set(Base.metadata.tables) == {
        "users",
        "audit_logs",
        "books",
        "volumes",
        "folios",
        "folio_slots",
        "reports",
        "report_persons",
        "folio_entries",
        "report_approvals",
    }


def test_schema_can_be_created_and_has_foreign_keys(engine):
    """Creo el esquema solo en la base temporal de pruebas y reviso sus relaciones."""
    Base.metadata.create_all(engine)

    inspector = inspect(engine)
    assert set(inspector.get_table_names()) == set(Base.metadata.tables)
    assert inspector.get_foreign_keys("volumes")
    assert inspector.get_foreign_keys("folios")
    assert inspector.get_foreign_keys("folio_slots")
    assert inspector.get_foreign_keys("reports")
    assert inspector.get_foreign_keys("report_persons")
    assert len(inspector.get_foreign_keys("folio_entries")) == 3
    assert inspector.get_foreign_keys("report_approvals")


def test_database_rejects_invalid_folio_and_slot_numbers(engine):
    """Compruebo que SQLite aplica los límites físicos definidos en el modelo."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        book_id = connection.execute(
            text("INSERT INTO books (year, created_at) VALUES (2026, CURRENT_TIMESTAMP) RETURNING id")
        ).scalar_one()
        volume_id = connection.execute(
            text(
                "INSERT INTO volumes (book_id, volume_number, created_at) "
                "VALUES (:book_id, 1, CURRENT_TIMESTAMP) RETURNING id"
            ),
            {"book_id": book_id},
        ).scalar_one()

        try:
            connection.execute(
                text("INSERT INTO folios (volume_id, folio_number) VALUES (:volume_id, 201)"),
                {"volume_id": volume_id},
            )
        except IntegrityError:
            pass
        else:
            raise AssertionError("La base aceptó un folio fuera del rango 1–200.")

        # Inserto un folio válido para comprobar también el límite de sus posiciones.
        folio_id = connection.execute(
            text(
                "INSERT INTO folios (volume_id, folio_number) "
                "VALUES (:volume_id, 1) RETURNING id"
            ),
            {"volume_id": volume_id},
        ).scalar_one()

        try:
            connection.execute(
                text(
                    "INSERT INTO folio_slots (folio_id, slot_number) "
                    "VALUES (:folio_id, 26)"
                ),
                {"folio_id": folio_id},
            )
        except IntegrityError:
            pass
        else:
            raise AssertionError("La base aceptó una posición fuera del rango 1–25.")


def test_model_defines_unique_physical_assignment_and_composite_person_key():
    """Verifico las restricciones que evitan duplicar personas y posiciones."""
    entry_constraints = {
        constraint.name for constraint in FolioEntry.__table__.constraints
    }
    person_constraints = {
        constraint.name for constraint in ReportPerson.__table__.constraints
    }

    assert "uq_folio_entries_person" in entry_constraints
    assert "uq_folio_entries_slot" in entry_constraints
    assert "fk_folio_entries_report_person" in entry_constraints
    assert "uq_report_persons_report_id_id" in person_constraints


def test_draft_people_can_have_incomplete_type_specific_fields(engine):
    """Permito guardar personas incompletas mientras el informe sigue en preparación."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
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
                "VALUES (:book_id, '2026', 'Curso', 'Informe de prueba', 'CEMS', "
                "'Sede', 'Nacional', 1, '2026-01-01', '2026-01-01', 1, "
                "'Dictamen', 'DRAFT', CURRENT_TIMESTAMP) RETURNING id"
            ),
            {"book_id": book_id},
        ).scalar_one()

        # Solo guardo los datos comunes; el resto se completará antes del registro.
        connection.execute(
            text(
                "INSERT INTO report_persons "
                "(report_id, person_type, sequence_number, full_name, identity_card) "
                "VALUES (:report_id, 'PROFESSOR', 1, 'Profesor de prueba', 'ID-1')"
            ),
            {"report_id": report_id},
        )
        connection.execute(
            text(
                "INSERT INTO report_persons "
                "(report_id, person_type, sequence_number, full_name, identity_card) "
                "VALUES (:report_id, 'STUDENT', 2, 'Cursista de prueba', 'ID-2')"
            ),
            {"report_id": report_id},
        )


def test_database_rejects_fields_that_do_not_match_person_type(engine):
    """Evito guardar datos de profesor en cursistas o viceversa."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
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
                "VALUES (:book_id, '2026', 'Curso', 'Informe de prueba', 'CEMS', "
                "'Sede', 'Nacional', 1, '2026-01-01', '2026-01-01', 1, "
                "'Dictamen', 'DRAFT', CURRENT_TIMESTAMP) RETURNING id"
            ),
            {"book_id": book_id},
        ).scalar_one()

        # Un cursista no puede tener horas docentes ni créditos de profesor.
        try:
            with connection.begin_nested():
                connection.execute(
                    text(
                        "INSERT INTO report_persons "
                        "(report_id, person_type, sequence_number, full_name, "
                        "identity_card, teaching_hours) "
                        "VALUES (:report_id, 'STUDENT', 1, 'Cursista', 'ID-1', 2)"
                    ),
                    {"report_id": report_id},
                )
        except IntegrityError:
            pass
        else:
            raise AssertionError("La base aceptó campos de profesor en un cursista.")


def test_composite_foreign_key_rejects_person_from_another_report(engine):
    """Compruebo que una asignación no mezcle personas de informes diferentes."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        book_id = connection.execute(
            text(
                "INSERT INTO books (year, created_at) "
                "VALUES (2026, CURRENT_TIMESTAMP) RETURNING id"
            )
        ).scalar_one()

        # Creo dos informes independientes dentro del mismo libro.
        report_ids = []
        for title in ("Informe A", "Informe B"):
            report_ids.append(
                connection.execute(
                    text(
                        "INSERT INTO reports "
                        "(book_id, academic_year, activity_type, title, executing_cems, "
                        "venue, execution_level, teaching_hours, start_date, end_date, "
                        "student_credits, ruling, status, created_at) "
                        "VALUES (:book_id, '2026', 'Curso', :title, 'CEMS', 'Sede', "
                        "'Nacional', 1, '2026-01-01', '2026-01-01', 1, "
                        "'Dictamen', 'DRAFT', CURRENT_TIMESTAMP) RETURNING id"
                    ),
                    {"book_id": book_id, "title": title},
                ).scalar_one()
            )

        report_a_id, report_b_id = report_ids

        # La persona pertenece al informe A.
        person_a_id = connection.execute(
            text(
                "INSERT INTO report_persons "
                "(report_id, person_type, sequence_number, full_name, identity_card) "
                "VALUES (:report_id, 'PROFESSOR', 1, 'Profesor A', 'ID-A') "
                "RETURNING id"
            ),
            {"report_id": report_a_id},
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

        # Intento vincular la persona del informe A al informe B: SQLite debe impedirlo.
        try:
            with connection.begin_nested():
                connection.execute(
                    text(
                        "INSERT INTO folio_entries "
                        "(report_id, report_person_id, folio_slot_id) "
                        "VALUES (:report_id, :person_id, :slot_id)"
                    ),
                    {
                        "report_id": report_b_id,
                        "person_id": person_a_id,
                        "slot_id": slot_id,
                    },
                )
        except IntegrityError:
            pass
        else:
            raise AssertionError(
                "La base permitió asignar a un informe una persona de otro informe."
            )


def test_model_classes_match_the_expected_tables():
    """Compruebo explícitamente el vínculo de cada clase con su tabla."""
    assert User.__tablename__ == "users"
    assert Book.__tablename__ == "books"
    assert Volume.__tablename__ == "volumes"
    assert Folio.__tablename__ == "folios"
    assert FolioSlot.__tablename__ == "folio_slots"
    assert Report.__tablename__ == "reports"
    assert ReportPerson.__tablename__ == "report_persons"
    assert FolioEntry.__tablename__ == "folio_entries"
    assert ReportApproval.__tablename__ == "report_approvals"
    assert AuditLog.__tablename__ == "audit_logs"



def test_draft_report_can_be_created_without_general_fields(engine):
    """Permito iniciar un borrador sin haber completado los datos generales."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        report_id = connection.execute(
            text(
                "INSERT INTO reports (status, created_at) "
                "VALUES ('DRAFT', CURRENT_TIMESTAMP) RETURNING id"
            )
        ).scalar_one()

    assert report_id > 0


def test_draft_report_can_be_partially_completed(engine):
    """Permito guardar un borrador con solo algunos datos generales."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO reports (title, activity_type, status, created_at) "
                "VALUES ('Título provisional', 'Curso', 'DRAFT', CURRENT_TIMESTAMP)"
            )
        )


def test_registered_report_requires_all_general_fields(engine):
    """Impido que un informe incompleto pase directamente a REGISTERED."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        try:
            with connection.begin_nested():
                # Primero guardo el borrador y después intento registrarlo incompleto.
                report_id = connection.execute(
                    text(
                        "INSERT INTO reports (status, created_at) "
                        "VALUES ('DRAFT', CURRENT_TIMESTAMP) RETURNING id"
                    )
                ).scalar_one()
                connection.execute(
                    text(
                        "UPDATE reports SET status = 'REGISTERED', "
                        "registered_at = CURRENT_TIMESTAMP WHERE id = :report_id"
                    ),
                    {"report_id": report_id},
                )
        except IntegrityError:
            pass
        else:
            raise AssertionError(
                "La base permitió registrar un informe sin sus datos obligatorios."
            )


def test_registered_report_accepts_complete_general_fields(engine):
    """Acepto el estado REGISTERED cuando todos los datos generales están presentes."""
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        book_id = connection.execute(
            text(
                "INSERT INTO books (year, created_at) "
                "VALUES (2026, CURRENT_TIMESTAMP) RETURNING id"
            )
        ).scalar_one()
        connection.execute(
            text(
                "INSERT INTO reports "
                "(book_id, academic_year, activity_type, title, executing_cems, "
                "venue, execution_level, teaching_hours, start_date, end_date, "
                "student_credits, ruling, status, registered_at, created_at) "
                "VALUES (:book_id, '2026', 'Curso', 'Informe completo', 'CEMS', "
                "'Sede', 'Nacional', 10, '2026-01-01', '2026-01-02', 2, "
                "'Dictamen', 'REGISTERED', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            ),
            {"book_id": book_id},
        )


def test_sqlalchemy_relationships_configure_without_overlap_warnings():
    """Compruebo que las relaciones no generen advertencias de escritura compartida."""
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", SAWarning)
        configure_mappers()

    overlap_warnings = [
        warning for warning in captured
        if issubclass(warning.category, SAWarning)
        and "overlap" in str(warning.message).lower()
    ]
    assert overlap_warnings == []


def test_folio_entry_relationships_are_readable_and_consistent(engine, session_factory):
    """Consulto el informe y la persona desde la asignación física guardada."""
    from datetime import date

    # Preparo las tablas y creo los objetos relacionados en una sesión aislada.
    Base.metadata.create_all(engine)
    with session_factory() as session:
        book = Book(year=2026)
        report = Report(
            book=book,
            academic_year="2026",
            activity_type="Curso",
            title="Informe de relaciones",
            executing_cems="CEMS",
            venue="Sede",
            execution_level="Nacional",
            teaching_hours=10,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 2),
            student_credits=2,
            ruling="Dictamen",
        )
        person = ReportPerson(
            report=report,
            person_type="PROFESSOR",
            sequence_number=1,
            full_name="Profesor de prueba",
            identity_card="ID-REL-1",
        )
        volume = Volume(book=book, volume_number=1)
        folio = Folio(volume=volume, folio_number=1)
        slot = FolioSlot(folio=folio, slot_number=1)

        session.add_all([report, person, slot])
        session.flush()

        # Establezco las claves explícitamente; la persona se consulta por relación.
        entry = FolioEntry(
            report_id=report.id,
            report_person_id=person.id,
            folio_slot_id=slot.id,
        )
        session.add(entry)
        session.flush()
        entry_id = entry.id
        person_id = person.id
        report_id = report.id
        session.expire_all()

        stored_entry = session.get(FolioEntry, entry_id)
        stored_person = session.get(ReportPerson, person_id)
        stored_report = session.get(Report, report_id)

        assert stored_entry.person.id == person_id
        assert stored_entry.report.id == report_id
        assert stored_person.folio_entry.id == entry_id
        assert stored_report.entries[0].id == entry_id


def test_user_model_includes_optional_recovery_code_hash():
    """Compruebo que el usuario almacene solo el hash opcional de recuperación."""
    recovery_column = User.__table__.columns["recovery_code_hash"]

    assert recovery_column.nullable is True
    assert recovery_column.type.length == 255
