"""Compruebo la creación automática de tomos, folios y posiciones físicas."""

import pytest
from sqlalchemy import func, select

from backend.migrations.runner import apply_migrations
from backend.src.models import Base, Book, Folio, FolioSlot, Volume
from backend.src.services.volume_service import create_volume


@pytest.fixture
def prepared_session(engine, session_factory):
    """Preparo una base temporal con las migraciones reales del proyecto."""
    # Creo el esquema mediante las migraciones que utilizará la aplicación.
    apply_migrations(engine, Base.metadata)

    # Entrego una sesión aislada para cada prueba.
    with session_factory() as session:
        yield session


def create_test_book(session):
    """Creo un libro de prueba para utilizarlo en los casos de este módulo."""
    # Cada libro representa un año y su año debe ser único.
    book = Book(year=2026)
    session.add(book)
    session.commit()
    return book


def test_create_volume_generates_200_folios_and_5000_slots(prepared_session):
    """Compruebo que un tomo nuevo tenga toda su estructura física."""
    # Preparo el libro al que pertenecerá el tomo.
    book = create_test_book(prepared_session)

    # Ejecuto el servicio que genera el tomo y sus posiciones.
    volume = create_volume(prepared_session, book.id, 1)

    # Cuento los folios que se guardaron para este tomo.
    folio_count = prepared_session.scalar(
        select(func.count())
        .select_from(Folio)
        .where(Folio.volume_id == volume.id)
    )

    # Cuento todas las posiciones físicas de sus folios.
    slot_count = prepared_session.scalar(
        select(func.count())
        .select_from(FolioSlot)
        .join(Folio, FolioSlot.folio_id == Folio.id)
        .where(Folio.volume_id == volume.id)
    )

    assert volume.volume_number == 1
    assert folio_count == 200
    assert slot_count == 5000


def test_create_volume_uses_consecutive_folio_and_slot_numbers(prepared_session):
    """Compruebo que los folios y posiciones tengan numeración consecutiva."""
    # Creo el libro y su primer tomo.
    book = create_test_book(prepared_session)
    volume = create_volume(prepared_session, book.id, 1)

    # Recupero los folios ordenados por su número físico.
    folios = prepared_session.scalars(
        select(Folio)
        .where(Folio.volume_id == volume.id)
        .order_by(Folio.folio_number)
    ).all()

    assert [folio.folio_number for folio in folios] == list(range(1, 201))

    # Compruebo la numeración de las posiciones del primer y último folio.
    for folio in (folios[0], folios[-1]):
        slot_numbers = prepared_session.scalars(
            select(FolioSlot.slot_number)
            .where(FolioSlot.folio_id == folio.id)
            .order_by(FolioSlot.slot_number)
        ).all()

        assert slot_numbers == list(range(1, 26))


def test_create_volume_rejects_duplicate_number(prepared_session):
    """Impido que un libro tenga dos tomos con el mismo número."""
    # Creo un libro y su primer tomo.
    book = create_test_book(prepared_session)
    create_volume(prepared_session, book.id, 1)

    # El mismo número no puede repetirse dentro de ese libro.
    with pytest.raises(ValueError, match="Ya existe un tomo"):
        create_volume(prepared_session, book.id, 1)

    # Compruebo que siga existiendo un único tomo.
    volume_count = prepared_session.scalar(
        select(func.count())
        .select_from(Volume)
        .where(Volume.book_id == book.id)
    )
    assert volume_count == 1


def test_create_volume_rejects_nonexistent_book(prepared_session):
    """No permito crear tomos si el libro indicado no existe."""
    with pytest.raises(ValueError, match="No existe el libro"):
        create_volume(prepared_session, 99999, 1)


def test_create_volume_rejects_nonpositive_number(prepared_session):
    """No permito números de tomo iguales o inferiores a cero."""
    # Preparo un libro válido para aislar la validación del número.
    book = create_test_book(prepared_session)

    with pytest.raises(ValueError, match="mayor que cero"):
        create_volume(prepared_session, book.id, 0)
