"""8am daily — prioritize + send step 1."""
import logging

from core.graph import compiled_graph
from core.state import initial_state
from db.queries import loop_runs as loop_runs_q
from db.queries import sessions as sessions_q
from db.queries import tasks as tasks_q
from db.queries import users as users_q
from memory.patterns import retrieve_patterns

logger = logging.getLogger(__name__)


async def run_morning_loop(user_id: str, idempotency_key: str) -> None:
    from bot.formatter import format_morning_message
    from bot.telegram_bot import send_message

    run = await loop_runs_q.create_loop_run(user_id, "morning", idempotency_key)
    if run is None:
        logger.info("Morning loop already ran for key %s — skipping", idempotency_key)
        return

    user = await users_q.get_user_by_id(user_id)
    pending = await tasks_q.get_pending_tasks(user_id)
    if not pending:
        await loop_runs_q.complete_loop_run(user_id, run["id"], "converged", 0.0, 0, 0)
        return

    patterns = retrieve_patterns(user_id)
    raw_task_texts = [t["text"] for t in pending]

    state = initial_state(user_id, user["chat_id"], raw_task_texts)
    if patterns:
        state["prioritized_tasks"] = []  # patterns inform prompt context only, not pre-seeded ranking

    result = compiled_graph.invoke(state)

    winning_text = result["winning_task"].get("task", "")
    winning_row = next((t for t in pending if t["text"] == winning_text), pending[0])

    await tasks_q.set_scores(
        user_id,
        winning_row["id"],
        result["winning_task"].get("urgency", 0) + result["winning_task"].get("importance", 0),
        result["winning_task"].get("urgency", 0),
        result["winning_task"].get("importance", 0),
    )
    await tasks_q.set_micro_steps(user_id, winning_row["id"], result["micro_steps"])
    await sessions_q.set_active_task(user_id, winning_row["id"])

    message = format_morning_message(
        name=user.get("first_name") or "there",
        winning_task=winning_text,
        reason=result["winning_task"].get("reason", ""),
        step_1=result["micro_steps"][0] if result["micro_steps"] else "",
    )
    await send_message(user["chat_id"], message)

    await loop_runs_q.complete_loop_run(
        user_id,
        run["id"],
        result["status"],
        result["critique"].get("overall", 0.0),
        result["iteration"],
        result["tokens_used"],
    )
