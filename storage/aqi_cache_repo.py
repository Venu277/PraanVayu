"""Repository for caching AQI and weather payloads in SQLite."""

import json
import time
from typing import Any

from storage.database import get_connection, init_db


class AqiCacheRepository:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path
        init_db(db_path)

    def get(
        self, cache_key: str, max_age_seconds: int = 1800
    ) -> tuple[dict[str, Any], float] | None:
        """
        Retrieve cached payload if fresher than max_age_seconds (default 30 mins).
        Returns: (payload_dict, age_minutes) or None if expired/not found.
        """
        now = time.time()
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT cached_at, payload
                FROM aqi_cache
                WHERE cache_key = ?
            """,
                (cache_key,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            cached_at = row["cached_at"]
            age_seconds = now - cached_at
            if age_seconds <= max_age_seconds:
                age_minutes = round(age_seconds / 60.0, 1)
                return json.loads(row["payload"]), age_minutes
            return None
        finally:
            conn.close()

    def get_stale(self, cache_key: str) -> tuple[dict[str, Any], float] | None:
        """
        Retrieve the most recent cached payload regardless of age, returning (payload, age_minutes).
        Returns None only if no cache entry exists at all.
        """
        now = time.time()
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT cached_at, payload
                FROM aqi_cache
                WHERE cache_key = ?
            """,
                (cache_key,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            cached_at = row["cached_at"]
            age_minutes = round((now - cached_at) / 60.0, 1)
            return json.loads(row["payload"]), age_minutes
        finally:
            conn.close()

    def set(self, cache_key: str, payload: dict[str, Any]) -> None:
        """Store or update cache payload with current timestamp."""
        now = time.time()
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO aqi_cache (cache_key, cached_at, payload)
                    VALUES (?, ?, ?)
                    ON CONFLICT(cache_key) DO UPDATE SET
                        cached_at = excluded.cached_at,
                        payload = excluded.payload
                """,
                    (cache_key, now, json.dumps(payload)),
                )
        finally:
            conn.close()

    def delete(self, cache_key: str) -> None:
        """Delete an entry from cache."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute("DELETE FROM aqi_cache WHERE cache_key = ?", (cache_key,))
        finally:
            conn.close()
