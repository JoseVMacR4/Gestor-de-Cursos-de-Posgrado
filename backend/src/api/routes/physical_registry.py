"""Expongo consultas de solo lectura del registro físico."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.src.api.dependencies import get_db_session, require_authenticated_user
from backend.src.models import User
from backend.src.services.physical_registry import get_physical_registry

router = APIRouter(prefix="/api/physical-registry", tags=["physical-registry"])


@router.get("/books")
def list_physical_books(
    _user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> list[dict]:
    """Consulto libros, tomos, folios y posiciones sin permitir cambios."""
    return get_physical_registry(session)
