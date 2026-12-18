"""Gestiono el registro definitivo y la asignación física de informes."""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.src.models.book import Book
from backend.src.models.folio import Folio
from backend.src.models.folio_entry import FolioEntry
from backend.src.models.folio_slot import FolioSlot
from backend.src.models.report import Report
from backend.src.models.report_approval import ReportApproval
from backend.src.models.report_person import ReportPerson
from backend.src.models.volume import Volume
from backend.src.services.report_calculations import calculate_credits, is_valid_academic_year
from backend.src.services.volume_service import (
    FOLIOS_PER_VOLUME,
    SLOTS_PER_FOLIO,
    create_volume_in_transaction,
)


def _require_text(value: str | None, field_name: str) -> None:
    """Exijo que un campo de texto obligatorio tenga contenido real."""
    if value is None or not value.strip():
        labels = {"academic_year": "curso académico", "activity_type": "tipo de actividad", "title": "título", "executing_cems": "CEMS que ejecutó", "venue": "sede", "execution_level": "nivel de ejecución", "ruling": "dictamen", "teaching_hours": "horas impartidas", "full_name": "nombres y apellidos", "identity_card": "carné de identidad", "origin": "procedencia", "grade": "nota", "specialty": "especialidad"}
        raise ValueError(f"El campo «{labels.get(field_name, field_name)}» es obligatorio.")


def _validate_report(session: Session, report: Report, persons: list[ReportPerson]) -> None:
    """Valido datos, créditos y notas declarados antes de asignar posiciones físicas."""
    # Compruebo todos los datos generales exigidos para un informe registrado.
    required_fields = (
        ("academic_year", report.academic_year),
        ("activity_type", report.activity_type),
        ("title", report.title),
        ("executing_cems", report.executing_cems),
        ("venue", report.venue),
        ("execution_level", report.execution_level),
        ("ruling", report.ruling),
    )
    for field_name, value in required_fields:
        _require_text(value, field_name)
    if not is_valid_academic_year(report.academic_year):
        raise ValueError("El curso académico debe contener un año de cuatro cifras o dos años consecutivos separados por un guion.")

    if report.book_id is None:
        raise ValueError("El informe debe estar asociado a un libro.")
    if report.teaching_hours is None:
        raise ValueError("El campo 'teaching_hours' es obligatorio.")
    if report.teaching_hours < 0:
        raise ValueError("Las horas totales no pueden ser negativas.")

    report.student_credits = calculate_credits(report.teaching_hours)
    if report.participants_count is None or report.participants_count < 0:
        raise ValueError("El número de participantes debe estar informado y ser no negativo.")
    if report.start_date is None or report.end_date is None:
        raise ValueError("Las fechas de inicio y terminación son obligatorias.")
    if report.start_date > date.today():
        raise ValueError("La fecha de inicio no puede ser posterior al día de hoy.")
    if report.end_date < report.start_date:
        raise ValueError("La fecha de terminación no puede ser anterior al inicio.")
    if report.end_date >= date.today():
        raise ValueError("La fecha de terminación debe ser anterior al día de hoy.")
    approval = session.scalar(select(ReportApproval).where(ReportApproval.report_id == report.id))
    if approval is None or not approval.vice_director_name or not approval.vice_director_name.strip():
        raise ValueError("Debe completar el nombre del Vice Director Docente para registrar el informe.")

    # Un informe registrado siempre debe contener al menos un profesor.
    professors = [person for person in persons if person.person_type == "PROFESSOR"]
    students = [person for person in persons if person.person_type == "STUDENT"]
    if not professors:
        raise ValueError("El informe debe incluir al menos un profesor.")
    if persons[0].person_type != "PROFESSOR":
        raise ValueError("La primera persona debe ser el profesor principal.")
    if report.participants_count != len(students):
        raise ValueError("El número de participantes debe coincidir con la cantidad de cursistas incluidos.")

    # Compruebo que los profesores estén agrupados antes que los cursistas.
    students_started = False
    for person in persons:
        if person.person_type == "STUDENT":
            students_started = True
        elif person.person_type == "PROFESSOR":
            if students_started:
                raise ValueError(
                    "Todos los profesores deben aparecer antes que los cursistas."
                )
        else:
            raise ValueError("El tipo de persona debe ser PROFESSOR o STUDENT.")

        # Los datos comunes son obligatorios para cualquier persona.
        _require_text(person.full_name, "full_name")
        _require_text(person.identity_card, "identity_card")
        if not re.fullmatch(r"\d{11}", person.identity_card):
            raise ValueError("El carné de identidad debe contener exactamente 11 dígitos.")

        # Verifico los campos específicos de cada tipo de persona.
        if person.person_type == "PROFESSOR":
            if person.teaching_hours is None:
                raise ValueError("Cada profesor debe tener sus horas impartidas.")
            if person.teaching_hours < 0:
                raise ValueError("Las horas impartidas por un profesor no pueden ser negativas.")
            if person.credits_awarded is None or person.credits_awarded < 0:
                raise ValueError("Los créditos declarados de cada profesor deben estar informados y ser no negativos.")
        else:
            _require_text(person.origin, "origin")
            _require_text(person.grade, "grade")
            try:
                grade = Decimal(person.grade)
            except (InvalidOperation, TypeError, ValueError) as error:
                raise ValueError("La nota de cada cursista debe ser 3, 4 o 5.") from error
            if grade not in {Decimal("3"), Decimal("4"), Decimal("5")}:
                raise ValueError("La nota de cada cursista debe ser 3, 4 o 5.")
            _require_text(person.specialty, "specialty")


