"""Expongo la importación CR-03 y la gestión segura de informes pendientes y registrados."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from backend.src.api.dependencies import get_db_session, require_authenticated_user
from backend.src.api.schemas.report_import_schema import ReportDraftInput
from backend.src.models import (
    Book, Folio, FolioEntry, FolioSlot, Report, ReportApproval,
    ReportPerson, User, Volume,
)
from backend.src.services.docx_import_service import (
    MAX_DOCX_BYTES,
    parse_cr03_document,
)
from backend.src.services.physical_registry import ensure_current_book
from backend.src.services.report_calculations import calculate_credits, is_valid_academic_year
from backend.src.services.report_service import register_report as register_report_service
from backend.src.services.legacy_doc_conversion import (
    LegacyDocConversionError,
    LibreOfficeUnavailableError,
    convert_legacy_doc_to_docx,
)

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _decimal_text(value) -> str | None:
    """Represento los valores numéricos sin ceros decimales que no aportan información."""
    return format(value.normalize(), "f") if value is not None else None


def _load_people(session: Session, report_id: int) -> list[ReportPerson]:
    """Recupero las personas de un informe en el orden lógico que se revisó."""
    return session.scalars(
        select(ReportPerson)
        .where(ReportPerson.report_id == report_id)
        .order_by(ReportPerson.sequence_number, ReportPerson.id)
    ).all()


def _serialize_review(report: Report, people: list[ReportPerson]) -> dict:
    """Construyo una vista explícita del informe sin serializar modelos ORM."""
    professors = [person for person in people if person.person_type == "PROFESSOR"]
    students = [person for person in people if person.person_type == "STUDENT"]
    approval = report.approval
    return {
        "format": "CR-03",
        "data": {
            "report": {
                "academic_year": report.academic_year,
                "activity_type": report.activity_type,
                "title": report.title,
                "executing_cems": report.executing_cems,
                "venue": report.venue,
                "execution_level": report.execution_level,
                "teaching_hours": _decimal_text(report.teaching_hours),
                "start_date": report.start_date.isoformat() if report.start_date else None,
                "end_date": report.end_date.isoformat() if report.end_date else None,
                "student_credits": _decimal_text(calculate_credits(report.teaching_hours)),
                "ruling": report.ruling,
                "participants_count": len(students),
            },
            "professors": [
                {
                    "table_number": index,
                    "full_name": person.full_name,
                    "identity_card": person.identity_card,
                    "teaching_hours": _decimal_text(person.teaching_hours),
                    "credits_awarded": _decimal_text(person.credits_awarded),
                }
                for index, person in enumerate(professors, start=1)
            ],
            "students": [
                {
                    "table_number": index,
                    "full_name": person.full_name,
                    "identity_card": person.identity_card,
                    "origin": person.origin,
                    "grade": person.grade,
                    "specialty": person.specialty,
                }
                for index, person in enumerate(students, start=1)
            ],
            "approval": {
                "vice_director_name": approval.vice_director_name if approval else None,
                "coordinator_name": professors[0].full_name if professors else None,
            },
        },
        "warnings": [],
    }


def _count_report_corrections(session: Session, report: Report, people: list[ReportPerson]) -> int:
    """Cuento los datos que todavía impiden registrar el informe, sin bloquear su guardado."""
    corrections = 0
    required_text = (
        report.academic_year, report.activity_type, report.title,
        report.executing_cems, report.venue, report.execution_level, report.ruling,
    )
    corrections += sum(not value or not value.strip() for value in required_text)
    if report.academic_year and not is_valid_academic_year(report.academic_year):
        corrections += 1

    if report.teaching_hours is None or report.teaching_hours < 0:
        corrections += 1
    if report.student_credits is None or report.student_credits < 0:
        corrections += 1
    if report.start_date is None or report.start_date > date.today():
        corrections += 1
    if report.end_date is None or report.end_date >= date.today():
        corrections += 1
    if report.start_date and report.end_date and report.end_date < report.start_date:
        corrections += 1

    professors = [person for person in people if person.person_type == "PROFESSOR"]
    students = [person for person in people if person.person_type == "STUDENT"]
    if not professors:
        corrections += 1
    approval = session.scalar(select(ReportApproval).where(ReportApproval.report_id == report.id))
    if approval is None or not approval.vice_director_name or not approval.vice_director_name.strip():
        corrections += 1

    if report.participants_count is None or report.participants_count < 0:
        corrections += 1
    elif report.participants_count != len(students):
        corrections += 1

    students_started = False
    for person in people:
        if person.person_type == "STUDENT":
            students_started = True
        elif person.person_type == "PROFESSOR":
            if students_started:
                corrections += 1
        else:
            corrections += 1

        if not person.full_name or not person.full_name.strip():
            corrections += 1
        if not re.fullmatch(r"\d{11}", person.identity_card or ""):
            corrections += 1

        if person.person_type == "PROFESSOR":
            if person.teaching_hours is None or person.teaching_hours < 0:
                corrections += 1
            if person.credits_awarded is None or person.credits_awarded < 0:
                corrections += 1
        elif person.person_type == "STUDENT":
            if not person.origin or not person.origin.strip():
                corrections += 1
            if not person.specialty or not person.specialty.strip():
                corrections += 1
            try:
                grade = Decimal(person.grade) if person.grade is not None else None
            except (InvalidOperation, TypeError, ValueError):
                grade = None
            if grade not in {Decimal("3"), Decimal("4"), Decimal("5")}:
                corrections += 1

    return corrections


def _list_report_summaries(session: Session, report_status: str) -> list[dict]:
    """Genero resúmenes compactos sin exponer carnés ni datos personales."""
    reports = session.scalars(
        select(Report)
        .options(selectinload(Report.book))
        .where(Report.status == report_status)
        .order_by(
            Report.registered_at.desc().nullslast(),
            Report.created_at.desc(),
            Report.id.desc(),
        )
    ).all()
    if not reports:
        return []

    report_ids = [report.id for report in reports]
    counts: dict[int, dict[str, int]] = {}
    for report_id, person_type, total in session.execute(
        select(
            ReportPerson.report_id,
            ReportPerson.person_type,
            func.count(ReportPerson.id),
        )
        .where(ReportPerson.report_id.in_(report_ids))
        .group_by(ReportPerson.report_id, ReportPerson.person_type)
    ):
        counts.setdefault(report_id, {"professors": 0, "students": 0})
        key = "professors" if person_type == "PROFESSOR" else "students"
        counts[report_id][key] = int(total)

    result = []
    for report in reports:
        summary = counts.get(report.id, {"professors": 0, "students": 0})
        item = {
            "id": report.id,
            "title": report.title,
            "academic_year": report.academic_year,
            "status": report.status,
            "professors_count": summary["professors"],
            "students_count": summary["students"],
            "corrections_count": _count_report_corrections(session, report, _load_people(session, report.id)) if report_status == "DRAFT" else 0,
            "created_at": report.created_at.isoformat(),
            "registered_at": report.registered_at.isoformat() if report.registered_at else None,
            "book_year": report.book.year if report.book else None,
            "first_position": None,
            "last_position": None,
        }
        if report_status == "REGISTERED":
            assignments = session.execute(
                select(FolioEntry, FolioSlot, Folio, Volume)
                .join(FolioSlot, FolioEntry.folio_slot_id == FolioSlot.id)
                .join(Folio, FolioSlot.folio_id == Folio.id)
                .join(Volume, Folio.volume_id == Volume.id)
                .where(FolioEntry.report_id == report.id)
                .order_by(Volume.volume_number, Folio.folio_number, FolioSlot.slot_number)
            ).all()
            if assignments:
                first = assignments[0]
                last = assignments[-1]
                item["first_position"] = {
                    "volume": first[3].volume_number,
                    "folio": first[2].folio_number,
                    "position": first[1].slot_number,
                }
                item["last_position"] = {
                    "volume": last[3].volume_number,
                    "folio": last[2].folio_number,
                    "position": last[1].slot_number,
                }
        result.append(item)
    return result


@router.post("/import/preview")
async def preview_cr03_import(
    _user: Annotated[User, Depends(require_authenticated_user)],
    document: Annotated[UploadFile, File(description="Documento CR-03 en formato .doc o .docx")],
) -> dict:
    """Analizo un CR-03 DOC o DOCX sin guardarlo ni modificar el registro físico."""
    filename = document.filename or ""
    extension = filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
    if extension not in {"doc", "docx"}:
        await document.close()
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Solo se admiten documentos CR-03 con extensión .doc o .docx.",
        )

    content = await document.read(MAX_DOCX_BYTES + 1)
    await document.close()
    if len(content) > MAX_DOCX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="El documento supera el tamaño máximo permitido de 10 MB.",
        )

    try:
        if extension == "doc":
            # Convierto el formato heredado fuera del bucle ASGI y con un perfil temporal aislado.
            content = await run_in_threadpool(convert_legacy_doc_to_docx, content)
        return parse_cr03_document(content)
    except LibreOfficeUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except (LegacyDocConversionError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


@router.post("/drafts", status_code=status.HTTP_201_CREATED)
def create_report_draft(
    payload: ReportDraftInput,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Guardo un borrador corregido sin reservar libro, folio ni posiciones."""
    if payload.academic_year and not is_valid_academic_year(payload.academic_year):
        raise HTTPException(status_code=422, detail="El curso académico debe contener un año de cuatro cifras o dos años consecutivos separados por un guion.")
    if payload.start_date is not None and payload.start_date > date.today():
        raise HTTPException(status_code=422, detail="La fecha de inicio no puede ser posterior al día de hoy.")
    if payload.start_date is not None and payload.end_date is not None and payload.end_date < payload.start_date:
        raise HTTPException(status_code=422, detail="La fecha de terminación no puede ser anterior a la fecha de inicio.")
    if payload.end_date is not None and payload.end_date >= date.today():
        raise HTTPException(status_code=422, detail="La fecha de terminación debe ser anterior al día de hoy.")

    report = Report(
        academic_year=payload.academic_year,
        activity_type=payload.activity_type,
        title=payload.title,
        executing_cems=payload.executing_cems,
        venue=payload.venue,
        execution_level=payload.execution_level,
        teaching_hours=payload.teaching_hours,
        start_date=payload.start_date,
        end_date=payload.end_date,
        student_credits=calculate_credits(payload.teaching_hours),
        participants_count=len(payload.students),
        ruling=payload.ruling,
        status="DRAFT",
    )
    try:
        session.add(report)
        session.flush()
        sequence_number = 1
        for professor in payload.professors:
            session.add(ReportPerson(
                report_id=report.id,
                person_type="PROFESSOR",
                sequence_number=sequence_number,
                full_name=professor.full_name,
                identity_card=professor.identity_card,
                teaching_hours=professor.teaching_hours,
                credits_awarded=professor.credits_awarded,
            ))
            sequence_number += 1
        for student in payload.students:
            session.add(ReportPerson(
                report_id=report.id,
                person_type="STUDENT",
                sequence_number=sequence_number,
                full_name=student.full_name,
                identity_card=student.identity_card,
                origin=student.origin,
                grade=student.grade,
                specialty=student.specialty,
            ))
            sequence_number += 1
        if payload.vice_director_name:
            session.add(ReportApproval(report_id=report.id, vice_director_name=payload.vice_director_name))
        session.commit()
    except Exception:
        session.rollback()
        raise

    return {
        "id": report.id,
        "status": report.status,
        "participants_count": len(payload.students),
        "professors_count": len(payload.professors),
        "students_count": len(payload.students),
        "physical_assignments_created": 0,
    }


