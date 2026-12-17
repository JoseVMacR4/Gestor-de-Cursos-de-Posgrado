"""Defino los datos generales de los informes finales CR-03."""

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class Report(Base):
    """Represento un informe y su estado de preparación o registro definitivo."""

    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint(
            "status IN ('DRAFT', 'REGISTERED')",
            name="ck_reports_status",
        ),
        # En borrador acepto datos pendientes; al registrar exijo todos los datos.
        CheckConstraint(
            "status != 'REGISTERED' OR ("
            "book_id IS NOT NULL "
            "AND academic_year IS NOT NULL AND length(trim(academic_year)) > 0 "
            "AND activity_type IS NOT NULL AND length(trim(activity_type)) > 0 "
            "AND title IS NOT NULL AND length(trim(title)) > 0 "
            "AND executing_cems IS NOT NULL AND length(trim(executing_cems)) > 0 "
            "AND venue IS NOT NULL AND length(trim(venue)) > 0 "
            "AND execution_level IS NOT NULL AND length(trim(execution_level)) > 0 "
            "AND teaching_hours IS NOT NULL "
            "AND start_date IS NOT NULL AND end_date IS NOT NULL "
            "AND student_credits IS NOT NULL "
            "AND ruling IS NOT NULL AND length(trim(ruling)) > 0"
            ")",
            name="ck_reports_registered_fields_required",
        ),
        CheckConstraint(
            "start_date IS NULL OR end_date IS NULL OR end_date >= start_date",
            name="ck_reports_date_order",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Un borrador puede existir antes de seleccionar el libro anual.
    book_id: Mapped[int | None] = mapped_column(
        ForeignKey("books.id"), nullable=True
    )
    academic_year: Mapped[str | None] = mapped_column(String(50), nullable=True)
    activity_type: Mapped[str | None] = mapped_column(String(150), nullable=True)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    executing_cems: Mapped[str | None] = mapped_column(String(250), nullable=True)
    venue: Mapped[str | None] = mapped_column(String(250), nullable=True)
    execution_level: Mapped[str | None] = mapped_column(String(150), nullable=True)
    teaching_hours: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    student_credits: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    participants_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ruling: Mapped[str | None] = mapped_column(String(250), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    registered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Desde el informe accedo a su libro, personas, ubicaciones y visto bueno.
    book: Mapped["Book | None"] = relationship(back_populates="reports")
    persons: Mapped[list["ReportPerson"]] = relationship(back_populates="report")
    entries: Mapped[list["FolioEntry"]] = relationship(back_populates="report")
    approval: Mapped["ReportApproval | None"] = relationship(back_populates="report")
