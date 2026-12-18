"""Compruebo la inicialización anual y la consulta del registro físico."""

from decimal import Decimal

from sqlalchemy import func, select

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
from backend.src.services.physical_registry import (
    ensure_current_book,
    get_physical_position_detail,
    get_physical_registry,
)


def test_initialization_is_idempotent_and_builds_complete_first_volume(engine, session_factory):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        first = ensure_current_book(session, 2026)
        second = ensure_current_book(session, 2026)

        assert first.id == second.id
        assert session.scalar(select(func.count()).select_from(Book)) == 1
        assert session.scalar(select(func.count()).select_from(Volume)) == 1
        assert session.scalar(select(func.count()).select_from(Folio)) == 200
        assert session.scalar(select(func.count()).select_from(FolioSlot)) == 5000


def test_new_year_creates_a_separate_book_with_first_volume(engine, session_factory):
    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        ensure_current_book(session, 2026)
        next_year = ensure_current_book(session, 2027)

        assert next_year.year == 2027
        assert session.scalar(select(func.count()).select_from(Book)) == 2
        assert session.scalar(select(func.count()).select_from(Volume)) == 2


def test_read_only_registry_returns_one_hundred_folios_with_two_sides(engine, session_factory):
    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        ensure_current_book(session, 2026)
        registry = get_physical_registry(session)

    folios = registry[0]["volumes"][0]["folios"]
    assert registry[0]["year"] == 2026
    assert len(folios) == 200
    assert [folio["label"] for folio in folios[:4]] == [
        "Folio 1",
        "Folio 1 vuelta",
        "Folio 2",
        "Folio 2 vuelta",
    ]
    assert [folio["number"] for folio in folios[:4]] == [1, 1, 2, 2]
    assert len(folios[0]["positions"]) == 25
    assert [item["number"] for item in folios[0]["positions"]] == list(range(1, 26))
    assert [item["number"] for item in folios[1]["positions"]] == list(range(26, 51))
    assert all(item["closed"] is False for folio in folios[:2] for item in folio["positions"])
    first_position = folios[0]["positions"][0]
    assert first_position["occupied"] is False
    assert first_position["id"] > 0


def test_position_detail_returns_only_occupied_person_and_report_fields(
    engine, session_factory
):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        book = ensure_current_book(session, 2026)
        volume = session.scalar(select(Volume).where(Volume.book_id == book.id))
        folio = session.scalar(
            select(Folio).where(
                Folio.volume_id == volume.id,
                Folio.folio_number == 1,
            )
        )
        position = session.scalar(
            select(FolioSlot).where(FolioSlot.folio_id == folio.id)
        )
        report = Report(
            book_id=book.id,
            academic_year="2026",
            title="Actividad de prueba",
        )
        session.add(report)
        session.flush()
        person = ReportPerson(
            report_id=report.id,
            person_type="PROFESSOR",
            sequence_number=1,
            full_name="Nombre de prueba",
            identity_card="IDENTIDAD-PRIVADA",
            teaching_hours=Decimal("10"),
            credits_awarded=Decimal("2"),
        )
        session.add(person)
        session.flush()
        session.add(
            FolioEntry(
                report_id=report.id,
                report_person_id=person.id,
                folio_slot_id=position.id,
            )
        )
        session.commit()

        detail = get_physical_position_detail(session, position.id)

    assert detail == {
        "id": position.id,
        "occupied": True,
        "closed": False,
        "person": {
            "full_name": "Nombre de prueba",
            "type": "PROFESSOR",
            "sequence_number": 1,
        },
        "report": {
            "title": "Actividad de prueba",
            "academic_year": "2026",
        },
        "location": {
            "book_year": 2026,
            "volume_number": 1,
            "folio_number": 1,
            "folio_side": "FOLIO",
            "position_number": 1,
        },
    }
    assert "identity_card" not in str(detail)
    assert "IDENTIDAD-PRIVADA" not in str(detail)


def test_vuelta_position_uses_numbers_twenty_six_to_fifty(engine, session_factory):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        book = ensure_current_book(session, 2026)
        volume = session.scalar(select(Volume).where(Volume.book_id == book.id))
        vuelta = session.scalar(
            select(Folio).where(
                Folio.volume_id == volume.id,
                Folio.folio_number == 2,
            )
        )
        position = session.scalar(
            select(FolioSlot).where(
                FolioSlot.folio_id == vuelta.id,
                FolioSlot.slot_number == 1,
            )
        )
        report = Report(book_id=book.id, academic_year="2026", title="Actividad de prueba")
        session.add(report)
        session.flush()
        person = ReportPerson(
            report_id=report.id,
            person_type="PROFESSOR",
            sequence_number=1,
            full_name="Nombre de prueba",
            identity_card="IDENTIDAD-PRIVADA",
            teaching_hours=Decimal("10"),
            credits_awarded=Decimal("2"),
        )
        session.add(person)
        session.flush()
        session.add(
            FolioEntry(
                report_id=report.id,
                report_person_id=person.id,
                folio_slot_id=position.id,
            )
        )
        session.commit()

        detail = get_physical_position_detail(session, position.id)

    assert detail["location"] == {
        "book_year": 2026,
        "volume_number": 1,
        "folio_number": 1,
        "folio_side": "VUELTA",
        "position_number": 26,
    }


def test_closed_position_detail_contains_no_personal_or_report_data(
    engine, session_factory
):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        book = ensure_current_book(session, 2026)
        volume = session.scalar(select(Volume).where(Volume.book_id == book.id))
        folio = session.scalar(
            select(Folio).where(
                Folio.volume_id == volume.id,
                Folio.folio_number == 1,
            )
        )
        position = session.scalar(
            select(FolioSlot).where(
                FolioSlot.folio_id == folio.id,
                FolioSlot.slot_number == 25,
            )
        )
        position.is_closed = True
        session.commit()
        detail = get_physical_position_detail(session, position.id)

    assert detail == {"id": position.id, "occupied": False, "closed": True}


def test_free_position_detail_contains_no_personal_or_report_data(
    engine, session_factory
):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        book = ensure_current_book(session, 2026)
        volume = session.scalar(select(Volume).where(Volume.book_id == book.id))
        folio = session.scalar(select(Folio).where(Folio.volume_id == volume.id))
        position = session.scalar(
            select(FolioSlot).where(FolioSlot.folio_id == folio.id)
        )
        detail = get_physical_position_detail(session, position.id)

    assert detail == {"id": position.id, "occupied": False, "closed": False}


def test_unknown_position_returns_none(engine, session_factory):
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        assert get_physical_position_detail(session, 999999) is None
