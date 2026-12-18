"""Gestiono la creación de tomos y su estructura física completa."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.models.book import Book
from backend.src.models.folio import Folio
from backend.src.models.folio_slot import FolioSlot
from backend.src.models.volume import Volume


# Defino aquí las cantidades físicas establecidas para cada tomo: 100 folios con dos lados.
FOLIOS_PER_VOLUME = 200
SLOTS_PER_FOLIO = 25


def create_volume_in_transaction(
    session: Session,
    book_id: int,
    volume_number: int,
) -> Volume:
    """Creo un tomo dentro de la transacción que ya controla el servicio llamador.

    Esta función no abre ni confirma una transacción propia. Así puedo crear
    tomos automáticamente durante el registro de un informe y garantizar que
    toda la asignación física se confirme o se revierta como una sola operación.
    """
    # Compruebo que el libro al que pertenecerá el tomo exista.
    book = session.get(Book, book_id)
    if book is None:
        raise ValueError("No existe el libro indicado.")

    # Evito números de tomo inválidos antes de intentar guardarlos.
    if volume_number <= 0:
        raise ValueError("El número del tomo debe ser mayor que cero.")

    # Compruebo si el libro ya tiene un tomo con ese número.
    existing_volume = session.scalar(
        select(Volume).where(
            Volume.book_id == book_id,
            Volume.volume_number == volume_number,
        )
    )
    if existing_volume is not None:
        raise ValueError("Ya existe un tomo con ese número dentro del libro.")

    # Creo primero el tomo para obtener su identificador en la base de datos.
    volume = Volume(book_id=book_id, volume_number=volume_number)
    session.add(volume)
    session.flush()

    # Genero los 200 lados físicos (anverso y vuelta de 100 folios) del tomo.
    for folio_number in range(1, FOLIOS_PER_VOLUME + 1):
        folio = Folio(folio_number=folio_number)

        # Relaciono el folio con el tomo recién creado.
        volume.folios.append(folio)

        # Preparo las 25 posiciones físicas de este folio.
        folio.slots.extend(
            FolioSlot(slot_number=slot_number)
            for slot_number in range(1, SLOTS_PER_FOLIO + 1)
        )

    # Fuerzo el envío de los registros dentro de la transacción existente.
    session.flush()
    return volume


def create_volume(
    session: Session,
    book_id: int,
    volume_number: int,
) -> Volume:
    """Creo un tomo completo mediante una transacción independiente."""
    # Mantengo la interfaz original para que otros servicios puedan crear
    # tomos de forma autónoma sin tener que administrar la transacción.
    with session.begin():
        volume = create_volume_in_transaction(
            session,
            book_id,
            volume_number,
        )

    # Devuelvo el tomo con su estructura física ya guardada.
    return volume
