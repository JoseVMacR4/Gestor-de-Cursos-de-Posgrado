"""Defino las dependencias compartidas por los endpoints de la API."""

from collections.abc import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from backend.src.core.database import get_session


def get_db_session(request: Request) -> Generator[Session, None, None]:
    """Entrego una sesión SQLAlchemy y garantizo su cierre al finalizar."""

    # Recupero la fábrica que se prepara durante el inicio de FastAPI.
    session_factory = request.app.state.session_factory

    # Reutilizo el mecanismo de SYS-01 para cerrar siempre la sesión.
    yield from get_session(session_factory)
