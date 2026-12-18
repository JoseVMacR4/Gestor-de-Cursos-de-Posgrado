"""Compruebo el registro transaccional y la asignación física de informes."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from backend.migrations.runner import apply_migrations
from backend.src.models import (
    Base,
    Book,
    Folio,
    FolioEntry,
    FolioSlot,
    Report,
    ReportApproval,
    ReportPerson,
    Volume,
)
from backend.src.services.physical_registry import get_physical_registry
from backend.src.services.report_service import register_report
from backend.src.services.volume_service import create_volume


@pytest.fixture
def prepared_session(engine, session_factory):
    """Preparo una base temporal mediante las migraciones reales del proyecto."""
    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        yield session


def create_book(session):
    """Creo el libro anual que utilizarán los informes de cada prueba."""
    book = Book(year=2026)
    session.add(book)
    session.commit()
    return book


def create_report(session, book, professor_count=1, student_count=0):
    """Creo un borrador completo con profesores antes que cursistas."""
    report = Report(
        book=book,
        academic_year="2026-2027",
        activity_type="Curso",
        title="Informe de prueba",
        executing_cems="CEMS de prueba",
        venue="Sede de prueba",
        execution_level="Nacional",
        teaching_hours=Decimal("20"),
        start_date=date(2026, 1, 10),
        end_date=date(2026, 1, 12),
        student_credits=Decimal("2"),
        participants_count=student_count,
        ruling="Dictamen de prueba",
    )
    session.add(report)
    session.flush()
    session.add(ReportApproval(report_id=report.id, vice_director_name="Vice Director de prueba"))

    # Mantengo los profesores primero y el primer profesor como principal.
    for index in range(professor_count):
        session.add(
            ReportPerson(
                report_id=report.id,
                person_type="PROFESSOR",
                sequence_number=index + 1,
                full_name=f"Profesor {index + 1}",
                identity_card=f"{index + 1:011d}",
                teaching_hours=Decimal("10"),
                credits_awarded=Decimal("2"),
            )
        )

    # Agrego los cursistas después de todos los profesores.
    for index in range(student_count):
        session.add(
            ReportPerson(
                report_id=report.id,
                person_type="STUDENT",
                sequence_number=professor_count + index + 1,
                full_name=f"Cursista {index + 1}",
                identity_card=f"{index + 1000:011d}",
                origin="Centro de procedencia",
                grade="5",
                specialty="Especialidad de prueba",
            )
        )

    session.commit()
    return report


def get_assignments(session, report_id):
    """Recupero correlativos, tomos, folios y posiciones de un informe."""
    return session.execute(
        select(
            ReportPerson.sequence_number,
            Volume.volume_number,
            Folio.folio_number,
            FolioSlot.slot_number,
        )
        .join(FolioEntry, FolioEntry.report_person_id == ReportPerson.id)
        .join(FolioSlot, FolioSlot.id == FolioEntry.folio_slot_id)
        .join(Folio, Folio.id == FolioSlot.folio_id)
        .join(Volume, Volume.id == Folio.volume_id)
        .where(ReportPerson.report_id == report_id)
        .order_by(ReportPerson.sequence_number)
    ).all()


@pytest.mark.parametrize("person_count", [1, 25, 26, 48])
def test_register_report_assigns_consecutive_physical_positions(
    prepared_session,
    person_count,
):
    """Compruebo la distribución física para informes de distintos tamaños."""
    book = create_book(prepared_session)
    create_volume(prepared_session, book.id, 1)
    report = create_report(
        prepared_session,
        book,
        professor_count=1,
        student_count=person_count - 1,
    )

    register_report(prepared_session, report.id)
    assignments = get_assignments(prepared_session, report.id)

    assert len(assignments) == person_count
    assert [row[0] for row in assignments] == list(range(1, person_count + 1))
    assert all(row[1] == 1 for row in assignments)

    for index, row in enumerate(assignments):
        assert row[2] == index // 25 + 1
        assert row[3] == index % 25 + 1

    stored_report = prepared_session.get(Report, report.id)
    assert stored_report.status == "REGISTERED"
    assert stored_report.registered_at is not None


def test_consecutive_reports_do_not_reuse_the_previous_folio_remainder(
    prepared_session,
):
    """Compruebo que el siguiente informe comience en el folio siguiente."""
    book = create_book(prepared_session)
    create_volume(prepared_session, book.id, 1)
    first = create_report(prepared_session, book, student_count=47)
    second = create_report(prepared_session, book, student_count=9)

    register_report(prepared_session, first.id)
    register_report(prepared_session, second.id)

    first_assignments = get_assignments(prepared_session, first.id)
    second_assignments = get_assignments(prepared_session, second.id)

    assert (first_assignments[-1][2], first_assignments[-1][3]) == (2, 23)
    assert (second_assignments[0][2], second_assignments[0][3]) == (3, 1)
    assert second_assignments[0][0] == 1

    # El remanente del folio 1 vuelta queda cerrado y no vuelve a aparecer libre.
    closed_remainder = prepared_session.scalars(
        select(FolioSlot)
        .join(Folio, Folio.id == FolioSlot.folio_id)
        .where(
            Folio.folio_number == 2,
            FolioSlot.slot_number.in_([24, 25]),
        )
        .order_by(FolioSlot.slot_number)
    ).all()
    assert len(closed_remainder) == 2
    assert all(slot.is_closed for slot in closed_remainder)


def test_registration_closes_unused_positions_and_exposes_them_as_unavailable(
    prepared_session,
):
    """Las posiciones posteriores al último registro se cierran y no se reutilizan."""
    book = create_book(prepared_session)
    volume = create_volume(prepared_session, book.id, 1)
    report = create_report(prepared_session, book, student_count=2)

    register_report(prepared_session, report.id)

    first_side = prepared_session.scalars(
        select(FolioSlot)
        .join(Folio, Folio.id == FolioSlot.folio_id)
        .where(Folio.volume_id == volume.id, Folio.folio_number == 1)
        .order_by(FolioSlot.slot_number)
    ).all()
    assert [slot.is_closed for slot in first_side] == [False, False, False] + [True] * 22

    registry = get_physical_registry(prepared_session)
    displayed_positions = registry[0]["volumes"][0]["folios"][0]["positions"]
    assert [position["number"] for position in displayed_positions if position["closed"]] == list(range(4, 26))

    # El siguiente informe se asigna a la vuelta del folio 1, no al remanente cerrado.
    following = create_report(prepared_session, book, student_count=1)
    register_report(prepared_session, following.id)
    next_assignment = get_assignments(prepared_session, following.id)[0]
    assert next_assignment[2:] == (2, 1)


def test_migration_closes_historical_remainders(prepared_session, engine):
    """La migración reconstruye cierres para asignaciones físicas existentes."""
    book = create_book(prepared_session)
    volume = create_volume(prepared_session, book.id, 1)
    report = create_report(prepared_session, book)
    person = prepared_session.scalar(
        select(ReportPerson).where(ReportPerson.report_id == report.id)
    )
    folio = prepared_session.scalar(
        select(Folio).where(
            Folio.volume_id == volume.id,
            Folio.folio_number == 4,
        )
    )
    slot = prepared_session.scalar(
        select(FolioSlot).where(
            FolioSlot.folio_id == folio.id,
            FolioSlot.slot_number == 7,
        )
    )
    prepared_session.add(
        FolioEntry(
            report_id=report.id,
            report_person_id=person.id,
            folio_slot_id=slot.id,
        )
    )
    prepared_session.flush()
    report.status = "REGISTERED"
    prepared_session.commit()

    # Simulo una base histórica: todavía no tiene la columna ni la migración 8.
    with engine.connect() as connection:
        connection.exec_driver_sql("ALTER TABLE folio_slots DROP COLUMN is_closed")
        connection.exec_driver_sql("PRAGMA user_version = 7")
        connection.commit()

    apply_migrations(engine, Base.metadata)

    # Invalidó los objetos que la sesión conservaba en memoria antes de migrar.
    prepared_session.expire_all()
    with prepared_session.no_autoflush:
        migrated_slots = prepared_session.scalars(
            select(FolioSlot)
            .where(FolioSlot.folio_id == folio.id)
            .order_by(FolioSlot.slot_number)
        ).all()
    assert [item.is_closed for item in migrated_slots] == [False] * 7 + [True] * 18


def test_registration_creates_next_volume_when_previous_is_exhausted(
    prepared_session,
):
    """Compruebo que al terminar el tomo se cree automáticamente el siguiente."""
    book = create_book(prepared_session)
    first_volume = create_volume(prepared_session, book.id, 1)

    # Simulo un informe anterior que ocupó el último folio del primer tomo.
    last_folio = prepared_session.scalar(
        select(Folio).where(
            Folio.volume_id == first_volume.id,
            Folio.folio_number == 200,
        )
    )
    last_slot = prepared_session.scalar(
        select(FolioSlot).where(
            FolioSlot.folio_id == last_folio.id,
            FolioSlot.slot_number == 1,
        )
    )
    previous = create_report(prepared_session, book)
    previous_person = prepared_session.scalar(
        select(ReportPerson).where(ReportPerson.report_id == previous.id)
    )
    # Registro primero la asignación mientras el informe todavía es borrador.
    # Así preparo el historial físico respetando las mismas reglas del servicio.
    prepared_session.add(
        FolioEntry(
            report_id=previous.id,
            report_person_id=previous_person.id,
            folio_slot_id=last_slot.id,
        )
    )
    prepared_session.commit()

    # Marco el informe como registrado después de guardar su asignación física.
    previous.status = "REGISTERED"
    prepared_session.commit()

    next_report = create_report(prepared_session, book)
    register_report(prepared_session, next_report.id)

    assignment = get_assignments(prepared_session, next_report.id)[0]
    assert assignment[1:] == (2, 1, 1)

    volume_count = prepared_session.scalar(
        select(func.count()).select_from(Volume).where(Volume.book_id == book.id)
    )
    assert volume_count == 2


def test_registration_rejects_report_without_professors(prepared_session):
    """Impido registrar informes que no tengan al menos un profesor."""
    book = create_book(prepared_session)
    report = create_report(
        prepared_session,
        book,
        professor_count=0,
        student_count=1,
    )

    with pytest.raises(ValueError, match="al menos un profesor"):
        register_report(prepared_session, report.id)

    assert prepared_session.get(Report, report.id).status == "DRAFT"


def test_registration_rejects_professor_after_student(prepared_session):
    """Respeto el orden del borrador y rechazo profesores después de cursistas."""
    book = create_book(prepared_session)
    report = create_report(prepared_session, book, professor_count=1, student_count=1)
    persons = prepared_session.scalars(
        select(ReportPerson)
        .where(ReportPerson.report_id == report.id)
        .order_by(ReportPerson.sequence_number)
    ).all()
    persons[0].person_type = "STUDENT"
    persons[0].teaching_hours = None
    persons[0].credits_awarded = None
    persons[0].origin = "Procedencia"
    persons[0].grade = "Aprobado"
    persons[0].specialty = "Especialidad"
    persons[1].person_type = "PROFESSOR"
    persons[1].origin = None
    persons[1].grade = None
    persons[1].specialty = None
    persons[1].teaching_hours = Decimal("10")
    persons[1].credits_awarded = Decimal("2")
    prepared_session.commit()

    with pytest.raises(ValueError, match="primera persona"):
        register_report(prepared_session, report.id)

    assert prepared_session.get(Report, report.id).status == "DRAFT"


def test_registration_rejects_missing_student_data(prepared_session):
    """Exijo los datos académicos y personales necesarios para cada cursista."""
    book = create_book(prepared_session)
    report = create_report(prepared_session, book, student_count=1)
    student = prepared_session.scalar(
        select(ReportPerson).where(
            ReportPerson.report_id == report.id,
            ReportPerson.person_type == "STUDENT",
        )
    )
    student.specialty = None
    prepared_session.commit()

    with pytest.raises(ValueError, match="especialidad"):
        register_report(prepared_session, report.id)

    assert prepared_session.get(Report, report.id).status == "DRAFT"


def test_registration_compacts_correlatives_without_changing_person_order(
    prepared_session,
):
    """Convierto correlativos con huecos a una secuencia continua y conservo el orden."""
    book = create_book(prepared_session)
    create_volume(prepared_session, book.id, 1)
    report = create_report(prepared_session, book, student_count=2)
    persons = prepared_session.scalars(
        select(ReportPerson)
        .where(ReportPerson.report_id == report.id)
        .order_by(ReportPerson.sequence_number)
    ).all()

    # Muevo primero los correlativos a valores temporales para no violar
    # la restricción UNIQUE mientras preparo los huecos del borrador.
    for index, person in enumerate(persons, start=100):
        person.sequence_number = index
    prepared_session.flush()

    # Simulo un borrador donde se eliminaron personas y quedaron huecos.
    persons[0].sequence_number = 2
    persons[1].sequence_number = 7
    persons[2].sequence_number = 11
    prepared_session.commit()

    register_report(prepared_session, report.id)
    assignments = get_assignments(prepared_session, report.id)

    assert [row[0] for row in assignments] == [1, 2, 3]
    assert [
        prepared_session.get(ReportPerson, person.id).full_name
        for person in persons
    ] == ["Profesor 1", "Cursista 1", "Cursista 2"]


def test_registered_report_cannot_be_registered_twice(prepared_session):
    """Evito que el mismo informe reciba una segunda asignación física."""
    book = create_book(prepared_session)
    create_volume(prepared_session, book.id, 1)
    report = create_report(prepared_session, book)

    register_report(prepared_session, report.id)
    with pytest.raises(ValueError, match="DRAFT"):
        register_report(prepared_session, report.id)

    assert len(get_assignments(prepared_session, report.id)) == 1


def test_missing_report_is_rejected(prepared_session):
    """Informo claramente cuando se solicita registrar un informe inexistente."""
    with pytest.raises(ValueError, match="No existe el informe"):
        register_report(prepared_session, 99999)


def test_registered_participant_count_is_only_students(prepared_session):
    """Compruebo que los participantes se correspondan solo con cursistas."""
    book = create_book(prepared_session)
    create_volume(prepared_session, book.id, 1)
    report = create_report(
        prepared_session,
        book,
        professor_count=2,
        student_count=3,
    )

    register_report(prepared_session, report.id)
    student_count = prepared_session.scalar(
        select(func.count())
        .select_from(ReportPerson)
        .where(
            ReportPerson.report_id == report.id,
            ReportPerson.person_type == "STUDENT",
        )
    )

    assert student_count == 3
    assert len(get_assignments(prepared_session, report.id)) == 5


def test_registration_recalculates_credits_from_report_and_professor_hours(prepared_session):
    """Recalculo los créditos con las horas al registrar el informe."""
    book = create_book(prepared_session)
    report = create_report(prepared_session, book)
    professor = prepared_session.scalar(
        select(ReportPerson).where(
            ReportPerson.report_id == report.id,
            ReportPerson.person_type == "PROFESSOR",
        )
    )
    report.teaching_hours = Decimal("59")
    professor.teaching_hours = Decimal("29")
    prepared_session.commit()

    register_report(prepared_session, report.id)

    prepared_session.refresh(report)
    prepared_session.refresh(professor)
    assert report.student_credits == Decimal("1")
    assert professor.credits_awarded == Decimal("2")


def test_registration_rejects_student_grade_outside_three_to_five(prepared_session):
    """No permito registrar notas distintas de 3, 4 o 5."""
    book = create_book(prepared_session)
    report = create_report(prepared_session, book, student_count=1)
    student = prepared_session.scalar(
        select(ReportPerson).where(
            ReportPerson.report_id == report.id,
            ReportPerson.person_type == "STUDENT",
        )
    )
    student.grade = "2"
    prepared_session.commit()

    with pytest.raises(ValueError, match="3, 4 o 5"):
        register_report(prepared_session, report.id)

    assert prepared_session.get(Report, report.id).status == "DRAFT"
