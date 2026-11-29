"""Vercel Serverless Function entry point for FastAPI."""
import sys
import os
from pathlib import Path

# Add project root to sys.path so modules like backend, main, storage can be imported
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import logging
logging.basicConfig(level=logging.INFO)
_log = logging.getLogger("praanvayu.vercel")

from starlette.types import ASGIApp, Receive, Scope, Send

class VercelPathFixer:
    """
    Middleware that restores the original request path on Vercel.
    Vercel rewrites all requests to /api/index.py, but stores
    the original path in the x-vercel-deployment-url or x-matched-path header.
    We read it from the ASGI scope's 'path' after checking headers.
    """
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            # Vercel forwards the original URI in x-forwarded-uri or x-matched-path
            original_path = (
                headers.get(b"x-forwarded-uri", b"").decode("utf-8").split("?")[0]
                or headers.get(b"x-matched-path", b"").decode("utf-8").split("?")[0]
            )
            if original_path and original_path != scope.get("path", ""):
                _log.info("Restoring path: %s -> %s", scope.get("path"), original_path)
                scope["path"] = original_path
                scope["raw_path"] = original_path.encode("utf-8")
        await self.app(scope, receive, send)


from main.main import app as _fastapi_app

# Wrap FastAPI with the path-fixing middleware
app = VercelPathFixer(_fastapi_app)
