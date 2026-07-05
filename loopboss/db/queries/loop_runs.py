"""Loop run CRUD queries. Supports idempotency via unique idempotency_key."""
from typing import Any, Optional

from db.postgres import get_pool, to_dict


async def create_loop_run(user_id: str, loop_type: str, idempotency_key: str) -> Optional[dict[str, Any]]:
    """Returns None if a run with this idempotency_key already exists (ON CONFLICT DO NOTHING)."""
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO loop_runs (user_id, loop_type, status, idempotency_key)
        VALUES ($1, $2, 'running', $3)
        ON CONFLICT (idempotency_key) DO NOTHING
        RETURNING *
        """,
        user_id,
        loop_type,
        idempotency_key,
    )
    return to_dict(row) if row else None


async def complete_loop_run(
    user_id: str,
    loop_run_id: str,
    status: str,
    final_score: float,
    iterations: int,
    tokens_used: int,
) -> None:
    pool = get_pool()
    await pool.execute(
        """
        UPDATE loop_runs
        SET status = $3, final_score = $4, iterations = $5, tokens_used = $6, completed_at = NOW()
        WHERE user_id = $1 AND id = $2
        """,
        user_id,
        loop_run_id,
        status,
        final_score,
        iterations,
        tokens_used,
    )


async def get_recent_runs(user_id: str, loop_type: str, limit: int = 10) -> list[dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch(
        """
        SELECT * FROM loop_runs WHERE user_id = $1 AND loop_type = $2
        ORDER BY triggered_at DESC LIMIT $3
        """,
        user_id,
        loop_type,
        limit,
    )
    return [to_dict(r) for r in rows]


async def count_runs_today(user_id: str) -> int:
    pool = get_pool()
    row = await pool.fetchrow(
        """
        SELECT COUNT(*) AS c FROM loop_runs
        WHERE user_id = $1 AND triggered_at >= date_trunc('day', NOW())
        """,
        user_id,
    )
    return row["c"]
