"""Defino las dependencias compartidas por los endpoints de la API."""

from collections.abc import Generator

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.src.core.database import get_session
from backend.src.models import User


def get_db_session(request: Request) -> Generator[Session, None, None]:
    """Entrego una sesión SQLAlchemy y garantizo su cierre al finalizar."""

    # Recupero la fábrica que se prepara durante el inicio de FastAPI.
    session_factory = request.app.state.session_factory

    # Reutilizo el mecanismo de SYS-01 para cerrar siempre la sesión.
    yield from get_session(session_factory)


def get_current_user(
    request: Request,
    session: Session = Depends(get_db_session),
) -> User | None:
    """Recupero la cuenta asociada a la cookie de sesión local."""

    # Obtengo el identificador de sesión sin exponerlo al frontend.
    session_token = request.cookies.get("gestor_session")
    user_id = request.app.state.session_store.get_user_id(session_token)

    if user_id is None:
        return None

    # Compruebo que la cuenta asociada todavía exista en SQLite.
    return session.get(User, user_id)


def require_authenticated_user(
    user: User | None = Depends(get_current_user),
) -> User:
    """Exijo una sesión válida y una cuenta local activa."""

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida.",
        )

    return user
