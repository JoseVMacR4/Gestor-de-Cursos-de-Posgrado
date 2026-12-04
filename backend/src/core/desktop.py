"""Coordino la API local y la ventana de escritorio de la aplicación."""

from typing import Any

from fastapi import FastAPI

from backend.src.api.app import create_app
from backend.src.core.server import LocalApiServer


def run_desktop(
    app: FastAPI | None = None,
    server: LocalApiServer | None = None,
    webview_module: Any | None = None,
    window_title: str = "Gestor de Cursos de Posgrado",
) -> None:
    """Inicio la API, abro la ventana y cierro el servidor al salir.

    Permito inyectar el servidor y el módulo webview para que las pruebas
    puedan comprobar el ciclo de vida sin abrir una ventana gráfica real.
    """

    # Reutilizo la aplicación o el servidor proporcionado, o creo los predeterminados.
    selected_app = app or create_app()
    selected_server = server or LocalApiServer(selected_app)

    # Importo pywebview solo cuando voy a ejecutar la aplicación desktop.
    # Así puedo probar este módulo en entornos sin interfaz gráfica instalada.
    if webview_module is None:
        import webview as webview_module

    try:
        # Inicio primero la API y recupero la dirección local que servirá la ventana.
        local_url = selected_server.start()

        # Creo la ventana apuntando al servidor local de la aplicación.
        webview_module.create_window(
            window_title,
            local_url,
        )

        # Mantengo el proceso principal ocupado hasta que se cierre la ventana.
        webview_module.start()
    finally:
        # Detengo la API aunque la ventana falle o se cierre inesperadamente.
        selected_server.stop()
