"""Limito temporalmente los intentos fallidos de autenticación local."""

from math import ceil
from threading import Lock
from collections.abc import Callable
from time import monotonic


class LoginAttemptLimiter:
    """Bloqueo nuevos intentos tras cinco fallos consecutivos."""

    def __init__(
        self,
        max_attempts: int = 5,
        block_seconds: int = 60,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        """Preparo el contador y el reloj utilizado para medir bloqueos."""
        self.max_attempts = max_attempts
        self.block_seconds = block_seconds
        self._clock = clock
        self._failures = 0
        self._blocked_until = 0.0
        self._lock = Lock()

    def remaining_block_seconds(self) -> int:
        """Indico cuántos segundos quedan antes de permitir otro intento."""
        with self._lock:
            if self._blocked_until == 0.0:
                return 0

            remaining = self._blocked_until - self._clock()
            if remaining <= 0:
                self._blocked_until = 0.0
                self._failures = 0
                return 0
            return ceil(remaining)

    def register_failure(self) -> None:
        """Sumo un fallo y activo el bloqueo al alcanzar el límite."""
        with self._lock:
            if self._blocked_until > self._clock():
                return
            self._failures += 1
            if self._failures >= self.max_attempts:
                self._blocked_until = self._clock() + self.block_seconds
                self._failures = 0

    def register_success(self) -> None:
        """Reinicio los fallos consecutivos después de autenticar."""
        with self._lock:
            self._failures = 0
            self._blocked_until = 0.0
