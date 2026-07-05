"""Celery + RedBeat config."""
import os

from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

celery_app = Celery("loopboss", broker=REDIS_URL, backend=REDIS_URL)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    redbeat_redis_url=REDIS_URL,
    beat_scheduler="redbeat.RedBeatScheduler",
)

celery_app.autodiscover_tasks(["workers"])
