"""Protejo la API frente a peticiones dirigidas desde otros orígenes."""

from urllib.parse import urlsplit

from starlette.types import ASGIApp, Receive, Scope, Send


class LocalRequestGuard:
    """Acepto únicamente peticiones dirigidas al origen HTTP local."""

    def __init__(self, app: ASGIApp) -> None:
        """Conservo la aplicación ASGI que recibirá las peticiones válidas."""

        self.app = app

    @staticmethod
    def _matches_local_authority(value: str, port: int) -> bool:
        """Compruebo que una autoridad apunta a 127.0.0.1 y al puerto activo."""

        try:
            parsed = urlsplit(f"//{value}")
            actual_port = parsed.port if parsed.port is not None else 80
            return (
                parsed.hostname == "127.0.0.1"
                and actual_port == port
                and parsed.username is None
                and parsed.password is None
                and parsed.path == ""
                and parsed.query == ""
                and parsed.fragment == ""
                and parsed.netloc == value
            )
        except ValueError:
            return False

    @staticmethod
    def _is_allowed_origin(value: str, port: int) -> bool:
        """Compruebo que el origen sea HTTP y coincida con la autoridad local."""

        try:
            parsed = urlsplit(value)
            actual_port = parsed.port if parsed.port is not None else 80
            allowed_authorities = (
                {f"127.0.0.1:{port}"}
                if port != 80
                else {"127.0.0.1", "127.0.0.1:80"}
            )
            return (
                parsed.scheme == "http"
                and parsed.hostname == "127.0.0.1"
                and actual_port == port
                and parsed.username is None
                and parsed.password is None
                and parsed.path == ""
                and parsed.query == ""
                and parsed.fragment == ""
                and parsed.netloc in allowed_authorities
            )
        except ValueError:
            return False

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        """Rechazo hosts y orígenes externos antes de ejecutar la aplicación."""

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        server = scope.get("server")
        if server is None or server[0] != "127.0.0.1":
            await self._reject(send)
            return

        port = server[1]
        headers = scope.get("headers", [])
        host_values = [
            value.decode("latin-1")
            for name, value in headers
            if name.lower() == b"host"
        ]
        origin_values = [
            value.decode("latin-1")
            for name, value in headers
            if name.lower() == b"origin"
        ]

        if (
            len(host_values) != 1
            or not self._matches_local_authority(host_values[0], port)
            or len(origin_values) > 1
        ):
            await self._reject(send)
            return

        if origin_values and not self._is_allowed_origin(origin_values[0], port):
            await self._reject(send)
            return

        await self.app(scope, receive, send)

    @staticmethod
    async def _reject(send: Send) -> None:
        """Devuelvo una respuesta uniforme cuando la petición no es local."""

        body = b'{"detail":"Origen o host no permitido."}'
        await send(
            {
                "type": "http.response.start",
                "status": 403,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
