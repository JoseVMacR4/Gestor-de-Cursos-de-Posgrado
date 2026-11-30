"""Defino las 25 posiciones físicas disponibles en cada folio."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class FolioSlot(Base):
    """Represento una posición física numerada del 1 al 25."""

    __tablename__ = "folio_slots"
    __table_args__ = (
        UniqueConstraint("folio_id", "slot_number", name="uq_folio_slots_folio_number"),
        CheckConstraint(
            "slot_number BETWEEN 1 AND 25",
            name="ck_folio_slots_number_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    folio_id: Mapped[int] = mapped_column(ForeignKey("folios.id"), nullable=False)
    slot_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # La posición conoce su folio y, si está ocupada, su asignación.
    folio: Mapped["Folio"] = relationship(back_populates="slots")
    entry: Mapped["FolioEntry | None"] = relationship(back_populates="slot")
