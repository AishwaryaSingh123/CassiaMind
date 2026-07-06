from celery.schedules import crontab

from app.config import get_settings
from app.tasks.celery_app import celery_app

settings = get_settings()
interval = settings.PLATFORM_SYNC_INTERVAL_MINUTES

celery_app.conf.beat_schedule = {
    "sync-all-platform-links": {
        "task": "app.tasks.import_games.sync_all_active_users",
        "schedule": crontab(minute=f"*/{interval}"),
    },
}
