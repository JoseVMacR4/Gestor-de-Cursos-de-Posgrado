"""Compruebo el bloqueo temporal de intentos de autenticación."""

from backend.src.security.login_limiter import LoginAttemptLimiter


def test_limiter_blocks_after_five_consecutive_failures():
    """Activo el bloqueo al alcanzar cinco intentos fallidos."""
    now = [100.0]
    limiter = LoginAttemptLimiter(clock=lambda: now[0])

    for _ in range(4):
        limiter.register_failure()

    assert limiter.remaining_block_seconds() == 0

    limiter.register_failure()

    assert limiter.remaining_block_seconds() == 60


def test_limiter_allows_attempts_after_sixty_seconds():
    """Permito nuevos intentos cuando termina el bloqueo."""
    now = [100.0]
    limiter = LoginAttemptLimiter(clock=lambda: now[0])

    for _ in range(5):
        limiter.register_failure()

    now[0] += 60

    assert limiter.remaining_block_seconds() == 0


def test_success_resets_consecutive_failures():
    """Reinicio el contador cuando la autenticación es correcta."""
    now = [100.0]
    limiter = LoginAttemptLimiter(clock=lambda: now[0])

    for _ in range(4):
        limiter.register_failure()

    limiter.register_success()

    for _ in range(4):
        limiter.register_failure()

    assert limiter.remaining_block_seconds() == 0


def test_failure_during_block_does_not_extend_it():
    """No prolongó el bloqueo por peticiones que llegan mientras está activo."""
    now = [100.0]
    limiter = LoginAttemptLimiter(clock=lambda: now[0])

    for _ in range(5):
        limiter.register_failure()

    limiter.register_failure()
    now[0] += 20

    assert limiter.remaining_block_seconds() == 40
