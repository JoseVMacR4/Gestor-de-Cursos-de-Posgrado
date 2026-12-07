"""Expongo la importación CR-03 y la creación de borradores revisados."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.api.dependencies import get_db_session, require_authenticated_user
from backend.src.api.schemas.report_import_schema import ReportDraftInput
from backend.src.models import Report, ReportApproval, ReportPerson, User
from backend.src.services.docx_import_service import (
    MAX_DOCX_BYTES,
    parse_cr03_document,
)

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("/import/preview")
async def preview_cr03_import(
    _user: Annotated[User, Depends(require_authenticated_user)],
    document: Annotated[UploadFile, File(description="Documento CR-03 en formato DOCX")],
) -> dict:
    """Analizo un DOCX y devuelvo los datos extraídos sin guardarlos."""
    if not document.filename or not document.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Solo se admite un documento con extensión .docx.",
        )
    content = await document.read(MAX_DOCX_BYTES + 1)
    await document.close()
    try:
        return parse_cr03_document(content)
    except ValueError as error:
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
    if (
        payload.start_date is not None
        and payload.end_date is not None
        and payload.end_date < payload.start_date
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La fecha de terminación no puede ser anterior a la fecha de inicio.",
        )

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
        student_credits=payload.student_credits,
        ruling=payload.ruling,
        status="DRAFT",
    )
    try:
        session.add(report)
        session.flush()

        sequence_number = 1
        for professor in payload.professors:
            session.add(
                ReportPerson(
                    report_id=report.id,
                    person_type="PROFESSOR",
                    sequence_number=sequence_number,
                    full_name=professor.full_name,
                    identity_card=professor.identity_card,
                    teaching_hours=professor.teaching_hours,
                    credits_awarded=professor.credits_awarded,
                )
            )
            sequence_number += 1

        for student in payload.students:
            session.add(
                ReportPerson(
                    report_id=report.id,
                    person_type="STUDENT",
                    sequence_number=sequence_number,
                    full_name=student.full_name,
                    identity_card=student.identity_card,
                    origin=student.origin,
                    grade=student.grade,
                    specialty=student.specialty,
                )
            )
            sequence_number += 1

        if payload.vice_director_name:
            session.add(
                ReportApproval(
                    report_id=report.id,
                    vice_director_name=payload.vice_director_name,
                )
            )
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
    """Enumero los borradores para que el usuario pueda continuar su revisión."""
    reports = session.scalars(
        select(Report)
        .where(Report.status == "DRAFT")
        .order_by(Report.created_at.desc(), Report.id.desc())
    ).all()
    result = []
    for report in reports:
        people = session.scalars(
            select(ReportPerson).where(ReportPerson.report_id == report.id)
        ).all()
        result.append({
            "id": report.id,
            "title": report.title,
            "academic_year": report.academic_year,
            "status": report.status,
            "professors_count": sum(p.person_type == "PROFESSOR" for p in people),
            "students_count": sum(p.person_type == "STUDENT" for p in people),
            "created_at": report.created_at.isoformat(),
        })
    return result


@router.get("/drafts/{report_id}")
def read_report_draft(
    report_id: int,
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict:
    """Recupero un borrador completo para continuar su revisión."""
    report = session.get(Report, report_id)
    if report is None or report.status != "DRAFT":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe el borrador indicado.",
        )

    people = session.scalars(
        select(ReportPerson)
        .where(ReportPerson.report_id == report.id)
        .order_by(ReportPerson.sequence_number, ReportPerson.id)
    ).all()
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
                "teaching_hours": str(report.teaching_hours) if report.teaching_hours is not None else None,
                "start_date": report.start_date.isoformat() if report.start_date else None,
                "end_date": report.end_date.isoformat() if report.end_date else None,
                "student_credits": str(report.student_credits) if report.student_credits is not None else None,
                "ruling": report.ruling,
                "participants_count": len(students),
            },
            "professors": [
                {
                    "table_number": index,
                    "full_name": person.full_name,
                    "identity_card": person.identity_card,
                    "teaching_hours": str(person.teaching_hours) if person.teaching_hours is not None else None,
                    "credits_awarded": str(person.credits_awarded) if person.credits_awarded is not None else None,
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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe el borrador indicado.",
        )
    if report.status != "DRAFT":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se pueden modificar informes en estado DRAFT.",
        )
    if (
        payload.start_date is not None
        and payload.end_date is not None
        and payload.end_date < payload.start_date
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La fecha de terminación no puede ser anterior a la fecha de inicio.",
        )

    try:
        # Actualizo los datos generales sin asociar todavía un libro físico.
        for field_name in (
            "academic_year", "activity_type", "title", "executing_cems",
            "venue", "execution_level", "teaching_hours", "start_date",
            "end_date", "student_credits", "ruling",
        ):
            setattr(report, field_name, getattr(payload, field_name))

        # Reemplazo la lista completa únicamente mientras el informe es borrador.
        existing_people = session.scalars(
            select(ReportPerson).where(ReportPerson.report_id == report.id)
        ).all()
        for person in existing_people:
            session.delete(person)
        session.flush()

        sequence_number = 1
        for professor in payload.professors:
            session.add(
                ReportPerson(
                    report_id=report.id,
                    person_type="PROFESSOR",
                    sequence_number=sequence_number,
                    full_name=professor.full_name,
                    identity_card=professor.identity_card,
                    teaching_hours=professor.teaching_hours,
                    credits_awarded=professor.credits_awarded,
                )
            )
            sequence_number += 1

        for student in payload.students:
            session.add(
                ReportPerson(
                    report_id=report.id,
                    person_type="STUDENT",
                    sequence_number=sequence_number,
                    full_name=student.full_name,
                    identity_card=student.identity_card,
                    origin=student.origin,
                    grade=student.grade,
                    specialty=student.specialty,
                )
            )
            sequence_number += 1

        approval = session.scalar(
            select(ReportApproval).where(ReportApproval.report_id == report.id)
        )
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
        "participants_count": len(payload.students),
        "professors_count": len(payload.professors),
        "students_count": len(payload.students),
        "physical_assignments_created": 0,
    }
