"""Vercel Serverless Function entry point for FastAPI."""
import sys
import os
from pathlib import Path

# Add project root to sys.path so modules like backend, main, storage can be imported
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Log key paths for debugging on first cold start
import logging
logging.basicConfig(level=logging.INFO)
_log = logging.getLogger("praanvayu.vercel")
_log.info("ROOT_DIR=%s | cwd=%s", ROOT_DIR, os.getcwd())
_log.info("frontend exists: %s", (ROOT_DIR / "frontend").exists())
_log.info("data exists: %s", (ROOT_DIR / "data").exists())

from main.main import app
