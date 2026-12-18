"""Añado el estado de cierre de las posiciones físicas no reutilizables."""

from sqlalchemy import Connection


def upgrade(connection: Connection, metadata) -> None:
    """Marco como cerradas las posiciones sobrantes de folios ya utilizados."""
    # La comprobación permite aplicar la migración tanto a bases anteriores
    # como a esquemas de prueba creados directamente desde la metadata actual.
    columns = {
        row[1]
        for row in connection.exec_driver_sql("PRAGMA table_info(folio_slots)")
    }
    if "is_closed" not in columns:
        connection.exec_driver_sql(
            "ALTER TABLE folio_slots "
            "ADD COLUMN is_closed BOOLEAN NOT NULL DEFAULT 0"
        )

    # Reconstruyo el cierre histórico: después de la última posición asignada
    # de cada lado físico, todas las posiciones restantes quedan no disponibles.
    connection.exec_driver_sql(
        """
        UPDATE folio_slots
        SET is_closed = 1
        WHERE EXISTS (
            SELECT 1
            FROM folio_entries AS entry
            JOIN folio_slots AS assigned_slot
              ON assigned_slot.id = entry.folio_slot_id
            WHERE assigned_slot.folio_id = folio_slots.folio_id
        )
        AND slot_number > (
            SELECT MAX(assigned_slot.slot_number)
            FROM folio_entries AS entry
            JOIN folio_slots AS assigned_slot
              ON assigned_slot.id = entry.folio_slot_id
            WHERE assigned_slot.folio_id = folio_slots.folio_id
        )
        """
    )
