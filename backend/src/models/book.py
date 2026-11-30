"""Defino los libros anuales donde se organizan los tomos y los informes."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.models.base import Base


class Book(Base):
    """Represento un libro y garantizo que cada año tenga un único libro."""

    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    year: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Desde el libro puedo consultar sus tomos y los informes asociados.
    volumes: Mapped[list["Volume"]] = relationship(back_populates="book")
    reports: Mapped[list["Report"]] = relationship(back_populates="book")
