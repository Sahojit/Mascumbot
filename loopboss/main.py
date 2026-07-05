"""FastAPI app entry point + Telegram webhook."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from bot.telegram_bot import initialize_application, process_update, register_webhook, shutdown_application
from db.migrate import run_migrations
from db.postgres import close_pool, init_pool
from observability.sentry_setup import init_sentry
from security.error_handler import fastapi_error_handler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_sentry()
    await init_pool()
    await run_migrations()
    await initialize_application()
    await register_webhook()
    logger.info("LoopBoss startup complete")
    yield
    await shutdown_application()
    await close_pool()


app = FastAPI(title="LoopBoss", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(Exception, fastapi_error_handler)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/webhook")
@limiter.limit("60/minute")
async def webhook(request: Request) -> dict:
    update_data = await request.json()
    await process_update(update_data)
    return {"ok": True}
