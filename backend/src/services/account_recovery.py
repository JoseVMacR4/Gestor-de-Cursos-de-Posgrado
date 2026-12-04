"""Restablezco la contraseña usando el código local de recuperación."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.models import User
from backend.src.security.passwords import (
    hash_password,
    hash_recovery_code,
    verify_recovery_code,
)


class InvalidRecoveryCodeError(ValueError):
    """Indico que el código de recuperación no es válido."""


def recover_account(
    session: Session,
    recovery_code: str,
    new_password: str,
) -> tuple[User, str]:
    """Cambio la contraseña y roto el código dentro de la transacción actual."""

    user = session.scalar(select(User).limit(1))
    if (
        user is None
        or not user.is_active
        or user.recovery_code_hash is None
        or not verify_recovery_code(user.recovery_code_hash, recovery_code)
    ):
        raise InvalidRecoveryCodeError("El código de recuperación no es válido.")

    # Valido la contraseña antes de modificar la cuenta.
    new_password_hash = hash_password(new_password)

    # Genero un código nuevo; el anterior queda invalidado al guardar este hash.
    new_recovery_code = secrets.token_urlsafe(32)
    user.password_hash = new_password_hash
    user.recovery_code_hash = hash_recovery_code(new_recovery_code)

    # Fuerzo la escritura para detectar errores antes de responder al usuario.
    session.flush()
    return user, new_recovery_code
