"""
Celery app wired to Redis (broker + result backend). Worker entrypoint:

    celery -A app.celery_app worker --loglevel=info

Task modules (ingestion, notifications, etc.) register themselves via the
`include` list below as later phases add them.
"""
from celery import Celery

from app.config import settings
from app.logging_config import configure_logging

configure_logging()

celery_app = Celery(
    "rusborn",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    # Phase 3 will tighten these per-task for long-running video jobs.
    task_time_limit=60 * 30,
    task_soft_time_limit=60 * 25,
)
