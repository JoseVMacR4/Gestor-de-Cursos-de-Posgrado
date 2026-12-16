"""Defino los datos corregidos que se guardan como borrador CR-03."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


def _complete_credits(hours: Decimal) -> Decimal:
    """Calculo únicamente los créditos completos acumulados en bloques de 30 horas."""
    return Decimal(int(hours // Decimal("30")))


class ProfessorDraftInput(BaseModel):
    """Valido una fila de profesor y derivo sus créditos desde las horas impartidas."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=250)
    identity_card: str = Field(pattern=r"^\d{11}$")
    teaching_hours: Decimal = Field(ge=0)
    credits_awarded: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def calculate_professor_credits(self):
        """No permito que los créditos escritos contradigan las horas impartidas."""
        self.credits_awarded = _complete_credits(self.teaching_hours)
        return self


class StudentDraftInput(BaseModel):
    """Valido una fila de cursista y conservo su carné como texto."""

    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=250)
    identity_card: str = Field(pattern=r"^\d{11}$")
    origin: str = Field(min_length=1, max_length=250)
    grade: str = Field(min_length=1, max_length=100)
    specialty: str = Field(min_length=1, max_length=250)


class ReportDraftInput(BaseModel):
    """Acepto datos generales pendientes y personas revisadas por el usuario."""

    model_config = ConfigDict(str_strip_whitespace=True)
    academic_year: str | None = Field(default=None, max_length=50)
    activity_type: str | None = Field(default=None, max_length=150)
    title: str | None = Field(default=None, max_length=500)
    executing_cems: str | None = Field(default=None, max_length=250)
    venue: str | None = Field(default=None, max_length=250)
    execution_level: str | None = Field(default=None, max_length=150)
    teaching_hours: Decimal | None = Field(default=None, ge=0)
    start_date: date | None = None
    end_date: date | None = None
    student_credits: Decimal | None = Field(default=None, ge=0)
    ruling: str | None = Field(default=None, max_length=250)
    professors: list[ProfessorDraftInput] = Field(min_length=1)
    students: list[StudentDraftInput] = Field(default_factory=list)
    vice_director_name: str | None = Field(default=None, max_length=250)

    @model_validator(mode="after")
    def calculate_student_credits(self):
        """Derivo los créditos para cursistas de las horas totales de la actividad."""
        if self.teaching_hours is not None:
            self.student_credits = _complete_credits(self.teaching_hours)
        return self
