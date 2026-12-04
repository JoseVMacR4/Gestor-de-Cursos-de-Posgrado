"""Compruebo los endpoints de creación de cuenta y autenticación local."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.src.api.app import create_app
from backend.src.models import AuditLog, User


def _create_app(tmp_path: Path):
    """Preparo una aplicación con una base SQLite aislada."""
    return create_app(database_path=tmp_path / "auth.db")


def test_status_requires_initial_setup_when_no_account_exists(tmp_path: Path):
    """Indico que debe crearse la cuenta en una instalación nueva."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.get("/api/auth/status")

    assert response.status_code == 200
    assert response.json() == {
        "setup_required": True,
        "authenticated": False,
        "username": None,
    }


def test_setup_creates_account_recovery_code_and_session(tmp_path: Path):
    """Creo la cuenta única y entrego el código de recuperación una vez."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.post(
            "/api/auth/setup",
            json={
                "username": " administrador ",
                "password": "clave-de-ocho",
            },
        )

        assert response.status_code == 201
        assert response.json()["username"] == "administrador"
        recovery_code = response.json()["recovery_code"]
        assert len(recovery_code) >= 40

        cookie = response.headers["set-cookie"].lower()
        assert "gestor_session=" in cookie
        assert "httponly" in cookie
        assert "samesite=strict" in cookie
        assert "path=/" in cookie

        status_response = client.get("/api/auth/status")
        assert status_response.json() == {
            "setup_required": False,
            "authenticated": True,
            "username": "administrador",
        }

        duplicate = client.post(
            "/api/auth/setup",
            json={
                "username": "otro",
                "password": "otra-clave-segura",
            },
        )

        assert duplicate.status_code == 409

        with app.state.session_factory() as session:
            events = session.scalars(select(AuditLog)).all()
            assert [event.event_type for event in events] == ["account_created"]
            assert session.scalar(select(User.username)) == "administrador"


def test_login_accepts_valid_credentials_and_records_event(tmp_path: Path):
    """Inicio sesión con las credenciales correctas y registro el acceso."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        setup = client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-de-ocho"},
        )
        assert setup.status_code == 201

        client.cookies.clear()
        response = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "clave-de-ocho"},
        )

        assert response.status_code == 200
        assert response.json() == {
            "authenticated": True,
            "username": "admin",
        }
        assert "httponly" in response.headers["set-cookie"].lower()

        with app.state.session_factory() as session:
            events = session.scalars(
                select(AuditLog).order_by(AuditLog.id)
            ).all()

        assert [event.event_type for event in events] == [
            "account_created",
            "login_succeeded",
        ]


def test_login_uses_generic_error_and_blocks_after_five_failures(tmp_path: Path):
    """No revelo qué credencial falló y bloqueo tras cinco intentos."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        setup = client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-de-ocho"},
        )
        assert setup.status_code == 201
        client.cookies.clear()

        for _ in range(5):
            response = client.post(
                "/api/auth/login",
                json={"username": "admin", "password": "incorrecta"},
            )
            assert response.status_code == 401
            assert response.json() == {
                "detail": "Usuario o contraseña incorrectos."
            }

        blocked = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "clave-de-ocho"},
        )

        assert blocked.status_code == 429
        assert blocked.headers["retry-after"] == "60"


def test_logout_revokes_session_and_removes_cookie(tmp_path: Path):
    """Cierro sesión y compruebo que deja de autenticar las peticiones."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        setup = client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-de-ocho"},
        )
        assert setup.status_code == 201

        logout_response = client.post("/api/auth/logout")

        assert logout_response.status_code == 204
        assert "gestor_session" in logout_response.headers["set-cookie"].lower()

        status_response = client.get("/api/auth/status")
        assert status_response.json() == {
            "setup_required": False,
            "authenticated": False,
            "username": None,
        }

        # Repetir el cierre es seguro y vuelve a limpiar la cookie.
        assert client.post("/api/auth/logout").status_code == 204


def test_login_rejects_inactive_account(tmp_path: Path):
    """No permito iniciar sesión con una cuenta desactivada."""
    app = _create_app(tmp_path)

    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        client.post(
            "/api/auth/setup",
            json={"username": "admin", "password": "clave-de-ocho"},
        )
        client.cookies.clear()

        with app.state.session_factory() as session:
            user = session.scalar(select(User))
            user.is_active = False
            session.commit()

        response = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "clave-de-ocho"},
        )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Usuario o contraseña incorrectos."
    }
