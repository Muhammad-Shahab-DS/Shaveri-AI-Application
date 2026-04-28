from celery import Celery
from backend.config import settings

celery_app = Celery(
    "shaveri",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutes max per task
    worker_max_tasks_per_child=100,
    worker_prefetch_multiplier=1,
)

celery_app.conf.include = [
    "backend.tasks.scraping_tasks",
    "backend.tasks.embedding_tasks",
    "backend.tasks.notification_tasks",
]
