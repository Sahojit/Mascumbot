"""/start /add /list /done /stuck /skip /pause /help command handlers."""
import logging
from typing import Awaitable, Callable

from telegram import Update
from telegram.ext import ContextTypes

from bot.formatter import escape_markdown_v2
from conversation.responder import generate_stuck_breakdown
from db.queries import sessions as sessions_q
from db.queries import tasks as tasks_q
from db.queries import users as users_q
from workers.scheduler import pause_user, register_user_loops

logger = logging.getLogger(__name__)

HELP_TEXT = (
    "/start - register and get set up\n"
    "/add - send your tasks (one per line)\n"
    "/list - show your current tasks\n"
    "/done - mark current step as done\n"
    "/stuck - get a simpler breakdown of the current step\n"
    "/skip - skip the current task\n"
    "/pause - pause loops for today\n"
    "/help - show this message"
)

AWAITING_TASKS = "awaiting_tasks"


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.effective_chat.id)
    first_name = update.effective_user.first_name if update.effective_user else None

    user = await users_q.create_user(chat_id, first_name)
    register_user_loops(user["id"], user["timezone"])

    await update.message.reply_text(
        f"Welcome to LoopBoss, {first_name or 'there'}! 🎯\n\n"
        "I'll help you prioritize your tasks and follow up until they're done.\n"
        f"Your timezone is set to {user['timezone']} — use /add to send me your task list to get started.\n\n"
        + HELP_TEXT
    )


async def handle_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data[AWAITING_TASKS] = True
    await update.message.reply_text("Send me your tasks — one per line, or comma separated.")


async def handle_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.effective_chat.id)
    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("Send /start first to get set up.")
        return

    tasks = await tasks_q.list_tasks(user["id"])
    if not tasks:
        await update.message.reply_text("No tasks yet — use /add to create some.")
        return

    lines = [f"[{t['status']}] {t['text']}" for t in tasks]
    await update.message.reply_text("\n".join(lines))


ReplyFn = Callable[[str], Awaitable[None]]


async def _do_done(chat_id: str, reply: ReplyFn) -> None:
    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await reply("Send /start first to get set up.")
        return

    session = await sessions_q.get_session(user["id"])
    if not session or not session.get("active_task_id"):
        await reply("No active task right now.")
        return

    task = await tasks_q.get_task(user["id"], session["active_task_id"])
    next_index = session["current_step_index"] + 1
    total_steps = len(task["micro_steps"] or [])

    if next_index >= total_steps:
        await tasks_q.mark_done(user["id"], task["id"])
        await reply("🎉 Task complete! Great work.")
        return

    await tasks_q.advance_step(user["id"], task["id"], next_index)
    await sessions_q.advance_session_step(user["id"], next_index)
    next_step = task["micro_steps"][next_index]
    await reply(f"Nice! Step {next_index + 1} of {total_steps}: {next_step}")


async def _do_stuck(chat_id: str, reply: ReplyFn) -> None:
    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await reply("Send /start first to get set up.")
        return

    session = await sessions_q.get_session(user["id"])
    if not session or not session.get("active_task_id"):
        await reply("No active task right now.")
        return

    task = await tasks_q.get_task(user["id"], session["active_task_id"])
    current_step = task["micro_steps"][session["current_step_index"]]
    simpler_steps = generate_stuck_breakdown(current_step, "")

    text = "No worries, let's break it down further:\n" + "\n".join(
        f"{i + 1}. {s}" for i, s in enumerate(simpler_steps)
    )
    await reply(escape_markdown_v2(text))


async def _do_skip(chat_id: str, reply: ReplyFn) -> None:
    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await reply("Send /start first to get set up.")
        return

    session = await sessions_q.get_session(user["id"])
    if not session or not session.get("active_task_id"):
        await reply("No active task right now.")
        return

    await tasks_q.mark_skipped(user["id"], session["active_task_id"])
    await reply("Skipped — I'll bring up your next priority tomorrow morning.")


async def handle_done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _do_done(str(update.effective_chat.id), update.effective_message.reply_text)


async def handle_stuck(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _do_stuck(str(update.effective_chat.id), update.effective_message.reply_text)


async def handle_skip(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _do_skip(str(update.effective_chat.id), update.effective_message.reply_text)


async def handle_pause(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.effective_chat.id)
    user = await users_q.get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("Send /start first to get set up.")
        return

    await pause_user(user["id"])
    await update.message.reply_text("Paused for today — I'll resume tomorrow morning. 🌙")


async def handle_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT)
