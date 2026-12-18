"""Defino los lados físicos de los 100 folios numerados de cada tomo."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class Folio(Base):
    """Represento un lado físico interno 1..200; los números pares son vueltas."""

    __tablename__ = "folios"
    __table_args__ = (
        UniqueConstraint("volume_id", "folio_number", name="uq_folios_volume_number"),
        CheckConstraint(
            "folio_number BETWEEN 1 AND 200",
            name="ck_folios_number_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    volume_id: Mapped[int] = mapped_column(ForeignKey("volumes.id"), nullable=False)
    folio_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relaciono cada folio con su tomo y sus 25 posiciones físicas.
    volume: Mapped["Volume"] = relationship(back_populates="folios")
    slots: Mapped[list["FolioSlot"]] = relationship(back_populates="folio")
