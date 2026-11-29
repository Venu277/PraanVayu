"""Vercel Serverless Function entry point for FastAPI."""

import sys
from pathlib import Path

# Add project root to sys.path so modules like backend, main, storage can be imported
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from main.main import app  # noqa: E402

__all__ = ["app"]
