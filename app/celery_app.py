"""Optional Celery integration.

Entirely optional: the app runs fine without Celery or a broker, using
FastAPI BackgroundTasks instead (see app/routes/train.py). If you *do*
want distributed/multi-worker training jobs:

    pip install celery redis
    export CELERY_BROKER_URL=redis://localhost:6379/0
    celery -A app.celery_app.celery worker --loglevel=info

Importing this module raises ImportError when Celery is not installed,
which routes/train.py catches to fall back to BackgroundTasks.
"""
from __future__ import annotations

import os
from pathlib import Path

from celery import Celery  # raises ImportError if Celery is absent -- handled by callers

BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", BROKER_URL)

celery = Celery("oct_app", broker=BROKER_URL, backend=RESULT_BACKEND)
celery.conf.update(task_track_started=True, task_serializer="json", result_serializer="json")


def celery_available(timeout: float = 1.0) -> bool:
    """True only if a broker is actually reachable, so we never queue a job
    into a broker that nothing is listening to.
    """
    if os.environ.get("DISABLE_CELERY", "").lower() in ("1", "true", "yes"):
        return False
    try:
        conn = celery.connection()
        conn.ensure_connection(max_retries=0, timeout=timeout)
        conn.release()
        return True
    except Exception:
        return False


@celery.task(name="oct_app.train")
def train_task(**kwargs):
    """Celery wrapper around the ordinary training loop.

    Note: the in-memory job registry is process-local, so when running
    under Celery the job progress shown in the web UI comes from the worker
    process. Point both at a shared store (Redis/DB) if you need live
    progress across processes.
    """
    from training.train_loop import train_model

    kwargs["data_root"] = Path(kwargs["data_root"])
    return train_model(**kwargs)
