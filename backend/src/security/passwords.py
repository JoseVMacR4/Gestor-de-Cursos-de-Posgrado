"""Gestiono la validación y los hashes de contraseñas y códigos locales."""

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# Configuro Argon2id explícitamente para proteger las credenciales locales.
_password_hasher = PasswordHasher(type=Type.ID)


def validate_password(password: str) -> None:
    """Exijo una contraseña de al menos ocho caracteres."""
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")


def hash_password(password: str) -> str:
    """Valido y genero el hash Argon2id de una contraseña."""
    validate_password(password)
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Compruebo una contraseña sin revelar errores internos del hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False


def hash_recovery_code(recovery_code: str) -> str:
    """Genero un hash Argon2id para el código de recuperación."""
    return _password_hasher.hash(recovery_code)


def verify_recovery_code(recovery_code_hash: str, recovery_code: str) -> bool:
    """Compruebo el código de recuperación almacenado."""
    try:
        return _password_hasher.verify(recovery_code_hash, recovery_code)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False
