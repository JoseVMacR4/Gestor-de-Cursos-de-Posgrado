"""Pruebo el ciclo de vida desktop sin abrir una ventana real."""

from typing import Any

import pytest

from backend.src.core.desktop import run_desktop


class FakeServer:
    """Simulo el servidor local y registro las llamadas realizadas."""

    def __init__(self, events: list[str]) -> None:
        self.events = events

    def start(self) -> str:
        """Simulo el inicio de la API y devuelvo su dirección local."""
        self.events.append("server.start")
        return "http://127.0.0.1:43210"

    def stop(self) -> None:
        """Simulo el cierre del servidor."""
        self.events.append("server.stop")


class FakeWebview:
    """Simulo las funciones de pywebview utilizadas por la aplicación."""

    def __init__(self, events: list[str]) -> None:
        self.events = events
        self.window_args: tuple[Any, ...] | None = None

    def create_window(self, *args: Any) -> None:
        """Registro la ventana solicitada sin crear una GUI real."""
        self.window_args = args
        self.events.append("webview.create_window")

    def start(self) -> None:
        """Simulo el ciclo de vida bloqueante de pywebview."""
        self.events.append("webview.start")


def test_desktop_starts_server_before_window_and_stops_after_window() -> None:
    """Verifico el orden de inicio y cierre de los componentes."""

    events: list[str] = []
    server = FakeServer(events)
    webview = FakeWebview(events)

    run_desktop(server=server, webview_module=webview)

    assert events == [
        "server.start",
        "webview.create_window",
        "webview.start",
        "server.stop",
    ]
    assert webview.window_args == (
        "Gestor de Cursos de Posgrado",
        "http://127.0.0.1:43210",
    )


def test_desktop_uses_custom_window_title() -> None:
    """Verifico que se pueda personalizar el título de la ventana."""

    events: list[str] = []
    webview = FakeWebview(events)

    run_desktop(
        server=FakeServer(events),
        webview_module=webview,
        window_title="Ventana de prueba",
    )

    assert webview.window_args == (
        "Ventana de prueba",
        "http://127.0.0.1:43210",
    )


def test_desktop_stops_server_if_window_creation_fails() -> None:
    """Garantizo que la API se detenga si no se puede crear la ventana."""

    events: list[str] = []
    server = FakeServer(events)

    class BrokenWebview(FakeWebview):
        """Simulo un error al crear la ventana desktop."""

        def create_window(self, *args: Any) -> None:
            """Provoco el error que podría producir pywebview."""
            events.append("webview.create_window")
            raise RuntimeError("No se pudo crear la ventana.")

    with pytest.raises(RuntimeError, match="No se pudo crear la ventana"):
        run_desktop(server=server, webview_module=BrokenWebview(events))

    assert events == [
        "server.start",
        "webview.create_window",
        "server.stop",
    ]


def test_desktop_stops_server_if_webview_start_fails() -> None:
    """Garantizo que la API se detenga si pywebview falla al arrancar."""

    events: list[str] = []
    server = FakeServer(events)

    class BrokenWebview(FakeWebview):
        """Simulo un error durante el inicio del ciclo gráfico."""

        def start(self) -> None:
            """Provoco un fallo durante el arranque de pywebview."""
            events.append("webview.start")
            raise RuntimeError("Falló pywebview.")

    with pytest.raises(RuntimeError, match="Falló pywebview"):
        run_desktop(server=server, webview_module=BrokenWebview(events))

    assert events == [
        "server.start",
        "webview.create_window",
        "webview.start",
        "server.stop",
    ]


def test_desktop_stops_server_if_server_start_fails() -> None:
    """Compruebo que el cierre se intenta incluso si el servidor falla al iniciar."""

    events: list[str] = []

    class BrokenServer(FakeServer):
        """Simulo un error durante el arranque del backend."""

        def start(self) -> str:
            """Provoco un fallo antes de que la API esté disponible."""
            events.append("server.start")
            raise RuntimeError("Falló el servidor.")

    with pytest.raises(RuntimeError, match="Falló el servidor"):
        run_desktop(server=BrokenServer(events), webview_module=FakeWebview(events))

    assert events == ["server.start", "server.stop"]
