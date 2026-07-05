"""Dynamic loop scheduling per user via RedBeat."""
import logging
from datetime import datetime, timezone

from celery.schedules import crontab
from redbeat import RedBeatSchedulerEntry
from zoneinfo import ZoneInfo

from db.queries import sessions as sessions_q
from workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _to_utc_hour(local_hour: int, tz_name: str) -> tuple[int, int]:
    """Convert a local hour (in the user's timezone) to a UTC (hour, minute) pair."""
    tz = ZoneInfo(tz_name)
    now_local = datetime.now(tz).replace(hour=local_hour, minute=0, second=0, microsecond=0)
    now_utc = now_local.astimezone(timezone.utc)
    return now_utc.hour, now_utc.minute


def register_user_loops(user_id: str, timezone_name: str) -> None:
    morning_hour_utc, morning_min_utc = _to_utc_hour(8, timezone_name)
    evening_hour_utc, evening_min_utc = _to_utc_hour(21, timezone_name)
    checker_start_utc, _ = _to_utc_hour(9, timezone_name)
    checker_end_utc, _ = _to_utc_hour(21, timezone_name)

    RedBeatSchedulerEntry(
        name=f"{user_id}:morning",
        task="workers.tasks.run_morning_loop_task",
        schedule=crontab(hour=morning_hour_utc, minute=morning_min_utc),
        args=(user_id, "08:00"),
        app=celery_app,
    ).save()

    RedBeatSchedulerEntry(
        name=f"{user_id}:checker",
        task="workers.tasks.run_checker_loop_task",
        schedule=crontab(hour=f"{checker_start_utc}-{checker_end_utc}/2", minute=0),
        args=(user_id, "checker"),
        app=celery_app,
    ).save()

    RedBeatSchedulerEntry(
        name=f"{user_id}:evening",
        task="workers.tasks.run_evening_loop_task",
        schedule=crontab(hour=evening_hour_utc, minute=evening_min_utc),
        args=(user_id, "21:00"),
        app=celery_app,
    ).save()

    logger.info("Registered morning/checker/evening loops for user %s", user_id)


def unregister_user_loops(user_id: str) -> None:
    for loop_type in ("morning", "checker", "evening"):
        try:
            entry = RedBeatSchedulerEntry.from_key(
                f"redbeat:{user_id}:{loop_type}", app=celery_app
            )
            entry.delete()
        except KeyError:
            pass


async def pause_user(user_id: str) -> None:
    await sessions_q.set_paused(user_id, True)


async def resume_user(user_id: str) -> None:
    await sessions_q.set_paused(user_id, False)
