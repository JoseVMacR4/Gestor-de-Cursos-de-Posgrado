"""Defino los datos CR-03 que pueden conservarse aunque el borrador esté incompleto."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator
import re


class ProfessorDraftInput(BaseModel):
    """Conservo los datos disponibles del profesor y permito completar el resto después."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str | None = Field(default=None, max_length=250)
    identity_card: str | None = Field(default=None, max_length=50)
    teaching_hours: Decimal | None = None
    credits_awarded: Decimal | None = None


class StudentDraftInput(BaseModel):
    """Conservo los datos disponibles del cursista sin bloquear un borrador incompleto."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str | None = Field(default=None, max_length=250)
    identity_card: str | None = Field(default=None, max_length=50)
    origin: str | None = Field(default=None, max_length=250)
    grade: str | None = Field(default=None, max_length=100)
    specialty: str | None = Field(default=None, max_length=250)


class ReportDraftInput(BaseModel):
    """Acepto datos generales, participantes y créditos tal como se revisan en el CR-03."""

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
    participants_count: int | None = None
    ruling: str | None = Field(default=None, max_length=250)
    professors: list[ProfessorDraftInput] = Field(default_factory=list)
    students: list[StudentDraftInput] = Field(default_factory=list)
    vice_director_name: str | None = Field(default=None, max_length=250)

    @field_validator("academic_year")
    @classmethod
    def validate_academic_year(cls, value: str | None) -> str | None:
        """Acepto un año de cuatro cifras o un intervalo de dos años consecutivos."""
        if value is None or value == "":
            return value
        if re.fullmatch(r"[0-9]{4}", value):
            return value
        match = re.fullmatch(r"[0-9]{4}-[0-9]{4}", value)
        if not match or int(value.split("-")[1]) != int(value.split("-")[0]) + 1:
            raise ValueError("El curso académico debe contener un año de cuatro cifras o dos años consecutivos separados por un guion.")
        return value
