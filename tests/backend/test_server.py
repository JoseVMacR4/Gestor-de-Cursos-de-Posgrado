"""Compruebo el inicio y el cierre del servidor HTTP local."""

from pathlib import Path
from urllib.request import urlopen

from backend.src.api.app import create_app
from backend.src.core.server import LocalApiServer


def test_local_server_starts_on_loopback_and_serves_health(
    tmp_path: Path,
):
    """Verifico que Uvicorn utilice un puerto libre y responda correctamente."""

    # Utilizo una base temporal para no modificar los datos de la aplicación.
    app = create_app(database_path=tmp_path / "server.db")
    server = LocalApiServer(app)

    try:
        # Inicio el servidor y recupero su dirección local.
        server_url = server.start()

        assert server.host == "127.0.0.1"
        assert server.port is not None
        assert server_url == f"http://127.0.0.1:{server.port}"

        # Compruebo que el endpoint de salud responda mediante HTTP real.
        with urlopen(f"{server_url}/api/health", timeout=3) as response:
            assert response.status == 200
            assert response.read() == b'{"status":"ok"}'

    finally:
        # Garantizo que el servidor se cierre incluso si falla una aserción.
        server.stop()

    assert server._thread is None


def test_local_server_rejects_a_second_start(tmp_path: Path):
    """Evito iniciar dos veces el mismo administrador de servidor."""

    app = create_app(database_path=tmp_path / "server-twice.db")
    server = LocalApiServer(app)

    try:
        server.start()

        try:
            server.start()
            assert False, "El segundo inicio debería ser rechazado."
        except RuntimeError as error:
            assert "ya fue iniciado" in str(error)

    finally:
        server.stop()
