"""Every 2 hours between 9am-9pm — check if step done, nudge if not."""
import logging
import os
from datetime import datetime, timedelta, timezone

from db.queries import loop_runs as loop_runs_q
from db.queries import sessions as sessions_q
from db.queries import tasks as tasks_q
from db.queries import users as users_q

logger = logging.getLogger(__name__)

MAX_NUDGES_PER_TASK = int(os.environ.get("MAX_NUDGES_PER_TASK", 3))
NUDGE_INTERVAL_HOURS = 2
STUCK_ESCALATION_HOURS = 4


async def run_checker_loop(user_id: str, idempotency_key: str) -> None:
    from bot.formatter import format_nudge_message
    from bot.telegram_bot import send_message

    run = await loop_runs_q.create_loop_run(user_id, "checker", idempotency_key)
    if run is None:
        logger.info("Checker loop already ran for key %s — skipping", idempotency_key)
        return

    session = await sessions_q.get_session(user_id)
    if not session or session.get("is_paused"):
        await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
        return

    task = await tasks_q.get_task(user_id, session["active_task_id"])
    if not task or task["status"] == "done":
        await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
        return

    user = await users_q.get_user_by_id(user_id)
    step_index = session["current_step_index"]
    total_steps = len(task["micro_steps"] or [])

    if step_index >= total_steps:
        await tasks_q.mark_done(user_id, task["id"])
        await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
        return

    if task["nudge_count"] >= MAX_NUDGES_PER_TASK:
        await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
        return

    last_nudge_at = session.get("last_nudge_at")
    now = datetime.now(timezone.utc)
    should_nudge = (
        last_nudge_at is None
        or now - last_nudge_at >= timedelta(hours=NUDGE_INTERVAL_HOURS)
    )

    if should_nudge:
        current_step = task["micro_steps"][step_index]
        message = format_nudge_message(current_step)
        await send_message(user["chat_id"], message)
        await sessions_q.touch_nudge(user_id)
        await tasks_q.increment_nudge_count(user_id, task["id"])

    await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
