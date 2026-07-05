"""Inline keyboard button responses (done/stuck/skip buttons attached to nudge messages)."""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, ContextTypes

logger = logging.getLogger(__name__)

STEP_ACTION_KEYBOARD = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("✅ Done", callback_data="done"),
            InlineKeyboardButton("😵 Stuck", callback_data="stuck"),
            InlineKeyboardButton("⏭ Skip", callback_data="skip"),
        ]
    ]
)


async def _on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    from bot.handlers.command_handler import handle_done, handle_skip, handle_stuck

    handlers = {"done": handle_done, "stuck": handle_stuck, "skip": handle_skip}
    handler = handlers.get(query.data)
    if handler is None:
        logger.warning("Unknown callback action: %s", query.data)
        return

    # effective_chat/effective_message resolve correctly off a CallbackQuery update,
    # so the same handler works for both commands and button taps.
    await handler(update, context)


handle_callback = CallbackQueryHandler(_on_callback)