def _get_physical_folios(
    session: Session,
    book_id: int,
) -> list[tuple[int, int, list[FolioSlot]]]:
    """Recupero los folios y sus posiciones en el orden físico del libro."""
    physical_folios: list[tuple[int, int, list[FolioSlot]]] = []

    # Ordeno primero por tomo y después por número de folio.
    volumes = session.scalars(
        select(Volume)
        .where(Volume.book_id == book_id)
        .order_by(Volume.volume_number)
    ).all()

    for volume in volumes:
        folios = session.scalars(
            select(Folio)
            .where(Folio.volume_id == volume.id)
            .order_by(Folio.folio_number)
        ).all()

        # No utilizo tomos incompletos: su estructura debe respetar SYS-01.
        if len(folios) != FOLIOS_PER_VOLUME:
            raise ValueError(
                f"El tomo {volume.volume_number} no contiene exactamente "
                f"{FOLIOS_PER_VOLUME} folios."
            )

        for folio in folios:
            slots = session.scalars(
                select(FolioSlot)
                .where(FolioSlot.folio_id == folio.id)
                .order_by(FolioSlot.slot_number)
            ).all()

            if len(slots) != SLOTS_PER_FOLIO:
                raise ValueError(
                    f"El folio {folio.folio_number} del tomo "
                    f"{volume.volume_number} no contiene exactamente "
                    f"{SLOTS_PER_FOLIO} posiciones."
                )

            physical_folios.append(
                (volume.volume_number, folio.folio_number, slots)
            )

    return physical_folios


def _last_registered_folio(
    session: Session,
    book_id: int,
) -> tuple[int, int] | None:
    """Localizo el último folio ocupado por un informe ya registrado."""
    statement = (
        select(Volume.volume_number, Folio.folio_number)
        .join(Folio, Folio.volume_id == Volume.id)
        .join(FolioSlot, FolioSlot.folio_id == Folio.id)
        .join(FolioEntry, FolioEntry.folio_slot_id == FolioSlot.id)
        .join(Report, Report.id == FolioEntry.report_id)
        .where(
            Report.book_id == book_id,
            Report.status == "REGISTERED",
        )
        .order_by(
            Volume.volume_number.desc(),
            Folio.folio_number.desc(),
        )
        .limit(1)
    )
    result = session.execute(statement).first()
    if result is None:
        return None
    return int(result[0]), int(result[1])


def _ensure_next_volume(
    session: Session,
    book_id: int,
) -> list[tuple[int, int, list[FolioSlot]]]:
    """Creo el siguiente tomo y devuelvo sus folios listos para asignar."""
    last_number = session.scalar(
        select(Volume.volume_number)
        .where(Volume.book_id == book_id)
        .order_by(Volume.volume_number.desc())
        .limit(1)
    )
    next_number = (last_number or 0) + 1

    # Creo el tomo dentro de la misma transacción del registro del informe.
    create_volume_in_transaction(session, book_id, next_number)
    return _get_physical_folios_for_volume(session, book_id, next_number)


def _get_physical_folios_for_volume(
    session: Session,
    book_id: int,
    volume_number: int,
) -> list[tuple[int, int, list[FolioSlot]]]:
    """Recupero la estructura recién creada para continuar la asignación."""
    volume = session.scalar(
        select(Volume).where(
            Volume.book_id == book_id,
            Volume.volume_number == volume_number,
        )
    )
    if volume is None:
        raise ValueError("No se pudo recuperar el tomo recién creado.")

    folios = session.scalars(
        select(Folio)
        .where(Folio.volume_id == volume.id)
        .order_by(Folio.folio_number)
    ).all()

    result: list[tuple[int, int, list[FolioSlot]]] = []
    for folio in folios:
        slots = session.scalars(
            select(FolioSlot)
            .where(FolioSlot.folio_id == folio.id)
            .order_by(FolioSlot.slot_number)
        ).all()
        result.append((volume_number, folio.folio_number, slots))
    return result


