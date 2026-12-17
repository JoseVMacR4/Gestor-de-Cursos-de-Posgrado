"""Defino los profesores y cursistas que integran cada informe."""

from decimal import Decimal

from sqlalchemy import (
    CheckConstraint, ForeignKey, Integer, Numeric, String, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class ReportPerson(Base):
    """Represento una persona y su correlativo impreso dentro de un informe."""

    __tablename__ = "report_persons"
    __table_args__ = (
        UniqueConstraint("report_id", "sequence_number", name="uq_report_persons_sequence"),
        # Esta clave única permite que la asignación valide informe y persona juntos.
        UniqueConstraint("report_id", "id", name="uq_report_persons_report_id_id"),
        CheckConstraint(
            "person_type IN ('PROFESSOR', 'STUDENT')",
            name="ck_report_persons_type",
        ),
        CheckConstraint("sequence_number > 0", name="ck_report_persons_sequence_positive"),
        # En DRAFT permito completar progresivamente los datos propios de cada tipo.
        # Los campos que no corresponden al tipo de persona siempre deben quedar nulos.
        # La obligatoriedad de los datos académicos se validará al registrar el informe.
        CheckConstraint(
            "(person_type = 'PROFESSOR' "
            "AND origin IS NULL AND grade IS NULL AND specialty IS NULL) "
            "OR "
            "(person_type = 'STUDENT' "
            "AND teaching_hours IS NULL AND credits_awarded IS NULL)",
            name="ck_report_persons_fields_by_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False)
    person_type: Mapped[str] = mapped_column(String(20), nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(250), nullable=True)
    identity_card: Mapped[str | None] = mapped_column(String(50), nullable=True)
    teaching_hours: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    credits_awarded: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    origin: Mapped[str | None] = mapped_column(String(250), nullable=True)
    grade: Mapped[str | None] = mapped_column(String(100), nullable=True)
    specialty: Mapped[str | None] = mapped_column(String(250), nullable=True)

    # El informe organiza las personas y cada persona puede tener una asignación.
    report: Mapped["Report"] = relationship(back_populates="persons")
    # Consulto la asignación física sin administrar sus claves foráneas compartidas.
    folio_entry: Mapped["FolioEntry | None"] = relationship(
        back_populates="person",
        viewonly=True,
    )
