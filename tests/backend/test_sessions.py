"""Compruebo el ciclo de vida de las sesiones locales en memoria."""

from backend.src.security.sessions import SessionStore


def test_session_can_be_created_and_resolved():
    """Verifico que una sesión nueva permita recuperar su usuario."""
    sessions = SessionStore()

    token = sessions.create_session(7)

    assert token
    assert sessions.get_user_id(token) == 7


def test_each_session_receives_a_different_identifier():
    """Compruebo que dos sesiones no compartan el mismo identificador."""
    sessions = SessionStore()

    first_token = sessions.create_session(7)
    second_token = sessions.create_session(7)

    assert first_token != second_token
    assert sessions.get_user_id(first_token) == 7
    assert sessions.get_user_id(second_token) == 7


def test_unknown_identifier_does_not_resolve_a_user():
    """Rechazo identificadores que no pertenecen a una sesión registrada."""
    sessions = SessionStore()

    assert sessions.get_user_id("identificador-inexistente") is None


def test_revoking_a_session_invalidates_only_that_session():
    """Invalido una sesión sin afectar a las demás."""
    sessions = SessionStore()
    first_token = sessions.create_session(7)
    second_token = sessions.create_session(8)

    assert sessions.revoke_session(first_token) is True
    assert sessions.get_user_id(first_token) is None
    assert sessions.get_user_id(second_token) == 8
    assert sessions.revoke_session(first_token) is False


def test_clear_destroys_all_sessions():
    """Compruebo que el cierre de la aplicación elimine todas las sesiones."""
    sessions = SessionStore()
    first_token = sessions.create_session(7)
    second_token = sessions.create_session(8)

    sessions.clear()

    assert sessions.get_user_id(first_token) is None
    assert sessions.get_user_id(second_token) is None


def test_empty_or_missing_identifiers_are_rejected():
    """Rechazo identificadores vacíos o ausentes sin provocar errores."""
    sessions = SessionStore()

    assert sessions.get_user_id("") is None
    assert sessions.get_user_id(None) is None
    assert sessions.revoke_session("") is False
    assert sessions.revoke_session(None) is False