def register_report(session: Session, report_id: int, book_id: int | None = None) -> Report:
    """Registro un informe y asigno todas sus personas a posiciones físicas.

    En SQLite comienzo una transacción de escritura inmediata para serializar
    los registros de informes. De esta forma, dos operaciones simultáneas no
    pueden calcular el mismo siguiente folio. Cualquier error revierte tanto
    las asignaciones como los tomos que se hayan creado durante el proceso.
    """
    with session.begin():
        # Reservo el turno de escritura antes de consultar la siguiente posición.
        if session.get_bind().dialect.name == "sqlite":
            session.execute(text("BEGIN IMMEDIATE"))

        report = session.get(Report, report_id)
        if report is None:
            raise ValueError("No existe el informe indicado.")
        if report.status != "DRAFT":
            raise ValueError("Solo se pueden registrar informes en estado DRAFT.")

        # Asocio el libro anual vigente cuando el borrador todavía no tiene uno.
        if report.book_id is None and book_id is not None:
            report.book_id = book_id

        # Verifico que el libro exista antes de calcular su ubicación física.
        book = session.get(Book, report.book_id) if report.book_id else None
        if book is None:
            raise ValueError("El informe debe estar asociado a un libro existente.")

        # Mantengo el orden que el usuario preparó en el borrador.
        persons = session.scalars(
            select(ReportPerson)
            .where(ReportPerson.report_id == report.id)
            .order_by(ReportPerson.sequence_number, ReportPerson.id)
        ).all()
        _validate_report(session, report, persons)

        # Renumero en dos pasos para no chocar con la restricción UNIQUE
        # si el borrador tiene huecos o sus correlativos no empiezan en 1.
        # El desplazamiento mantiene todos los valores temporales positivos.
        current_max = max(person.sequence_number for person in persons)
        temporary_offset = current_max + len(persons) + 1
        for person in persons:
            person.sequence_number += temporary_offset
        session.flush()

        # Asigno el correlativo de impresión consecutivo, sin cambiar el orden.
        for sequence_number, person in enumerate(persons, start=1):
            person.sequence_number = sequence_number
        session.flush()

        # Recupero la estructura física y averiguo dónde terminó el informe previo.
        physical_folios = _get_physical_folios(session, book.id)
        last_used = _last_registered_folio(session, book.id)

        if not physical_folios:
            physical_folios = _ensure_next_volume(session, book.id)

        # Si ya hubo registros, comienzo en el folio siguiente al último ocupado.
        if last_used is None:
            folio_index = 0
        else:
            matching_indices = [
                index
                for index, (volume_number, folio_number, _slots)
                in enumerate(physical_folios)
                if (volume_number, folio_number) == last_used
            ]
            if not matching_indices:
                raise ValueError(
                    "No se pudo localizar el último folio utilizado del libro."
                )
            folio_index = matching_indices[0] + 1

        # Nunca reutilizo las posiciones sobrantes del último folio anterior.
        slot_index = 0
        for person in persons:
            if folio_index >= len(physical_folios):
                physical_folios.extend(_ensure_next_volume(session, book.id))

            _volume_number, _folio_number, slots = physical_folios[folio_index]

            # La posición elegida debe estar libre; nunca sobrescribo asignaciones.
            selected_slot = slots[slot_index]
            existing_entry = session.scalar(
                select(FolioEntry.id).where(
                    FolioEntry.folio_slot_id == selected_slot.id
                )
            )
            if existing_entry is not None:
                raise ValueError("La siguiente posición física ya está ocupada.")
            if selected_slot.is_closed:
                raise ValueError("La siguiente posición física está cerrada y no se puede reutilizar.")

            session.add(
                FolioEntry(
                    report_id=report.id,
                    report_person_id=person.id,
                    folio_slot_id=selected_slot.id,
                )
            )

            # Avanzo al siguiente folio solo después de completar sus 25 posiciones.
            slot_index += 1
            if slot_index == SLOTS_PER_FOLIO:
                folio_index += 1
                slot_index = 0

        # Cierro el remanente del último lado físico utilizado por este informe.
        # El siguiente informe comenzará en el lado siguiente, sin dejar estos
        # espacios aparentando estar libres ni permitir su reutilización.
        if slot_index > 0 and folio_index < len(physical_folios):
            _last_volume_number, _last_folio_number, last_slots = physical_folios[folio_index]
            for unused_slot in last_slots[slot_index:]:
                unused_slot.is_closed = True

        # Guardo las asignaciones y cierres mientras el informe todavía está en borrador.
        # Así, el trigger de protección solo protege el informe una vez completado.
        session.flush()

        # Cambio el estado al final: solo se registra cuando todas las personas
        # ya tienen una asignación física válida.
        report.status = "REGISTERED"
        report.registered_at = datetime.now(timezone.utc)
        session.flush()

    return report
