from starlette.types import ASGIApp, Message, Receive, Scope, Send

SECURITY_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
)
SECURITY_HEADER_NAMES = {name for name, _ in SECURITY_HEADERS}


class SecurityHeadersMiddleware:
    """Add the approved baseline security headers to HTTP responses."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(message: Message) -> None:
            if message["type"] != "http.response.start":
                await send(message)
                return

            existing_headers = [
                (name, value)
                for name, value in message.get("headers", [])
                if name.lower() not in SECURITY_HEADER_NAMES
            ]
            await send(
                {
                    **message,
                    "headers": [*existing_headers, *SECURITY_HEADERS],
                }
            )

        await self.app(scope, receive, send_with_security_headers)
