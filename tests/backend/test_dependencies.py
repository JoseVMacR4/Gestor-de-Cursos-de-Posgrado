"""Compruebo las dependencias que protegen las rutas de la API."""

from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend.src.api.app import create_app
from backend.src.api.dependencies import require_authenticated_user
from backend.src.models import User


def _create_app_with_protected_route(database_path: Path) -> FastAPI:
    """Preparo una aplicación de prueba con una ruta autenticada."""

    app = create_app(database_path=database_path)

    @app.get("/api/test-protected")
    def read_protected_resource(
        user: User = Depends(require_authenticated_user),
    ) -> dict[str, int]:
        """Devuelvo el identificador de la cuenta autenticada."""
        return {"user_id": user.id}

    return app


def _create_user(session_factory, is_active: bool = True) -> User:
    """Creo una cuenta de prueba en la base de datos de la aplicación."""

    with session_factory() as session:
        user = User(
            username="administrador",
            password_hash="hash-de-prueba",
            is_active=is_active,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def test_protected_route_accepts_a_valid_session(tmp_path: Path):
    """Permito el acceso cuando la cookie identifica una cuenta activa."""

    app = _create_app_with_protected_route(tmp_path / "valid-session.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        user = _create_user(app.state.session_factory)
        token = app.state.session_store.create_session(user.id)
        client.cookies.set("gestor_session", token)

        response = client.get("/api/test-protected")

    assert response.status_code == 200
    assert response.json() == {"user_id": user.id}


def test_protected_route_rejects_a_request_without_cookie(tmp_path: Path):
    """Rechazo el acceso cuando la petición no incluye cookie de sesión."""

    app = _create_app_with_protected_route(tmp_path / "missing-cookie.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.get("/api/test-protected")

    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticación requerida."}


def test_protected_route_rejects_an_invalid_session_cookie(tmp_path: Path):
    """Rechazo identificadores de sesión que no reconoce el servidor."""

    app = _create_app_with_protected_route(tmp_path / "invalid-cookie.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        client.cookies.set("gestor_session", "sesion-inexistente")
        response = client.get("/api/test-protected")

    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticación requerida."}


def test_protected_route_rejects_an_inactive_user(tmp_path: Path):
    """Impido el acceso si la cuenta asociada a la sesión está desactivada."""

    app = _create_app_with_protected_route(tmp_path / "inactive-user.db")

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        user = _create_user(app.state.session_factory, is_active=False)
        token = app.state.session_store.create_session(user.id)
        client.cookies.set("gestor_session", token)

        response = client.get("/api/test-protected")

    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticación requerida."}
