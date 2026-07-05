"""Handle incoming free-text user messages."""
import logging

from telegram import Update
from telegram.ext import ContextTypes

from bot.formatter import escape_markdown_v2
from bot.handlers.command_handler import AWAITING_TASKS
from conversation.history import append_message
from conversation.parser import classify_intent, extract_snooze_duration_minutes
from conversation.responder import generate_freetext_response, generate_stuck_breakdown
from db.queries import sessions as sessions_q
from db.queries import tasks as tasks_q
from db.queries import users as users_q
from security.rate_limiter import check_message_rate_limit
from security.sanitizer import sanitize_task_list, sanitize_text

logger = logging.getLogger(__name__)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.effective_chat.id)
    raw_text = update.message.text or ""

    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("Send /start first to get set up.")
        return

    allowed = await check_message_rate_limit(user["id"])
    if not allowed:
        await update.message.reply_text("Taking a breather, try again in a bit ⏳")
        return

    if context.user_data.get(AWAITING_TASKS):
        context.user_data[AWAITING_TASKS] = False
        task_texts = sanitize_task_list(raw_text)
        if not task_texts:
            await update.message.reply_text("I couldn't find any valid tasks in that — try again with /add.")
            return
        await tasks_q.create_tasks_bulk(user["id"], task_texts)
        await update.message.reply_text(f"Added {len(task_texts)} task(s). I'll prioritize them tomorrow morning!")
        return

    sanitized = sanitize_text(raw_text)
    intent = classify_intent(sanitized)
    await append_message(user["id"], "user", sanitized, intent)

    session = await sessions_q.get_session(user["id"])
    active_task = None
    if session and session.get("active_task_id"):
        active_task = await tasks_q.get_task(user["id"], session["active_task_id"])

    if intent == "done":
        from bot.handlers.command_handler import handle_done

        await handle_done(update, context)
        return

    if intent == "skip":
        from bot.handlers.command_handler import handle_skip

        await handle_skip(update, context)
        return

    if intent == "snooze":
        minutes = extract_snooze_duration_minutes(sanitized)
        await update.message.reply_text(f"Okay, I'll check back in {minutes} minutes.")
        return

    if intent == "stuck":
        if not active_task:
            await update.message.reply_text("No active task right now.")
            return
        current_step = active_task["micro_steps"][active_task["current_step_index"]]
        simpler_steps = generate_stuck_breakdown(current_step, sanitized)
        text = "No worries, let's break it down further:\n" + "\n".join(
            f"{i + 1}. {s}" for i, s in enumerate(simpler_steps)
        )
        await update.message.reply_text(escape_markdown_v2(text))
        return

    # freetext — acknowledge and gently redirect
    current_step = (
        active_task["micro_steps"][active_task["current_step_index"]] if active_task else "your next task"
    )
    response = generate_freetext_response(sanitized, current_step)
    await append_message(user["id"], "assistant", response)
    await update.message.reply_text(response)
