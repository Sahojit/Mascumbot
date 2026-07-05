"""User CRUD queries. All queries parameterized — no f-string interpolation."""
from typing import Any, Optional

from db.postgres import get_pool, to_dict


async def create_user(chat_id: str, first_name: Optional[str], timezone: str = "Asia/Kolkata") -> dict[str, Any]:
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO users (chat_id, first_name, timezone)
        VALUES ($1, $2, $3)
        ON CONFLICT (chat_id) DO UPDATE SET first_name = EXCLUDED.first_name
        RETURNING *
        """,
        chat_id,
        first_name,
        timezone,
    )
    return to_dict(row)


async def get_user_by_chat_id(chat_id: str) -> Optional[dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow("SELECT * FROM users WHERE chat_id = $1", chat_id)
    return to_dict(row) if row else None


async def get_user_by_id(user_id: str) -> Optional[dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow("SELECT * FROM users WHERE id = $1", user_id)
    return to_dict(row) if row else None


async def update_timezone(user_id: str, timezone: str) -> None:
    pool = get_pool()
    await pool.execute("UPDATE users SET timezone = $2 WHERE id = $1", user_id, timezone)


async def set_active(user_id: str, is_active: bool) -> None:
    pool = get_pool()
    await pool.execute("UPDATE users SET is_active = $2 WHERE id = $1", user_id, is_active)


async def list_active_users() -> list[dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch("SELECT * FROM users WHERE is_active = true")
    return [to_dict(r) for r in rows]
