"""Defino los datos corregidos que se guardan como borrador CR-03."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProfessorDraftInput(BaseModel):
    """Valido una fila de profesor antes de persistir el borrador."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=250)
    identity_card: str = Field(min_length=1, max_length=50)
    teaching_hours: Decimal
    credits_awarded: Decimal


class StudentDraftInput(BaseModel):
    """Valido una fila de cursista antes de persistir el borrador."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=250)
    identity_card: str = Field(min_length=1, max_length=50)
    origin: str = Field(min_length=1, max_length=250)
    grade: str = Field(min_length=1, max_length=100)
    specialty: str = Field(min_length=1, max_length=250)


class ReportDraftInput(BaseModel):
    """Acepto datos generales pendientes y personas ya revisadas por el usuario."""

    model_config = ConfigDict(str_strip_whitespace=True)
    academic_year: str | None = Field(default=None, max_length=50)
    activity_type: str | None = Field(default=None, max_length=150)
    title: str | None = Field(default=None, max_length=500)
    executing_cems: str | None = Field(default=None, max_length=250)
    venue: str | None = Field(default=None, max_length=250)
    execution_level: str | None = Field(default=None, max_length=150)
    teaching_hours: Decimal | None = None
    start_date: date | None = None
    end_date: date | None = None
    student_credits: Decimal | None = None
    ruling: str | None = Field(default=None, max_length=250)
    professors: list[ProfessorDraftInput] = Field(min_length=1)
    students: list[StudentDraftInput] = Field(default_factory=list)
    vice_director_name: str | None = Field(default=None, max_length=250)
