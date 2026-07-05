"""Task CRUD queries. Every query is filtered by user_id."""
from typing import Any, Optional

from db.postgres import get_pool, to_dict


async def create_task(user_id: str, text: str) -> dict[str, Any]:
    pool = get_pool()
    row = await pool.fetchrow(
        "INSERT INTO tasks (user_id, text) VALUES ($1, $2) RETURNING *",
        user_id,
        text,
    )
    return to_dict(row)


async def create_tasks_bulk(user_id: str, texts: list[str]) -> list[dict[str, Any]]:
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = [
            await conn.fetchrow(
                "INSERT INTO tasks (user_id, text) VALUES ($1, $2) RETURNING *",
                user_id,
                text,
            )
            for text in texts
        ]
    return [to_dict(r) for r in rows]


async def get_pending_tasks(user_id: str) -> list[dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch(
        "SELECT * FROM tasks WHERE user_id = $1 AND status = 'pending' ORDER BY created_at ASC",
        user_id,
    )
    return [to_dict(r) for r in rows]


async def get_task(user_id: str, task_id: str) -> Optional[dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM tasks WHERE user_id = $1 AND id = $2", user_id, task_id
    )
    return to_dict(row) if row else None


async def list_tasks(user_id: str) -> list[dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch(
        "SELECT * FROM tasks WHERE user_id = $1 ORDER BY created_at DESC", user_id
    )
    return [to_dict(r) for r in rows]


async def set_micro_steps(user_id: str, task_id: str, micro_steps: list[str]) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE tasks SET micro_steps = $3, status = 'active' WHERE user_id = $1 AND id = $2",
        user_id,
        task_id,
        micro_steps,
    )


async def set_scores(
    user_id: str, task_id: str, priority_score: float, urgency_score: float, importance_score: float
) -> None:
    pool = get_pool()
    await pool.execute(
        """
        UPDATE tasks SET priority_score = $3, urgency_score = $4, importance_score = $5
        WHERE user_id = $1 AND id = $2
        """,
        user_id,
        task_id,
        priority_score,
        urgency_score,
        importance_score,
    )


async def advance_step(user_id: str, task_id: str, step_index: int) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE tasks SET current_step_index = $3 WHERE user_id = $1 AND id = $2",
        user_id,
        task_id,
        step_index,
    )


async def increment_nudge_count(user_id: str, task_id: str) -> int:
    pool = get_pool()
    row = await pool.fetchrow(
        "UPDATE tasks SET nudge_count = nudge_count + 1 WHERE user_id = $1 AND id = $2 RETURNING nudge_count",
        user_id,
        task_id,
    )
    return row["nudge_count"]


async def mark_done(user_id: str, task_id: str) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE tasks SET status = 'done', completed_at = NOW() WHERE user_id = $1 AND id = $2",
        user_id,
        task_id,
    )


async def mark_skipped(user_id: str, task_id: str) -> None:
    pool = get_pool()
    await pool.execute(
        "UPDATE tasks SET status = 'skipped' WHERE user_id = $1 AND id = $2",
        user_id,
        task_id,
    )
