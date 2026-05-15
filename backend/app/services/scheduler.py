"""APScheduler glue for periodic preset-based jobs."""
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

scheduler = AsyncIOScheduler()


def schedule_preset(preset_id: int, cron_expr: str, callable_fn) -> str:
    """Register/replace a cron-scheduled preset run.

    `cron_expr` follows the 5-field cron format (m h dom mon dow).
    """
    job_id = f"preset:{preset_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    try:
        trigger = CronTrigger.from_crontab(cron_expr)
    except Exception as e:
        raise ValueError(f"Invalid cron expression '{cron_expr}': {e}") from e

    scheduler.add_job(callable_fn, trigger=trigger, id=job_id, replace_existing=True)
    logger.info(f"Scheduled preset {preset_id} with cron '{cron_expr}'")
    return job_id


def unschedule_preset(preset_id: int) -> None:
    job_id = f"preset:{preset_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
