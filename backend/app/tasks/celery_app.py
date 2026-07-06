from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "caissaminds",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_BROKER_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.conf.imports = (
    "app.tasks.post_game",
    "app.tasks.import_games",
    "app.tasks.sync_scheduler",
)
