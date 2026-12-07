"""Inicializo y consulto el registro físico anual."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.src.models import Book, Folio, FolioSlot, Volume
from backend.src.services.volume_service import create_volume_in_transaction


def ensure_current_book(session: Session, year: int | None = None) -> Book:
    """Garantizo que exista el libro del año y su primer tomo completo."""
    current_year = year if year is not None else date.today().year

    # Inicio una transacción para que libro y tomo se creen como una unidad.
    with session.begin():
        book = session.scalar(select(Book).where(Book.year == current_year))

        # Creo el libro anual solo si todavía no existe.
        if book is None:
            book = Book(year=current_year)
            session.add(book)
            session.flush()

        # Si el libro no tiene tomos, genero el primero con su estructura física.
        first_volume = session.scalar(
            select(Volume).where(
                Volume.book_id == book.id,
                Volume.volume_number == 1,
            )
        )
        if first_volume is None:
            create_volume_in_transaction(session, book.id, 1)

    return book


def get_physical_registry(session: Session) -> list[dict]:
    """Devuelvo el registro físico en modo consulta, sin datos modificables."""
    books = session.scalars(
        select(Book)
        .options(
            selectinload(Book.volumes)
            .selectinload(Volume.folios)
            .selectinload(Folio.slots).selectinload(FolioSlot.entry)
        )
        .order_by(Book.year)
    ).all()

    # Formo una respuesta explícita que no expone operaciones de escritura.
    return [
        {
            "id": book.id,
            "year": book.year,
            "volumes": [
                {
                    "id": volume.id,
                    "number": volume.volume_number,
                    "folios": [
                        {
                            "number": folio.folio_number,
                            "positions": [
                                {
                                    "number": slot.slot_number,
                                    "occupied": slot.entry is not None,
                                }
                                for slot in sorted(
                                    folio.slots,
                                    key=lambda item: item.slot_number,
                                )
                            ],
                        }
                        for folio in sorted(
                            volume.folios,
                            key=lambda item: item.folio_number,
                        )
                    ],
                }
                for volume in sorted(
                    book.volumes,
                    key=lambda item: item.volume_number,
                )
            ],
        }
        for book in books
    ]
