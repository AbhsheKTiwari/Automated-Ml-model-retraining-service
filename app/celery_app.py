"""
Celery application configuration.
Uses RabbitMQ as message broker.
"""
from celery import Celery
from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND

# Create Celery app
celery_app = Celery(
    "ml_retraining",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=["app.tasks.celery_tasks"]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    worker_prefetch_multiplier=1,
    
    # Beat schedule for periodic monitoring
    beat_schedule={
        "check-performance-every-30-seconds": {
            "task": "app.tasks.celery_tasks.check_performance_task",
            "schedule": 30.0,  # Every 30 seconds
        },
    },
)

# Windows-specific settings
celery_app.conf.worker_pool = "solo"  # Required for Windows
