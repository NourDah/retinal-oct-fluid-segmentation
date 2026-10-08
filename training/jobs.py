"""In-memory job registry for background training runs.

Simple process-local dict keyed by job_id. Sufficient for a single-worker
demo app (BackgroundTasks); swap for Celery + Redis (or a DB-backed table)
if you need multi-worker/distributed job tracking -- the JobRecord shape
below is what routes/train.py and the training loop agree on.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional


@dataclass
class JobRecord:
    job_id: str
    status: str = "queued"  # queued | running | completed | failed
    compute_mode: str = ""
    encoder_name: str = ""
    model_name: str = ""
    version: str = ""
    epoch: int = 0
    total_epochs: int = 0
    loss: Optional[float] = None
    dice: Optional[float] = None  # primary: lesion-wise macro Dice
    dice_per_class: Optional[dict] = None
    message: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def as_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "compute_mode": self.compute_mode,
            "encoder_name": self.encoder_name,
            "model_name": self.model_name,
            "version": self.version,
            "epoch": self.epoch,
            "total_epochs": self.total_epochs,
            "loss": self.loss,
            "dice": self.dice,
            "dice_per_class": self.dice_per_class,
            "message": self.message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class JobRegistry:
    def __init__(self):
        self._jobs: Dict[str, JobRecord] = {}
        self._lock = threading.Lock()

    def create(self, **kwargs) -> JobRecord:
        job_id = str(uuid.uuid4())
        record = JobRecord(job_id=job_id, **kwargs)
        with self._lock:
            self._jobs[job_id] = record
        return record

    def update(self, job_id: str, **kwargs) -> None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                return
            for k, v in kwargs.items():
                setattr(record, k, v)
            record.updated_at = datetime.now(timezone.utc).isoformat()

    def get(self, job_id: str) -> Optional[JobRecord]:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self):
        with self._lock:
            return [r.as_dict() for r in sorted(self._jobs.values(), key=lambda r: r.created_at, reverse=True)]


# Single process-wide registry instance.
job_registry = JobRegistry()
