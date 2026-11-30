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
        CheckConstraint("end_date >= start_date", name="ck_reports_date_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(50), nullable=False)
    activity_type: Mapped[str] = mapped_column(String(150), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    executing_cems: Mapped[str] = mapped_column(String(250), nullable=False)
    venue: Mapped[str] = mapped_column(String(250), nullable=False)
    execution_level: Mapped[str] = mapped_column(String(150), nullable=False)
    teaching_hours: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    student_credits: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    ruling: Mapped[str] = mapped_column(String(250), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    registered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Desde el informe accedo a su libro, personas, ubicaciones y visto bueno.
    book: Mapped["Book"] = relationship(back_populates="reports")
    persons: Mapped[list["ReportPerson"]] = relationship(back_populates="report")
    entries: Mapped[list["FolioEntry"]] = relationship(back_populates="report")
    approval: Mapped["ReportApproval | None"] = relationship(back_populates="report")
