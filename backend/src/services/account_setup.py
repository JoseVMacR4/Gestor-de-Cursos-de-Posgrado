"""Preparo la única cuenta administradora durante el primer inicio."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.models import User
from backend.src.security.passwords import hash_password, hash_recovery_code


class AccountAlreadyExistsError(ValueError):
    """Indico que la cuenta local ya fue creada."""


def create_initial_account(
    session: Session,
    username: str,
    password: str,
) -> tuple[User, str]:
    """Creo la cuenta inicial y entrego el código de recuperación una sola vez."""
    normalized_username = username.strip()
    if not normalized_username:
        raise ValueError("El nombre de usuario no puede estar vacío.")
    if len(normalized_username) > 100:
        raise ValueError("El nombre de usuario no puede superar los 100 caracteres.")

    # Solo permito una cuenta local, independientemente del nombre elegido.
    existing_user = session.scalar(select(User.id).limit(1))
    if existing_user is not None:
        raise AccountAlreadyExistsError(
            "La cuenta administradora local ya está creada."
        )

    # Genero 32 bytes aleatorios y los codifico para facilitar su almacenamiento.
    recovery_code = secrets.token_urlsafe(32)

    user = User(
        username=normalized_username,
        password_hash=hash_password(password),
        recovery_code_hash=hash_recovery_code(recovery_code),
    )

    try:
        session.add(user)
        session.commit()
        session.refresh(user)
    except Exception:
        # Deshago la operación completa si la base de datos rechaza la cuenta.
        session.rollback()
        raise

    # El código original solo se devuelve en esta respuesta de creación.
    return user, recovery_code
