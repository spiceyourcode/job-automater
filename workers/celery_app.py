"""Celery application — configure once, import everywhere."""
import sys

from celery import Celery
from celery.schedules import crontab
from celery.signals import beat_init, worker_init

from config import settings
from sentry_setup import init_sentry

app = Celery(
    "workers",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "tasks.health",
        "tasks.collect_source",
        "tasks.collect_bridge",
        "tasks.normalize_jobs",
        "tasks.match_score",
        "tasks.generate_docs",
        "tasks.submit_application",
        "tasks.monitor_email",
        "tasks.enrich_company",
        "tasks.reindex_cv",
        "tasks.parse_cv",
        "tasks.weekly_digest",
        "tasks.interview_prep",
        "tasks.video_cover",
        "tasks.followup_reminder",
        "tasks.purge_old_jobs",
    ],
)

# Prefork/billiard on Windows hits WinError 6 (invalid handle) and drops tasks.
_conf: dict = {
    "task_serializer": "json",
    "accept_content": ["json"],
    "result_serializer": "json",
    "timezone": "UTC",
    "enable_utc": True,
    "task_track_started": True,
    "worker_prefetch_multiplier": 1,
    "task_acks_late": True,
    "beat_schedule": {
        "weekly-digest-hourly": {
            "task": "tasks.weekly_digest",
            "schedule": crontab(minute=5),
        },
        "followup-reminder-hourly": {
            "task": "tasks.followup_reminder",
            "schedule": crontab(minute=15),
        },
        "purge-old-jobs-daily": {
            "task": "tasks.purge_old_jobs",
            "schedule": crontab(minute=30, hour=3),
        },
    },
}
if sys.platform == "win32":
    _conf["worker_pool"] = "solo"
    _conf["worker_concurrency"] = 1

app.conf.update(**_conf)

worker_init.connect(init_sentry)
beat_init.connect(init_sentry)
