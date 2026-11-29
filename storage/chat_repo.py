"""Repository for storing and querying multi-turn conversation history."""

from datetime import datetime
from typing import Any

from storage.database import get_connection, init_db


class ChatRepository:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path
        init_db(db_path)

    def add_message(self, profile_id: str, role: str, message: str) -> dict[str, Any]:
        """Append a chat turn associated with a specific profile."""
        now = datetime.utcnow().isoformat()
        conn = get_connection(self.db_path)
        try:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO chat_history (profile_id, role, message, created_at)
                    VALUES (?, ?, ?, ?)
                """,
                    (profile_id, role, message, now),
                )
                msg_id = cursor.lastrowid
            return {
                "id": msg_id,
                "profile_id": profile_id,
                "role": role,
                "message": message,
                "created_at": now,
            }
        finally:
            conn.close()

    def get_history(self, profile_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Retrieve the last N turns for a profile in chronological order."""
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            # Fetch the latest `limit` rows ordered descending, then reverse to chronological
            cursor.execute(
                """
                SELECT id, profile_id, role, message, created_at
                FROM chat_history
                WHERE profile_id = ?
                ORDER BY id DESC
                LIMIT ?
            """,
                (profile_id, limit),
            )
            rows = cursor.fetchall()
            results = [
                {
                    "id": row["id"],
                    "profile_id": row["profile_id"],
                    "role": row["role"],
                    "message": row["message"],
                    "created_at": row["created_at"],
                }
                for row in reversed(rows)
            ]
            return results
        finally:
            conn.close()

    def clear_history(self, profile_id: str) -> None:
        """Clear all messages for a profile."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute("DELETE FROM chat_history WHERE profile_id = ?", (profile_id,))
        finally:
            conn.close()
