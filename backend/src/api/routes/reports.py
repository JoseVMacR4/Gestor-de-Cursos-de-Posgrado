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
