"""Defino la clase base que comparten todos los modelos SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    # Centralizo aquí la metadata para que SQLAlchemy pueda descubrir las tablas.
    pass
