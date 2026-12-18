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

    # Suspendo solo el trigger que protege los lados ya utilizados mientras
    # reconstruyo el cierre histórico; lo restauro antes de terminar la migración.
    connection.exec_driver_sql("DROP TRIGGER IF EXISTS protect_used_slot_update")

    # Después de la última posición asignada de cada lado, los espacios restantes
    # quedan no disponibles. La migración no cambia las asignaciones existentes.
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
        AND folio_slots.slot_number > (
            SELECT MAX(assigned_slot.slot_number)
            FROM folio_entries AS entry
            JOIN folio_slots AS assigned_slot
              ON assigned_slot.id = entry.folio_slot_id
            WHERE assigned_slot.folio_id = folio_slots.folio_id
        )
        """
    )

    # Restauro la protección original para impedir cambios manuales posteriores.
    connection.exec_driver_sql(
        """
        CREATE TRIGGER protect_used_slot_update
        BEFORE UPDATE ON folio_slots
        WHEN EXISTS (
            SELECT 1
            FROM folio_entries fe
            JOIN reports r ON r.id = fe.report_id
            JOIN folio_slots used_slot ON used_slot.id = fe.folio_slot_id
            WHERE used_slot.folio_id IN (OLD.folio_id, NEW.folio_id)
              AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede modificar una posición de un folio con asignaciones registradas.');
        END
        """
    )
