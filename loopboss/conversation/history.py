"""Store + retrieve conversation history per user."""
from typing import Any, Optional

from db.postgres import get_pool


async def append_message(user_id: str, role: str, content: str, intent: Optional[str] = None) -> None:
    pool = get_pool()
    await pool.execute(
        "INSERT INTO conversation_history (user_id, role, content, intent) VALUES ($1, $2, $3, $4)",
        user_id,
        role,
        content,
        intent,
    )


async def get_recent_history(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch(
        """
        SELECT * FROM conversation_history WHERE user_id = $1
        ORDER BY created_at DESC LIMIT $2
        """,
        user_id,
        limit,
    )
    return [dict(r) for r in reversed(rows)]
