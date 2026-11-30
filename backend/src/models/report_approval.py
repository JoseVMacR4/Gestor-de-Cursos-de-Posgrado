"""Defino el visto bueno y las referencias locales de las firmas del informe."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class ReportApproval(Base):
    """Represento la aprobación asociada como máximo una vez a cada informe."""

    __tablename__ = "report_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id"), unique=True, nullable=False
    )
    vice_director_name: Mapped[str | None] = mapped_column(String(250), nullable=True)
    vice_director_signature_ref: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    coordinator_signature_ref: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    # El nombre del coordinador se obtiene del primer profesor del informe.
    report: Mapped["Report"] = relationship(back_populates="approval")
