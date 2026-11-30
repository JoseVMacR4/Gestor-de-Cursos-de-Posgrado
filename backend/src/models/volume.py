"""Defino los tomos que pertenecen a cada libro anual."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class Volume(Base):
    """Represento un tomo con numeración única dentro de su libro."""

    __tablename__ = "volumes"
    __table_args__ = (
        UniqueConstraint("book_id", "volume_number", name="uq_volumes_book_number"),
        CheckConstraint("volume_number > 0", name="ck_volumes_number_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    volume_number: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Mantengo accesibles el libro propietario y los folios del tomo.
    book: Mapped["Book"] = relationship(back_populates="volumes")
    folios: Mapped[list["Folio"]] = relationship(back_populates="volume")
