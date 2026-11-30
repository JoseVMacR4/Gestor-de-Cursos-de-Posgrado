"""Gestiono la creación de tomos y su estructura física completa."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.models.book import Book
from backend.src.models.folio import Folio
from backend.src.models.folio_slot import FolioSlot
from backend.src.models.volume import Volume


# Defino aquí las cantidades físicas establecidas para cada tomo.
FOLIOS_PER_VOLUME = 200
SLOTS_PER_FOLIO = 25


def create_volume(
    session: Session,
    book_id: int,
    volume_number: int,
) -> Volume:
    """Creo un tomo con sus 200 folios y las 25 posiciones de cada folio.

    Toda la operación se realiza dentro de una única transacción para
    evitar que la base de datos conserve un tomo incompleto si ocurre
    algún error durante la generación de su estructura física.
    """
    with session.begin():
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
            raise ValueError(
                "Ya existe un tomo con ese número dentro del libro."
            )

        # Creo primero el tomo para obtener su identificador en la base de datos.
        volume = Volume(
            book_id=book_id,
            volume_number=volume_number,
        )
        session.add(volume)
        session.flush()

        # Genero los 200 folios que componen físicamente el tomo.
        for folio_number in range(1, FOLIOS_PER_VOLUME + 1):
            folio = Folio(folio_number=folio_number)

            # Relaciono el folio con el tomo recién creado.
            volume.folios.append(folio)

            # Preparo las 25 posiciones físicas de este folio.
            folio.slots.extend(
                FolioSlot(slot_number=slot_number)
                for slot_number in range(1, SLOTS_PER_FOLIO + 1)
            )

        # Fuerzo el envío de los registros para detectar errores dentro
        # de esta misma transacción, antes de devolver el tomo creado.
        session.flush()

    # Devuelvo el tomo con su estructura física ya guardada.
    return volume
