"""Compruebo el filtro de host y origen de la API local."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.src.api.app import create_app


def _create_client(tmp_path: Path) -> TestClient:
    """Preparo un cliente que simula el origen local de la aplicación."""

    app = create_app(database_path=tmp_path / "local-guard.db")
    return TestClient(app, base_url="http://127.0.0.1:80")


def test_health_accepts_local_host_without_origin(tmp_path: Path):
    """Permito peticiones locales que no incluyen la cabecera Origin."""

    with _create_client(tmp_path) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_accepts_the_exact_local_origin(tmp_path: Path):
    """Permito el origen HTTP local con el puerto activo."""

    with _create_client(tmp_path) as client:
        response = client.get(
            "/api/health",
            headers={"origin": "http://127.0.0.1:80"},
        )

    assert response.status_code == 200


def test_health_rejects_an_external_host(tmp_path: Path):
    """Rechazo peticiones cuyo encabezado Host no apunta al servidor local."""

    with _create_client(tmp_path) as client:
        response = client.get(
            "/api/health",
            headers={"host": "example.com:80"},
        )

    assert response.status_code == 403
    assert response.json() == {"detail": "Origen o host no permitido."}


def test_health_rejects_an_external_origin(tmp_path: Path):
    """Rechazo peticiones iniciadas desde un origen externo."""

    with _create_client(tmp_path) as client:
        response = client.get(
            "/api/health",
            headers={"origin": "https://example.com"},
        )

    assert response.status_code == 403
    assert response.json() == {"detail": "Origen o host no permitido."}


def test_health_rejects_an_origin_with_a_different_port(tmp_path: Path):
    """Rechazo orígenes locales que no utilizan el puerto de la API."""

    with _create_client(tmp_path) as client:
        response = client.get(
            "/api/health",
            headers={"origin": "http://127.0.0.1:81"},
        )

    assert response.status_code == 403
