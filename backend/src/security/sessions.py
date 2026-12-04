"""Gestiono las sesiones autenticadas mientras la aplicación permanece abierta."""

import hashlib
import secrets
from threading import Lock


class SessionStore:
    """Mantengo sesiones locales en memoria sin conservar sus identificadores originales."""

    def __init__(self) -> None:
        """Preparo el almacenamiento y su bloqueo para operaciones concurrentes."""
        self._sessions: dict[str, int] = {}
        self._lock = Lock()

    def create_session(self, user_id: int) -> str:
        """Genero un identificador aleatorio y guardo únicamente su hash."""
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        with self._lock:
            self._sessions[token_hash] = user_id

        return token

    def get_user_id(self, token: str | None) -> int | None:
        """Devuelvo el usuario asociado al identificador si la sesión existe."""
        if not token:
            return None

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        with self._lock:
            return self._sessions.get(token_hash)

    def revoke_session(self, token: str | None) -> bool:
        """Invalido una sesión y señalo si existía."""
        if not token:
            return False

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        with self._lock:
            return self._sessions.pop(token_hash, None) is not None

    def clear(self) -> None:
        """Destruyo todas las sesiones al cerrar la aplicación."""
        with self._lock:
            self._sessions.clear()
