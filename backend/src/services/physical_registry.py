"""Inicializo y consulto el registro físico anual."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.src.models import (
    Book,
    Folio,
    FolioEntry,
    FolioSlot,
    Report,
    ReportPerson,
    Volume,
)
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
                                    "id": slot.id,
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


def get_physical_position_detail(
    session: Session,
    position_id: int,
) -> dict | None:
    """Devuelvo el detalle permitido de una posición física, sin datos sensibles."""
    position = session.scalar(
        select(FolioSlot)
        .options(
            selectinload(FolioSlot.folio)
            .selectinload(Folio.volume)
            .selectinload(Volume.book),
            selectinload(FolioSlot.entry).selectinload(FolioEntry.person),
            selectinload(FolioSlot.entry).selectinload(FolioEntry.report),
        )
        .where(FolioSlot.id == position_id)
    )

    if position is None:
        return None

    detail = {
        "id": position.id,
        "occupied": position.entry is not None,
    }

    # Una posición libre no tiene información personal ni datos de informe.
    if position.entry is None:
        return detail

    entry = position.entry
    person: ReportPerson = entry.person
    report: Report = entry.report
    folio = position.folio
    volume = folio.volume
    book = volume.book

    # Construyo una lista permitida de campos; nunca serializo los modelos.
    detail.update(
        {
            "person": {
                "full_name": person.full_name,
                "type": person.person_type,
                "sequence_number": person.sequence_number,
            },
            "report": {
                "title": report.title,
                "academic_year": report.academic_year,
            },
            "location": {
                "book_year": book.year,
                "volume_number": volume.volume_number,
                "folio_number": folio.folio_number,
                "position_number": position.slot_number,
            },
        }
    )
    return detail
