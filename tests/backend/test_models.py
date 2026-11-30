"""Compruebo que el modelo SQLAlchemy registra las nueve tablas y sus reglas."""

from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from backend.src.models import (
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


def test_metadata_contains_all_nine_tables():
    """Verifico que la importación del paquete registra todas las entidades."""
    assert set(Base.metadata.tables) == {
        "users",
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
