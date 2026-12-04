"""Compruebo la validación y protección criptográfica de credenciales."""

from backend.src.security.passwords import (
    hash_password,
    hash_recovery_code,
    validate_password,
    verify_password,
    verify_recovery_code,
)


def test_password_requires_at_least_eight_characters():
    """Rechazo contraseñas que no alcanzan los ocho caracteres."""
    try:
        validate_password("1234567")
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó una contraseña de siete caracteres.")


def test_password_with_eight_characters_is_accepted():
    """Acepto una contraseña que cumple la longitud mínima aprobada."""
    validate_password("12345678")


def test_password_is_stored_as_argon2id_hash():
    """Verifico que la contraseña se transforme en un hash Argon2id."""
    password_hash = hash_password("contraseña-segura")

    assert password_hash.startswith("$argon2id$")
    assert password_hash != "contraseña-segura"
    assert verify_password(password_hash, "contraseña-segura")
    assert not verify_password(password_hash, "otra-contraseña")


def test_recovery_code_is_stored_as_argon2id_hash():
    """Compruebo que el código de recuperación tampoco se guarde en texto plano."""
    recovery_code = "codigo-aleatorio-de-prueba"
    recovery_hash = hash_recovery_code(recovery_code)

    assert recovery_hash.startswith("$argon2id$")
    assert recovery_hash != recovery_code
    assert verify_recovery_code(recovery_hash, recovery_code)
    assert not verify_recovery_code(recovery_hash, "codigo-incorrecto")
