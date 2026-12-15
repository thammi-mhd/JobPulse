from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "jobpulse",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=(
        "app.workers.matching_tasks",
        "app.workers.monitoring_tasks",
        "app.workers.notification_tasks",
        "app.workers.resume_tasks",
    ),
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)
celery_app.conf.beat_schedule = {
    "sync-active-job-sources": {
        "task": "app.workers.monitoring_tasks.sync_active_sources",
        "schedule": 3600,
    },
}