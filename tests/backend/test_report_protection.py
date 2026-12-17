"""Compruebo que los informes registrados conserven sus datos y asignaciones."""

from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from backend.migrations.runner import apply_migrations
from backend.src.models import (
    Base,
    Book,
    Folio,
    FolioEntry,
    FolioSlot,
    Report,
    ReportPerson,
    Volume,
)


@pytest.fixture
def prepared_session(engine, session_factory):
    """Preparo una base temporal aplicando todas las migraciones vigentes."""
    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        yield session


def create_registered_report(session):
    """Creo un informe registrado con una persona y una posición física asignada."""
    book = Book(year=2026)
    session.add(book)
    session.flush()

    report = Report(
        book=book,
        academic_year="2026",
        activity_type="Curso",
        title="Informe registrado",
        executing_cems="CEMS de prueba",
        venue="Sede de prueba",
        execution_level="Nacional",
        teaching_hours=Decimal("20"),
        start_date=date(2026, 1, 10),
        end_date=date(2026, 1, 12),
        student_credits=Decimal("2"),
        participants_count=1,
        ruling="Dictamen de prueba",
    )
    session.add(report)
    session.flush()

    professor = ReportPerson(
        report_id=report.id,
        person_type="PROFESSOR",
        sequence_number=1,
        full_name="Profesor de prueba",
        identity_card="PROF-001",
        teaching_hours=Decimal("10"),
        credits_awarded=Decimal("2"),
    )
    student = ReportPerson(
        report_id=report.id,
        person_type="STUDENT",
        sequence_number=2,
        full_name="Cursista de prueba",
        identity_card="STUD-001",
        origin="Centro de procedencia",
        grade="Aprobado",
        specialty="Especialidad de prueba",
    )
    session.add_all([professor, student])
    session.flush()

    # Construyo un tomo mínimo para comprobar las protecciones sin crear 5000 posiciones.
    volume = Volume(book_id=book.id, volume_number=1)
    session.add(volume)
    session.flush()
    folio = Folio(volume_id=volume.id, folio_number=1)
    session.add(folio)
    session.flush()
    slot = FolioSlot(folio_id=folio.id, slot_number=1)
    session.add(slot)
    session.flush()

    # La asignación existe antes de marcar el informe como registrado.
    session.add(
        FolioEntry(
            report_id=report.id,
            report_person_id=professor.id,
            folio_slot_id=slot.id,
        )
    )
    # Primero guardo la asignación mientras el informe sigue en borrador.
    session.commit()

    # Después cambio el estado; desde este momento actúan las protecciones.
    report.status = "REGISTERED"
    report.registered_at = datetime(2026, 1, 12, 12, 0)
    session.commit()

    return {
        "book_id": book.id,
        "report_id": report.id,
        "professor_id": professor.id,
        "student_id": student.id,
        "volume_id": volume.id,
        "folio_id": folio.id,
        "slot_id": slot.id,
    }


def assert_sql_blocked(session, statement, parameters=None):
    """Compruebo que SQLite rechace una operación protegida por un trigger."""
    with pytest.raises(IntegrityError):
        session.execute(text(statement), parameters or {})
    # La sesión debe recuperarse después del error provocado intencionalmente.
    session.rollback()


