"""The shared service base answers JSON only; the gateway also streams (API-004).

A GET route for a path ending in /events may return a Stream. Its chunks are written as server-sent events and the
connection closes when they end.
"""

import json
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from typing import Any

from scd_gateway.query import QueryService


class Stream:
    def __init__(self, chunks: Iterator[str]) -> None:
        self.chunks = chunks


class StreamingService(QueryService):
    def server(self, port: int) -> ThreadingHTTPServer:
        server = super().server(port)
        service, base = self, server.RequestHandlerClass

        class Handler(base):  # type: ignore[misc, valid-type]
            def do_GET(self) -> None:
                if not self.path.split("?", 1)[0].endswith("/events"):
                    return self._serve()
                status, body = service.handle("GET", self.path, b"", dict(self.headers))
                streamed = isinstance(body, Stream)
                self.send_response(status)
                self.send_header("Content-Type", "text/event-stream" if streamed else "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Accel-Buffering", "no")  # nginx in front would otherwise hold events back
                self.end_headers()
                chunks: Any = body.chunks if streamed else [json.dumps(body)]
                try:
                    for chunk in chunks:
                        self.wfile.write(chunk.encode())
                        self.wfile.flush()
                except OSError:  # the student closed the page
                    pass

        server.RequestHandlerClass = Handler
        return server
