"""python-telegram-bot setup + webhook registration."""
import os

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.formatter import split_message
from bot.handlers.callback_handler import handle_callback
from bot.handlers.command_handler import (
    handle_add,
    handle_done,
    handle_help,
    handle_list,
    handle_pause,
    handle_skip,
    handle_start,
    handle_stuck,
)
from bot.handlers.message_handler import handle_message

_application: Application | None = None


def build_application() -> Application:
    global _application
    if _application is not None:
        return _application

    token = os.environ["TELEGRAM_BOT_TOKEN"]
    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", handle_start))
    app.add_handler(CommandHandler("add", handle_add))
    app.add_handler(CommandHandler("list", handle_list))
    app.add_handler(CommandHandler("done", handle_done))
    app.add_handler(CommandHandler("stuck", handle_stuck))
    app.add_handler(CommandHandler("skip", handle_skip))
    app.add_handler(CommandHandler("pause", handle_pause))
    app.add_handler(CommandHandler("help", handle_help))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(handle_callback)

    _application = app
    return app


async def initialize_application() -> None:
    app = build_application()
    await app.initialize()


async def shutdown_application() -> None:
    app = build_application()
    await app.shutdown()


async def register_webhook() -> None:
    app = build_application()
    webhook_url = os.environ["TELEGRAM_WEBHOOK_URL"]
    await app.bot.set_webhook(url=webhook_url)


async def process_update(update_data: dict) -> None:
    app = build_application()
    update = Update.de_json(update_data, app.bot)
    await app.process_update(update)


async def send_message(chat_id: str, text: str) -> None:
    app = build_application()
    for chunk in split_message(text):
        await app.bot.send_message(chat_id=chat_id, text=chunk, parse_mode=ParseMode.MARKDOWN_V2)