def test_registered_report_cannot_be_deleted_or_change_protected_fields(prepared_session):
    """Bloqueo el borrado y los cambios de datos del informe, salvo el título."""
    ids = create_registered_report(prepared_session)

    assert_sql_blocked(
        prepared_session,
        "DELETE FROM reports WHERE id = :report_id",
        {"report_id": ids["report_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE reports SET venue = 'Otra sede' WHERE id = :report_id",
        {"report_id": ids["report_id"]},
    )
    # Recorro todos los campos de negocio que deben permanecer fijos.
    protected_report_updates = (
        "book_id = book_id + 1",
        "academic_year = '2027'",
        "activity_type = 'Diplomado'",
        "executing_cems = 'Otro CEMS'",
        "execution_level = 'Provincial'",
        "teaching_hours = 99",
        "start_date = '2026-02-01'",
        "end_date = '2026-02-02'",
        "student_credits = 9",
        "ruling = 'Otro dictamen'",
        "status = 'DRAFT'",
        "registered_at = NULL",
    )
    for assignment in protected_report_updates:
        assert_sql_blocked(
            prepared_session,
            f"UPDATE reports SET {assignment} WHERE id = :report_id",
            {"report_id": ids["report_id"]},
        )

    # El título es el único campo del informe que puede corregirse después del registro.
    prepared_session.execute(
        text("UPDATE reports SET title = 'Título corregido' WHERE id = :report_id"),
        {"report_id": ids["report_id"]},
    )
    prepared_session.commit()
    title = prepared_session.execute(
        text("SELECT title FROM reports WHERE id = :report_id"),
        {"report_id": ids["report_id"]},
    ).scalar_one()
    assert title == "Título corregido"


def test_registered_people_allow_personal_edits_but_not_structure_or_academic_changes(
    prepared_session,
):
    """Permito corregir datos personales, pero fijo integrantes, orden y datos académicos."""
    ids = create_registered_report(prepared_session)

    assert_sql_blocked(
        prepared_session,
        "INSERT INTO report_persons "
        "(report_id, person_type, sequence_number, full_name, identity_card) "
        "VALUES (:report_id, 'STUDENT', 3, 'Nueva persona', 'NEW-003')",
        {"report_id": ids["report_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "DELETE FROM report_persons WHERE id = :person_id",
        {"person_id": ids["student_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE report_persons SET sequence_number = 3 WHERE id = :person_id",
        {"person_id": ids["student_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE report_persons SET grade = 'Suspenso' WHERE id = :person_id",
        {"person_id": ids["student_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE report_persons SET person_type = 'PROFESSOR' WHERE id = :person_id",
        {"person_id": ids["student_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE report_persons SET teaching_hours = 5 WHERE id = :person_id",
        {"person_id": ids["professor_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE report_persons SET credits_awarded = 5 WHERE id = :person_id",
        {"person_id": ids["professor_id"]},
    )

    # Nombre, carné, procedencia y especialidad son datos personales corregibles.
    prepared_session.execute(
        text(
            "UPDATE report_persons SET full_name = 'Nombre corregido', "
            "identity_card = 'STUD-002', origin = 'Nueva procedencia', "
            "specialty = 'Nueva especialidad' WHERE id = :person_id"
        ),
        {"person_id": ids["student_id"]},
    )
    prepared_session.execute(
        text(
            "UPDATE report_persons SET full_name = 'Profesor corregido', "
            "identity_card = 'PROF-002' WHERE id = :person_id"
        ),
        {"person_id": ids["professor_id"]},
    )
    prepared_session.commit()


def test_registered_assignments_and_used_physical_structure_are_protected(
    prepared_session,
):
    """Impido alterar asignaciones, libros, tomos, folios y posiciones ya utilizados."""
    ids = create_registered_report(prepared_session)

    assert_sql_blocked(
        prepared_session,
        "DELETE FROM folio_entries WHERE report_id = :report_id",
        {"report_id": ids["report_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "INSERT INTO folio_entries (report_id, report_person_id, folio_slot_id) "
        "VALUES (:report_id, :person_id, :slot_id)",
        {
            "report_id": ids["report_id"],
            "person_id": ids["student_id"],
            "slot_id": ids["slot_id"],
        },
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE folio_entries SET folio_slot_id = :slot_id "
        "WHERE report_id = :report_id",
        {"slot_id": ids["slot_id"], "report_id": ids["report_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE books SET year = 2027 WHERE id = :book_id",
        {"book_id": ids["book_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE volumes SET volume_number = 2 WHERE id = :volume_id",
        {"volume_id": ids["volume_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "DELETE FROM volumes WHERE id = :volume_id",
        {"volume_id": ids["volume_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE folios SET folio_number = 2 WHERE id = :folio_id",
        {"folio_id": ids["folio_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "INSERT INTO folios (volume_id, folio_number) VALUES (:volume_id, 2)",
        {"volume_id": ids["volume_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "DELETE FROM folios WHERE id = :folio_id",
        {"folio_id": ids["folio_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "UPDATE folio_slots SET slot_number = 2 WHERE id = :slot_id",
        {"slot_id": ids["slot_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "DELETE FROM folio_slots WHERE id = :slot_id",
        {"slot_id": ids["slot_id"]},
    )
    assert_sql_blocked(
        prepared_session,
        "INSERT INTO folio_slots (folio_id, slot_number) VALUES (:folio_id, 2)",
        {"folio_id": ids["folio_id"]},
    )


def test_draft_report_remains_editable(prepared_session):
    """Compruebo que las protecciones no limiten los informes que siguen en borrador."""
    book = Book(year=2026)
    prepared_session.add(book)
    prepared_session.flush()
    report = Report(
        book=book,
        academic_year="2026",
        activity_type="Curso",
        title="Borrador",
        executing_cems="CEMS",
        venue="Sede",
        execution_level="Nacional",
        teaching_hours=Decimal("10"),
        start_date=date(2026, 2, 1),
        end_date=date(2026, 2, 2),
        student_credits=Decimal("1"),
        ruling="Pendiente",
    )
    prepared_session.add(report)
    prepared_session.flush()
    person = ReportPerson(
        report_id=report.id,
        person_type="PROFESSOR",
        sequence_number=1,
        full_name="Profesor borrador",
        identity_card="DRAFT-001",
        teaching_hours=Decimal("10"),
        credits_awarded=Decimal("1"),
    )
    prepared_session.add(person)
    prepared_session.commit()

    # En DRAFT siguen permitidas las operaciones que se bloquean al registrar.
    prepared_session.execute(
        text("UPDATE reports SET venue = 'Sede modificada' WHERE id = :report_id"),
        {"report_id": report.id},
    )
    prepared_session.execute(
        text("UPDATE report_persons SET sequence_number = 2 WHERE id = :person_id"),
        {"person_id": person.id},
    )
    prepared_session.execute(
        text("DELETE FROM report_persons WHERE id = :person_id"),
        {"person_id": person.id},
    )
    prepared_session.commit()
