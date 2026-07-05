"""user_sessions CRUD queries — tracks active task + pause state per user."""
from typing import Any, Optional

from db.postgres import get_pool, to_dict


async def get_session(user_id: str) -> Optional[dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow("SELECT * FROM user_sessions WHERE user_id = $1", user_id)
    return to_dict(row) if row else None


async def set_active_task(user_id: str, task_id: str) -> None:
    pool = get_pool()
    await pool.execute(
        """
        INSERT INTO user_sessions (user_id, active_task_id, current_step_index)
        VALUES ($1, $2, 0)
        ON CONFLICT (user_id) DO UPDATE
        SET active_task_id = EXCLUDED.active_task_id, current_step_index = 0, updated_at = NOW()
        """,
        user_id,
        task_id,
    )


async def advance_session_step(user_id: str, step_index: int) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE user_sessions SET current_step_index = $2, updated_at = NOW() WHERE user_id = $1",
        user_id,
        step_index,
    )


async def touch_nudge(user_id: str) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE user_sessions SET last_nudge_at = NOW() WHERE user_id = $1",
        user_id,
    )


async def set_paused(user_id: str, is_paused: bool) -> None:
    pool = get_pool()
    await pool.execute(
        """
        INSERT INTO user_sessions (user_id, is_paused)
        VALUES ($1, $2)
        ON CONFLICT (user_id) DO UPDATE SET is_paused = EXCLUDED.is_paused, updated_at = NOW()
        """,
        user_id,
        is_paused,
    )