@router.get("/drafts")
def list_report_drafts(
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> list[dict]:
    """Enumero los informes pendientes que todavía no tienen asignaciones físicas."""
    return _list_report_summaries(session, "DRAFT")


@router.get("/registered")
def list_registered_reports(
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> list[dict]:
    """Enumero los informes registrados y su ubicación física inicial y final."""
    return _list_report_summaries(session, "REGISTERED")


@router.get("/drafts/{report_id}")
def read_report_draft(
    report_id: int,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Recupero un borrador completo para continuar su revisión."""
    report = session.get(Report, report_id)
    if report is None or report.status != "DRAFT":
        raise HTTPException(status_code=404, detail="No existe el borrador indicado.")
    return _serialize_review(report, _load_people(session, report.id))


@router.get("/registered/{report_id}")
def read_registered_report(
    report_id: int,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Devuelvo un informe registrado en modo consulta con sus ubicaciones físicas."""
    report = session.scalar(
        select(Report)
        .options(selectinload(Report.book))
        .where(Report.id == report_id, Report.status == "REGISTERED")
    )
    if report is None:
        raise HTTPException(status_code=404, detail="No existe el informe registrado indicado.")
    result = _serialize_review(report, _load_people(session, report.id))
    result["registered"] = {
        "registered_at": report.registered_at.isoformat() if report.registered_at else None,
        "book_year": report.book.year if report.book else None,
    }
    result["physical_assignments"] = []
    assignments = session.execute(
        select(FolioEntry, ReportPerson, FolioSlot, Folio, Volume)
        .join(ReportPerson, FolioEntry.report_person_id == ReportPerson.id)
        .join(FolioSlot, FolioEntry.folio_slot_id == FolioSlot.id)
        .join(Folio, FolioSlot.folio_id == Folio.id)
        .join(Volume, Folio.volume_id == Volume.id)
        .where(FolioEntry.report_id == report.id)
        .order_by(Volume.volume_number, Folio.folio_number, FolioSlot.slot_number)
    ).all()
    result["physical_assignments"] = [
        {
            "person_name": person.full_name,
            "person_type": person.person_type,
            "sequence_number": person.sequence_number,
            "volume_number": volume.volume_number,
            "folio_number": folio.folio_number,
            "position_number": slot.slot_number,
        }
        for _entry, person, slot, folio, volume in assignments
    ]
    return result


@router.put("/drafts/{report_id}")
def update_report_draft(
    report_id: int,
    payload: ReportDraftInput,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Actualizo un borrador sin modificar el registro físico."""
    report = session.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="No existe el borrador indicado.")
    if report.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Solo se pueden modificar informes en estado DRAFT.")
    if payload.academic_year and not is_valid_academic_year(payload.academic_year):
        raise HTTPException(status_code=422, detail="El curso académico debe contener un año de cuatro cifras o dos años consecutivos separados por un guion.")
    if payload.start_date is not None and payload.start_date > date.today():
        raise HTTPException(status_code=422, detail="La fecha de inicio no puede ser posterior al día de hoy.")
    if payload.start_date is not None and payload.end_date is not None and payload.end_date < payload.start_date:
        raise HTTPException(status_code=422, detail="La fecha de terminación no puede ser anterior a la fecha de inicio.")
    if payload.end_date is not None and payload.end_date >= date.today():
        raise HTTPException(status_code=422, detail="La fecha de terminación debe ser anterior al día de hoy.")

    try:
        for field_name in (
            "academic_year", "activity_type", "title", "executing_cems",
            "venue", "execution_level", "teaching_hours", "start_date", "end_date", "ruling",
        ):
            setattr(report, field_name, getattr(payload, field_name))
        report.student_credits = calculate_credits(payload.teaching_hours)
        report.participants_count = len(payload.students)

        existing_people = session.scalars(
            select(ReportPerson).where(ReportPerson.report_id == report.id)
        ).all()
        for person in existing_people:
            session.delete(person)
        session.flush()

        sequence_number = 1
        for professor in payload.professors:
            session.add(ReportPerson(
                report_id=report.id, person_type="PROFESSOR",
                sequence_number=sequence_number, full_name=professor.full_name,
                identity_card=professor.identity_card, teaching_hours=professor.teaching_hours,
                credits_awarded=professor.credits_awarded,
            ))
            sequence_number += 1
        for student in payload.students:
            session.add(ReportPerson(
                report_id=report.id, person_type="STUDENT",
                sequence_number=sequence_number, full_name=student.full_name,
                identity_card=student.identity_card, origin=student.origin,
                grade=student.grade, specialty=student.specialty,
            ))
            sequence_number += 1

        approval = session.scalar(select(ReportApproval).where(ReportApproval.report_id == report.id))
        if payload.vice_director_name:
            if approval is None:
                approval = ReportApproval(report_id=report.id)
                session.add(approval)
            approval.vice_director_name = payload.vice_director_name
        elif approval is not None:
            session.delete(approval)
        session.commit()
    except Exception:
        session.rollback()
        raise

    return {
        "id": report.id,
        "status": report.status,
        "participants_count": payload.participants_count,
        "professors_count": len(payload.professors),
        "students_count": len(payload.students),
        "physical_assignments_created": 0,
    }


@router.post("/drafts/{report_id}/register")
def register_report_draft(
    report_id: int,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Registro el borrador validado y asigno sus posiciones en el libro anual vigente."""
    try:
        # La dependencia de autenticación abrió una transacción de solo lectura.
        # La cierro antes de iniciar las transacciones atómicas de libro y registro.
        session.rollback()
        book = ensure_current_book(session)
        current_book_id = book.id
        # Cierro cualquier lectura iniciada al recuperar el identificador del libro.
        session.rollback()
        report = register_report_service(session, report_id, book_id=current_book_id)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return {
        "id": report.id,
        "status": report.status,
        "book_year": book.year,
        "registered_at": report.registered_at.isoformat() if report.registered_at else None,
        "physical_assignments_created": len(_load_people(session, report.id)),
    }


@router.delete("/drafts/{report_id}")
def delete_report_draft(
    report_id: int,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Elimino únicamente borradores sin asignaciones físicas ni datos registrados."""
    try:
        report = session.get(Report, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="No existe el informe pendiente indicado.")
        if report.status != "DRAFT":
            raise HTTPException(status_code=409, detail="No se puede eliminar un informe registrado.")
        has_assignments = session.scalar(
            select(FolioEntry.id).where(FolioEntry.report_id == report.id).limit(1)
        )
        if has_assignments is not None:
            raise HTTPException(status_code=409, detail="El informe tiene asignaciones físicas y no se puede eliminar.")

        # Elimino todas las dependencias dentro de la transacción activa de la sesión.
        session.execute(delete(ReportApproval).where(ReportApproval.report_id == report.id))
        session.execute(delete(ReportPerson).where(ReportPerson.report_id == report.id))
        session.delete(report)
        session.commit()
    except HTTPException:
        session.rollback()
        raise
    except Exception:
        session.rollback()
        raise
    return {"id": report_id, "deleted": True}
