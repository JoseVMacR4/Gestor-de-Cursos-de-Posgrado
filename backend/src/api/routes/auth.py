"""Publico los endpoints locales para crear, iniciar y cerrar sesiones."""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.src.api.dependencies import get_db_session, require_authenticated_user
from backend.src.models import AuditLog, User
from backend.src.security.passwords import hash_password, verify_password
from backend.src.services.account_setup import (
    AccountAlreadyExistsError,
    create_initial_account,
)
from backend.src.services.account_recovery import (
    InvalidRecoveryCodeError,
    recover_account,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_COOKIE_NAME = "gestor_session"
AUTHENTICATION_ERROR = "Usuario o contraseña incorrectos."


class CredentialsRequest(BaseModel):
    """Defino los datos que recibe el inicio de sesión."""

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(max_length=1024)


class InitialAccountRequest(CredentialsRequest):
    """Defino los datos necesarios para crear la cuenta local."""


class AccountRecoveryRequest(BaseModel):
    """Defino el código y la nueva contraseña para recuperar la cuenta."""

    recovery_code: str = Field(min_length=1, max_length=128)
    new_password: str = Field(max_length=1024)


class PasswordChangeRequest(BaseModel):
    """Defino las credenciales necesarias para cambiar la contraseña."""

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(max_length=1024)


def _set_session_cookie(response: Response, token: str) -> None:
    """Entrego el identificador de sesión en una cookie no accesible a JavaScript."""

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=False,
        samesite="strict",
        path="/",
    )


def _record_event(
    session: Session,
    event_type: str,
    username: str | None,
    user_id: int | None = None,
) -> None:
    """Guardo un evento de seguridad sin incluir contraseñas ni tokens."""

    session.add(
        AuditLog(
            user_id=user_id,
            event_type=event_type,
            username=username,
        )
    )


@router.get("/status")
def get_auth_status(
    request: Request,
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, str | bool | None]:
    """Indico si falta crear la cuenta o existe una sesión autenticada."""

    user = session.scalar(select(User).limit(1))
    if user is None:
        return {
            "setup_required": True,
            "authenticated": False,
            "username": None,
        }

    token = request.cookies.get(SESSION_COOKIE_NAME)
    session_user_id = request.app.state.session_store.get_user_id(token)
    authenticated = (
        session_user_id == user.id and user.is_active
    )

    return {
        "setup_required": False,
        "authenticated": authenticated,
        "username": user.username if authenticated else None,
    }


@router.post("/setup", status_code=status.HTTP_201_CREATED)
def setup_initial_account(
    payload: InitialAccountRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, str]:
    """Creo la única cuenta local y comienzo su primera sesión."""

    try:
        user, recovery_code = create_initial_account(
            session,
            payload.username,
            payload.password,
        )
    except AccountAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La cuenta administradora local ya está creada.",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error
    except IntegrityError as error:
        # El trigger de SQLite también protege frente a dos altas simultáneas.
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La cuenta administradora local ya está creada.",
        ) from error

    _record_event(session, "account_created", user.username, user.id)
    session.commit()

    token = request.app.state.session_store.create_session(user.id)
    _set_session_cookie(response, token)

    # El código original solo se entrega en esta respuesta.
    return {
        "username": user.username,
        "recovery_code": recovery_code,
    }


@router.post("/login")
def login(
    payload: CredentialsRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, str | bool]:
    """Valido las credenciales y creo una sesión local temporal."""

    limiter = request.app.state.login_limiter
    remaining = limiter.remaining_block_seconds()
    if remaining:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos. Inténtalo de nuevo más tarde.",
            headers={"Retry-After": str(remaining)},
        )

    user = session.scalar(
        select(User).where(User.username == payload.username.strip())
    )
    password_valid = (
        verify_password(user.password_hash, payload.password)
        if user is not None
        else False
    )

    if user is None or not password_valid or not user.is_active:
        limiter.register_failure()
        _record_event(session, "login_failed", payload.username.strip())
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=AUTHENTICATION_ERROR,
        )

    limiter.register_success()
    user.last_login_at = datetime.now(timezone.utc)
    token = request.app.state.session_store.create_session(user.id)
    _set_session_cookie(response, token)

    _record_event(session, "login_succeeded", user.username, user.id)
    session.commit()

    return {
        "authenticated": True,
        "username": user.username,
    }


@router.post("/change-password")
def change_local_password(
    payload: PasswordChangeRequest,
    user: Annotated[User, Depends(require_authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, str]:
    """Cambio la contraseña de la cuenta después de verificar la actual."""

    if not verify_password(user.password_hash, payload.current_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La contraseña actual es incorrecta.",
        )

    if verify_password(user.password_hash, payload.new_password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La nueva contraseña debe ser distinta de la actual.",
        )

    try:
        user.password_hash = hash_password(payload.new_password)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    _record_event(session, "password_changed", user.username, user.id)
    session.commit()

    return {"message": "La contraseña se cambió correctamente."}


@router.post("/recover")
def recover_local_account(
    payload: AccountRecoveryRequest,
    request: Request,
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, str]:
    """Restablezco la contraseña y entrego un código de recuperación nuevo."""

    limiter = request.app.state.recovery_limiter
    remaining = limiter.remaining_block_seconds()
    if remaining:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos de recuperación. Inténtalo más tarde.",
            headers={"Retry-After": str(remaining)},
        )

    try:
        user, new_recovery_code = recover_account(
            session,
            payload.recovery_code,
            payload.new_password,
        )
    except InvalidRecoveryCodeError as error:
        limiter.register_failure()
        _record_event(session, "recovery_failed", None)
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se pudo recuperar la cuenta con los datos proporcionados.",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    _record_event(session, "password_recovered", user.username, user.id)
    session.commit()

    # Cierro todas las sesiones para exigir autenticación con la nueva contraseña.
    request.app.state.session_store.clear()
    limiter.register_success()

    # El código nuevo solo se entrega en esta respuesta.
    return {
        "message": "La contraseña se actualizó correctamente.",
        "recovery_code": new_recovery_code,
    }


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    """Invalido la sesión actual y elimino su cookie del navegador."""

    token = request.cookies.get(SESSION_COOKIE_NAME)
    user_id = request.app.state.session_store.get_user_id(token)

    if token:
        request.app.state.session_store.revoke_session(token)

    if user_id is not None:
        user = session.get(User, user_id)
        _record_event(
            session,
            "logout",
            user.username if user is not None else None,
            user_id,
        )
        session.commit()

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=False,
        samesite="strict",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
