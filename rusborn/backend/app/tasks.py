"""
Celery task registry. Phase 0: one no-op example task proving the worker
connects and runs. Phase 2/3 add `process_content`; later phases add
notification and cost-report tasks.
"""
import logging

from app.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.ping")
def ping() -> str:
    logger.info("ping task executed")
    return "pong"
