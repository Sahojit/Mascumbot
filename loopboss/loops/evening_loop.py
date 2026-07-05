"""9pm daily — reflect, summarize, update patterns."""
import logging
from collections import Counter
from datetime import datetime, timezone

from db.queries import loop_runs as loop_runs_q
from db.queries import tasks as tasks_q
from db.queries import users as users_q
from memory.patterns import store_pattern

logger = logging.getLogger(__name__)


async def run_evening_loop(user_id: str, idempotency_key: str) -> None:
    from bot.formatter import format_evening_message
    from bot.telegram_bot import send_message

    run = await loop_runs_q.create_loop_run(user_id, "evening", idempotency_key)
    if run is None:
        logger.info("Evening loop already ran for key %s — skipping", idempotency_key)
        return

    user = await users_q.get_user_by_id(user_id)
    all_tasks = await tasks_q.list_tasks(user_id)

    today = datetime.now(timezone.utc).date()
    completed = [t for t in all_tasks if t["status"] == "done" and t["completed_at"] and t["completed_at"].date() == today]
    in_progress = [t for t in all_tasks if t["status"] == "active"]
    moved_to_tomorrow = [t for t in all_tasks if t["status"] == "pending"]

    avg_nudges = (
        sum(t["nudge_count"] for t in completed) / len(completed) if completed else 0.0
    )
    peak_hour = completed[0]["completed_at"].hour if completed else datetime.now(timezone.utc).hour
    stuck_types = [t["text"] for t in all_tasks if t["nudge_count"] > 0]

    summary = (
        f"Completed {len(completed)} tasks today with an average of {avg_nudges:.1f} nudges each."
    )
    store_pattern(
        user_id=user_id,
        summary=summary,
        tasks_completed=len(completed),
        avg_nudges_needed=avg_nudges,
        peak_hour=peak_hour,
        stuck_task_types=list(Counter(stuck_types).keys()),
    )

    tomorrow_priority = moved_to_tomorrow[0]["text"] if moved_to_tomorrow else "Nothing scheduled — add tasks with /add"

    message = format_evening_message(
        completed=[t["text"] for t in completed],
        in_progress=[t["text"] for t in in_progress],
        moved_to_tomorrow=[t["text"] for t in moved_to_tomorrow],
        tomorrow_priority=tomorrow_priority,
    )
    await send_message(user["chat_id"], message)

    await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
