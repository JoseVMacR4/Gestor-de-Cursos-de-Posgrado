"""Protejo los informes registrados y su estructura física asignada."""

from sqlalchemy import Connection, MetaData


def upgrade(connection: Connection, metadata: MetaData) -> None:
    """Creo triggers SQLite que impiden alterar datos ya registrados."""
    # No dependo de nombres de clases ORM: los triggers trabajan sobre las tablas.
    triggers = (
        # Un informe registrado no se puede borrar; solo se permite cambiar su título.
        """
        CREATE TRIGGER protect_registered_report_delete
        BEFORE DELETE ON reports
        WHEN OLD.status = 'REGISTERED'
        BEGIN
            SELECT RAISE(ABORT, 'No se puede eliminar un informe registrado.');
        END
        """,
        """
        CREATE TRIGGER protect_registered_report_update
        BEFORE UPDATE ON reports
        WHEN OLD.status = 'REGISTERED' AND (
            OLD.book_id IS NOT NEW.book_id OR
            OLD.academic_year IS NOT NEW.academic_year OR
            OLD.activity_type IS NOT NEW.activity_type OR
            OLD.executing_cems IS NOT NEW.executing_cems OR
            OLD.venue IS NOT NEW.venue OR
            OLD.execution_level IS NOT NEW.execution_level OR
            OLD.teaching_hours IS NOT NEW.teaching_hours OR
            OLD.start_date IS NOT NEW.start_date OR
            OLD.end_date IS NOT NEW.end_date OR
            OLD.student_credits IS NOT NEW.student_credits OR
            OLD.ruling IS NOT NEW.ruling OR
            OLD.status IS NOT NEW.status OR
            OLD.registered_at IS NOT NEW.registered_at OR
            OLD.created_at IS NOT NEW.created_at
        )
        BEGIN
            SELECT RAISE(ABORT, 'Solo se permite modificar el título de un informe registrado.');
        END
        """,
        # La lista de personas queda fija al registrar, pero ciertos datos personales siguen editables.
        """
        CREATE TRIGGER protect_registered_person_insert
        BEFORE INSERT ON report_persons
        WHEN EXISTS (
            SELECT 1 FROM reports
            WHERE id = NEW.report_id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden añadir personas a un informe registrado.');
        END
        """,
        """
        CREATE TRIGGER protect_registered_person_delete
        BEFORE DELETE ON report_persons
        WHEN EXISTS (
            SELECT 1 FROM reports
            WHERE id = OLD.report_id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden eliminar personas de un informe registrado.');
        END
        """,
        """
        CREATE TRIGGER protect_registered_person_update
        BEFORE UPDATE ON report_persons
        WHEN (
            EXISTS (SELECT 1 FROM reports WHERE id = OLD.report_id AND status = 'REGISTERED')
            OR EXISTS (SELECT 1 FROM reports WHERE id = NEW.report_id AND status = 'REGISTERED')
        ) AND (
            OLD.report_id IS NOT NEW.report_id OR
            OLD.person_type IS NOT NEW.person_type OR
            OLD.sequence_number IS NOT NEW.sequence_number OR
            OLD.teaching_hours IS NOT NEW.teaching_hours OR
            OLD.credits_awarded IS NOT NEW.credits_awarded OR
            OLD.grade IS NOT NEW.grade
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden modificar los datos académicos ni el orden de una persona registrada.');
        END
        """,
        # Las asignaciones físicas son inmutables después del registro.
        """
        CREATE TRIGGER protect_registered_assignment_insert
        BEFORE INSERT ON folio_entries
        WHEN EXISTS (
            SELECT 1 FROM reports
            WHERE id = NEW.report_id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden añadir asignaciones a un informe registrado.');
        END
        """,
        """
        CREATE TRIGGER protect_registered_assignment_delete
        BEFORE DELETE ON folio_entries
        WHEN EXISTS (
            SELECT 1 FROM reports
            WHERE id = OLD.report_id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden eliminar asignaciones de un informe registrado.');
        END
        """,
        """
        CREATE TRIGGER protect_registered_assignment_update
        BEFORE UPDATE ON folio_entries
        WHEN EXISTS (
            SELECT 1 FROM reports
            WHERE id = OLD.report_id AND status = 'REGISTERED'
        ) OR EXISTS (
            SELECT 1 FROM reports
            WHERE id = NEW.report_id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden modificar asignaciones de un informe registrado.');
        END
        """,
        # El año del libro forma parte de la identificación histórica de sus informes.
        """
        CREATE TRIGGER protect_registered_book_year
        BEFORE UPDATE OF year ON books
        WHEN OLD.year IS NOT NEW.year AND EXISTS (
            SELECT 1 FROM reports
            WHERE book_id = OLD.id AND status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede cambiar el año de un libro con informes registrados.');
        END
        """,
        # Un tomo que contiene asignaciones registradas no se puede mover, renumerar ni borrar.
        """
        CREATE TRIGGER protect_used_volume_update
        BEFORE UPDATE ON volumes
        WHEN EXISTS (
            SELECT 1
            FROM folios f
            JOIN folio_slots fs ON fs.folio_id = f.id
            JOIN folio_entries fe ON fe.folio_slot_id = fs.id
            JOIN reports r ON r.id = fe.report_id
            WHERE f.volume_id = OLD.id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede modificar un tomo con asignaciones registradas.');
        END
        """,
        """
        CREATE TRIGGER protect_used_volume_delete
        BEFORE DELETE ON volumes
        WHEN EXISTS (
            SELECT 1
            FROM folios f
            JOIN folio_slots fs ON fs.folio_id = f.id
            JOIN folio_entries fe ON fe.folio_slot_id = fs.id
            JOIN reports r ON r.id = fe.report_id
            WHERE f.volume_id = OLD.id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede eliminar un tomo con asignaciones registradas.');
        END
        """,
        # La colección de folios de un tomo usado queda protegida para conservar sus referencias.
        """
        CREATE TRIGGER protect_used_folio_insert
        BEFORE INSERT ON folios
        WHEN EXISTS (
            SELECT 1
            FROM folios f
            JOIN folio_slots fs ON fs.folio_id = f.id
            JOIN folio_entries fe ON fe.folio_slot_id = fs.id
            JOIN reports r ON r.id = fe.report_id
            WHERE f.volume_id = NEW.volume_id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden añadir folios a un tomo con asignaciones registradas.');
        END
        """,
        """
        CREATE TRIGGER protect_used_folio_update
        BEFORE UPDATE ON folios
        WHEN EXISTS (
            SELECT 1
            FROM folios f
            JOIN folio_slots fs ON fs.folio_id = f.id
            JOIN folio_entries fe ON fe.folio_slot_id = fs.id
            JOIN reports r ON r.id = fe.report_id
            WHERE f.volume_id IN (OLD.volume_id, NEW.volume_id)
              AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede modificar un folio de un tomo con asignaciones registradas.');
        END
        """,
        """
        CREATE TRIGGER protect_used_folio_delete
        BEFORE DELETE ON folios
        WHEN EXISTS (
            SELECT 1
            FROM folios f
            JOIN folio_slots fs ON fs.folio_id = f.id
            JOIN folio_entries fe ON fe.folio_slot_id = fs.id
            JOIN reports r ON r.id = fe.report_id
            WHERE f.volume_id = OLD.volume_id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede eliminar un folio de un tomo con asignaciones registradas.');
        END
        """,
        # Se protege la hoja de posiciones que ya contiene una asignación registrada.
        """
        CREATE TRIGGER protect_used_slot_insert
        BEFORE INSERT ON folio_slots
        WHEN EXISTS (
            SELECT 1
            FROM folio_entries fe
            JOIN reports r ON r.id = fe.report_id
            JOIN folio_slots used_slot ON used_slot.id = fe.folio_slot_id
            WHERE used_slot.folio_id = NEW.folio_id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se pueden añadir posiciones a un folio con asignaciones registradas.');
        END
        """,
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
        """,
        """
        CREATE TRIGGER protect_used_slot_delete
        BEFORE DELETE ON folio_slots
        WHEN EXISTS (
            SELECT 1
            FROM folio_entries fe
            JOIN reports r ON r.id = fe.report_id
            JOIN folio_slots used_slot ON used_slot.id = fe.folio_slot_id
            WHERE used_slot.folio_id = OLD.folio_id AND r.status = 'REGISTERED'
        )
        BEGIN
            SELECT RAISE(ABORT, 'No se puede eliminar una posición de un folio con asignaciones registradas.');
        END
        """,
    )

    # Ejecuto cada trigger dentro de la transacción que controla el runner.
    for trigger_sql in triggers:
        connection.exec_driver_sql(trigger_sql)
