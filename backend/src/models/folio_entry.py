"""Defino la asignación física de cada persona a una posición del libro."""

from sqlalchemy import (
    ForeignKey, ForeignKeyConstraint, Integer, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class FolioEntry(Base):
    """Vinculo un informe y una persona con una posición física irrepetible."""

    __tablename__ = "folio_entries"
    __table_args__ = (
        # La clave compuesta impide asignar una persona a un informe diferente.
        ForeignKeyConstraint(
            ["report_id", "report_person_id"],
            ["report_persons.report_id", "report_persons.id"],
            name="fk_folio_entries_report_person",
        ),
        UniqueConstraint("report_person_id", name="uq_folio_entries_person"),
        UniqueConstraint("folio_slot_id", name="uq_folio_entries_slot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False)
    report_person_id: Mapped[int] = mapped_column(Integer, nullable=False)
    folio_slot_id: Mapped[int] = mapped_column(ForeignKey("folio_slots.id"), nullable=False)

    # Las relaciones permiten recorrer la asignación hasta sus datos de origen.
    report: Mapped["Report"] = relationship(back_populates="entries")
    # La clave compuesta garantiza la pertenencia; esta relación solo consulta.
    person: Mapped["ReportPerson"] = relationship(
        back_populates="folio_entry",
        viewonly=True,
    )
    slot: Mapped["FolioSlot"] = relationship(back_populates="entry")
