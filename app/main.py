from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

from app.config import STATIC_DIR

RouteHandler = Callable[..., Any]


def _render_dashboard(title: str, pages: list[str]) -> str:
    cards = "".join(
        f"""
        <article class=\"card\"> 
          <h2>{page}</h2>
          <p>Skeleton view ready for implementation.</p>
          <button disabled>Coming soon</button>
        </article>
        """
        for page in pages
    )
    return f"""<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"UTF-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
    <title>{title}</title>
    <link rel=\"stylesheet\" href=\"/static/styles.css\" />
  </head>
  <body>
    <header>
      <h1>{title}</h1>
      <p>Safe-by-default scanner with quarantine-first cleanup workflow.</p>
    </header>

    <main>
      <section class=\"grid\">{cards}
      </section>

      <section class=\"status\">
        <h2>System status</h2>
        <p id=\"health\">Checking API health...</p>
      </section>
    </main>

    <script src=\"/static/app.js\"></script>
  </body>
</html>"""


class MiniApp:
    """Tiny fallback app used when FastAPI isn't available in offline environments."""

    def __init__(self) -> None:
        self._routes: dict[str, RouteHandler] = {}

    def get(self, path: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(fn: RouteHandler) -> RouteHandler:
            self._routes[path] = fn
            return fn

        return decorator

    def dispatch(self, path: str) -> tuple[int, str, bytes]:
        if path.startswith("/static/"):
            return self._serve_static(path)
        handler = self._routes.get(path)
        if handler is None:
            return HTTPStatus.NOT_FOUND, "text/plain", b"Not Found"
        result = handler()
        if isinstance(result, tuple):
            status, mime, payload = result
            return status, mime, payload
        return HTTPStatus.OK, "text/plain", str(result).encode("utf-8")

    def _serve_static(self, path: str) -> tuple[int, str, bytes]:
        file_path = (STATIC_DIR / path.removeprefix("/static/")).resolve()
        if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.exists():
            return HTTPStatus.NOT_FOUND, "text/plain", b"Not Found"

        mime = "text/plain"
        if file_path.suffix == ".css":
            mime = "text/css"
        elif file_path.suffix == ".js":
            mime = "application/javascript"
        return HTTPStatus.OK, mime, file_path.read_bytes()

    def serve(self, host: str = "127.0.0.1", port: int = 8000) -> None:
        app = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                status, mime, payload = app.dispatch(self.path.split("?", 1)[0])
                self.send_response(status)
                self.send_header("Content-Type", f"{mime}; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_HEAD(self) -> None:  # noqa: N802
                status, mime, payload = app.dispatch(self.path.split("?", 1)[0])
                self.send_response(status)
                self.send_header("Content-Type", f"{mime}; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()

            def log_message(self, fmt: str, *args: object) -> None:
                return

        server = ThreadingHTTPServer((host, port), Handler)
        print(f"Storage Audit app running on http://{host}:{port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


def create_app() -> Any:
    pages = [
        "Overview",
        "Largest folders",
        "Largest files",
        "Junk candidates",
        "Broken downloads",
        "Duplicates",
        "Storage analytics",
        "Snapshot diff",
        "Cleanup plan",
        "Run actions",
    ]

    try:
        from fastapi import FastAPI, Request
        from fastapi.responses import JSONResponse
        from fastapi.staticfiles import StaticFiles
        from fastapi.templating import Jinja2Templates

        from app.config import TEMPLATES_DIR

        fastapi_app = FastAPI(
            title="Storage Audit + Cleanup Planner",
            version="0.1.0",
            docs_url="/api/docs",
            redoc_url=None,
        )
        fastapi_app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
        templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

        @fastapi_app.get("/")
        def dashboard(request: Request):
            return templates.TemplateResponse(
                request=request,
                name="index.html",
                context={"title": "Storage Audit + Cleanup Planner", "pages": pages},
            )

        @fastapi_app.get("/api/health")
        def health() -> JSONResponse:
            return JSONResponse({"status": "ok", "app": "storage-audit-cleanup-planner"})

        return fastapi_app
    except ModuleNotFoundError:
        mini_app = MiniApp()

        @mini_app.get("/")
        def dashboard() -> tuple[int, str, bytes]:
            html = _render_dashboard("Storage Audit + Cleanup Planner", pages)
            return HTTPStatus.OK, "text/html", html.encode("utf-8")

        @mini_app.get("/api/health")
        def health() -> tuple[int, str, bytes]:
            payload = json.dumps({"status": "ok", "app": "storage-audit-cleanup-planner"})
            return HTTPStatus.OK, "application/json", payload.encode("utf-8")

        return mini_app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("STORAGE_AUDIT_HOST", "127.0.0.1")
    port = int(os.getenv("STORAGE_AUDIT_PORT", "8000"))
    if hasattr(app, "serve"):
        app.serve(host=host, port=port)
    else:
        import uvicorn

        uvicorn.run("app.main:app", host=host, port=port, reload=False)
