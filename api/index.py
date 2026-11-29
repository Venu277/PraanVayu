"""Vercel Serverless Function entry point for FastAPI."""
import sys
from pathlib import Path

# Add project root to sys.path so modules like backend, main, storage can be imported
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from main.main import app
from fastapi import Request
from fastapi.responses import JSONResponse

@app.api_route("/api/index.py", methods=["GET", "POST", "OPTIONS"])
async def vercel_debug_entry(request: Request):
    headers_dict = dict(request.headers)
    query_dict = dict(request.query_params)
    scope_dict = {
        "path": request.scope.get("path"),
        "raw_path": str(request.scope.get("raw_path")),
        "root_path": request.scope.get("root_path"),
        "query_string": str(request.scope.get("query_string")),
    }
    return JSONResponse({
        "matched": "/api/index.py",
        "scope": scope_dict,
        "query_params": query_dict,
        "headers": headers_dict
    })

