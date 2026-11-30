"""Compruebo que la API inicial responde correctamente."""

from fastapi.testclient import TestClient

from backend.src.api.app import create_app


def test_health_endpoint_returns_success():
    """Verifico que el endpoint de salud confirme la disponibilidad HTTP."""

    client = TestClient(create_app())

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
