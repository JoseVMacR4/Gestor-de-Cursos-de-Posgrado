"""Administro el inicio y el cierre del servidor HTTP local."""

import socket
import threading
import time

import uvicorn
from fastapi import FastAPI


class LocalApiServer:
    """Gestiono Uvicorn utilizando un puerto reservado previamente."""

    def __init__(
        self,
        app: FastAPI,
        startup_timeout: float = 10.0,
    ) -> None:
        """Preparo el servidor y los recursos necesarios para iniciarlo."""

        self.app = app
        self.host = "127.0.0.1"
        self.startup_timeout = startup_timeout

        self._socket: socket.socket | None = None
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self._server_error: BaseException | None = None

        self.port: int | None = None
        self.url: str | None = None

    def _run_server(self) -> None:
        """Ejecuto Uvicorn en el hilo reservado para el servidor."""

        try:
            # Entrego a Uvicorn el socket que ya tiene el puerto reservado.
            self._server.run(sockets=[self._socket])
        except BaseException as error:
            # Conservo el error para comunicarlo al proceso que inició el servidor.
            self._server_error = error

    def start(self) -> str:
        """Inicio el servidor y espero hasta que FastAPI esté disponible."""

        if self._thread is not None:
            raise RuntimeError("El servidor ya fue iniciado.")

        # Solicito al sistema operativo un puerto libre en la interfaz local.
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.bind((self.host, 0))
        self._socket.listen(socket.SOMAXCONN)

        # Recupero el puerto asignado por el sistema operativo.
        self.port = self._socket.getsockname()[1]

        # Configuro Uvicorn para utilizar exclusivamente la dirección local.
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="error",
        )
        self._server = uvicorn.Server(config)

        # Inicio Uvicorn sin bloquear el hilo principal de la aplicación.
        self._thread = threading.Thread(
            target=self._run_server,
            name="gestor-posgrado-api",
            daemon=True,
        )
        self._thread.start()

        # Espero a que Uvicorn confirme que terminó su fase de inicio.
        deadline = time.monotonic() + self.startup_timeout

        while not self._server.started:
            if not self._thread.is_alive():
                self.stop()
                raise RuntimeError(
                    "El servidor FastAPI terminó durante el inicio."
                ) from self._server_error

            if time.monotonic() >= deadline:
                self.stop()
                raise TimeoutError(
                    "El servidor FastAPI no estuvo disponible a tiempo."
                )

            time.sleep(0.05)

        # Construyo la dirección que utilizará posteriormente pywebview.
        self.url = f"http://{self.host}:{self.port}"
        return self.url

    def stop(self, shutdown_timeout: float = 10.0) -> None:
        """Solicito el cierre de Uvicorn y espero a que libere sus recursos."""

        if self._server is None or self._thread is None:
            return

        # Solicito a Uvicorn que complete su ciclo de apagado.
        self._server.should_exit = True
        self._thread.join(timeout=shutdown_timeout)

        if self._thread.is_alive():
            raise TimeoutError(
                "El servidor FastAPI no terminó dentro del tiempo esperado."
            )

        # Libero el socket reservado si Uvicorn no lo cerró previamente.
        if self._socket is not None:
            self._socket.close()

        self._socket = None
        self._server = None
        self._thread = None
