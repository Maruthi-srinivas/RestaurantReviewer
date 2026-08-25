from celery import Celery

from app.core.config import settings

celery = Celery(
    "foodbussiness",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "evaluate-campaigns-hourly": {
            "task": "app.workers.tasks.evaluate_all_campaigns",
            "schedule": 3600.0,
        }
    },
)
