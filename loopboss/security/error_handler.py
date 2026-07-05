"""Global error handler — all exceptions caught, logged to Sentry, never leaked to Telegram."""
import logging

import sentry_sdk
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

USER_FACING_MESSAGE = "Something went wrong, trying again shortly"


async def fastapi_error_handler(request: Request, exc: Exception) -> JSONResponse:
    user_id = request.headers.get("x-loopboss-user-id")
    sentry_sdk.set_context("request", {"path": request.url.path, "user_id": user_id})
    sentry_sdk.capture_exception(exc)
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=200, content={"ok": True, "message": USER_FACING_MESSAGE})


async def handle_telegram_send_error(chat_id: str, user_id: str, exc: Exception) -> None:
    sentry_sdk.set_context("telegram", {"chat_id": chat_id, "user_id": user_id})
    sentry_sdk.capture_exception(exc)
    logger.exception("Failed to send Telegram message to chat %s", chat_id)
