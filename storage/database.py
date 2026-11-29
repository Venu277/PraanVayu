"""SQLite Database initialization and connection manager."""
import os
import sqlite3
from pathlib import Path
from typing import Optional
from main.config import settings

def get_db_path(custom_path: Optional[str] = None) -> Path:
    if custom_path:
        p = Path(custom_path)
    elif bool(os.environ.get("VERCEL")):
        p = Path("/tmp/praanvayu.db")
    else:
        p = Path(settings.DATABASE_PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p

def get_connection(custom_path: Optional[str] = None) -> sqlite3.Connection:
    """Obtain a SQLite database connection with row access configured."""
    db_path = get_db_path(custom_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(custom_path: Optional[str] = None) -> None:
    """Create tables and indexes if they do not exist."""
    conn = get_connection(custom_path)
    try:
        with conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS profiles (
                id TEXT PRIMARY KEY,
                city TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                members TEXT NOT NULL,
                home_type TEXT NOT NULL,
                cooking_fuel TEXT NOT NULL,
                commute_mode TEXT NOT NULL,
                commute_km REAL NOT NULL,
                work_from_home INTEGER NOT NULL,
                owns_purifier INTEGER NOT NULL,
                owns_masks INTEGER NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chat_profile 
            ON chat_history(profile_id, created_at);

            CREATE TABLE IF NOT EXISTS aqi_cache (
                cache_key TEXT PRIMARY KEY,
                cached_at REAL NOT NULL,
                payload TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_aqi_cached_at 
            ON aqi_cache(cached_at);
            """)
    finally:
        conn.close()
