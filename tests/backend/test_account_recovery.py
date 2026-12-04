"""Compruebo el restablecimiento seguro de las credenciales locales."""

import pytest
from sqlalchemy import select

from backend.src.models import Base, User
from backend.src.security.passwords import verify_password, verify_recovery_code
from backend.src.services.account_recovery import (
    InvalidRecoveryCodeError,
    recover_account,
)
from backend.src.services.account_setup import create_initial_account


def test_recovery_changes_password_and_rotates_single_use_code(
    engine, session_factory
):
    """Cambio la contraseña y sustituyo el código anterior por uno nuevo."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        user, original_code = create_initial_account(
            session, "admin", "clave-inicial"
        )

        recovered_user, new_code = recover_account(
            session, original_code, "clave-nueva-segura"
        )
        session.commit()

        stored_user = session.scalar(select(User).where(User.id == user.id))
        assert recovered_user.id == user.id
        assert verify_password(stored_user.password_hash, "clave-nueva-segura")
        assert not verify_password(stored_user.password_hash, "clave-inicial")
        assert not verify_recovery_code(
            stored_user.recovery_code_hash, original_code
        )
        assert verify_recovery_code(stored_user.recovery_code_hash, new_code)


def test_recovery_rejects_reused_or_invalid_code(engine, session_factory):
    """Impido reutilizar un código que ya fue sustituido."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        create_initial_account(session, "admin", "clave-inicial")
        with pytest.raises(InvalidRecoveryCodeError):
            recover_account(session, "codigo-incorrecto", "clave-nueva-segura")


def test_recovery_rejects_short_password_without_changing_credentials(
    engine, session_factory
):
    """Conservo las credenciales si la nueva contraseña no alcanza ocho caracteres."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        user, recovery_code = create_initial_account(
            session, "admin", "clave-inicial"
        )
        original_hash = user.password_hash
        original_recovery_hash = user.recovery_code_hash

        with pytest.raises(ValueError, match="8 caracteres"):
            recover_account(session, recovery_code, "1234567")

        session.rollback()
        stored_user = session.scalar(select(User).where(User.id == user.id))
        assert stored_user.password_hash == original_hash
        assert stored_user.recovery_code_hash == original_recovery_hash
