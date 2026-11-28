"""Trabajos largos en segundo plano con progreso observable vía SSE."""

from __future__ import annotations

import json
import threading
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel

JobStatus = Literal["queued", "running", "done", "error"]
TERMINAL_STATUSES = {"done", "error"}

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def sse_event(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"


class SeparationJobSnapshot(BaseModel):
    id: str
    status: JobStatus
    phase: str
    message: str
    progress: float
    model_id: str
    model_name: str
    input_file: str
    metadata: dict[str, Any] | None = None
    song_id: str | None = None
    song_dir: str | None = None
    outputs: dict[str, str] = {}
    error: str | None = None
    eta_seconds: float | None = None
    elapsed_seconds: float = 0.0
    started_at: str | None = None
    finished_at: str | None = None
    version: int = 0


class SeparationJob:
    def __init__(
        self,
        *,
        input_path: str,
        model_id: str,
        model_name: str,
        metadata: dict[str, Any] | None = None,
        eta_seconds: float | None = None,
    ) -> None:
        self.id = uuid.uuid4().hex[:12]
        self.input_file = input_path
        self.model_id = model_id
        self.model_name = model_name
        self.metadata = metadata
        self.eta_seconds = eta_seconds
        self.status: JobStatus = "queued"
        self.phase = "En cola"
        self.message = "Esperando para empezar"
        self.progress = 0.0
        self.song_id: str | None = None
        self.song_dir: str | None = None
        self.outputs: dict[str, str] = {}
        self.error: str | None = None
        self.started_at = _now()
        self.finished_at: str | None = None
        self.version = 0

        self._lock = threading.Lock()
        self._monotonic_start = time.monotonic()

    # -- actualizaciones ---------------------------------------------------
    def update(self, **fields: Any) -> None:
        with self._lock:
            for key, value in fields.items():
                setattr(self, key, value)
            self.version += 1

    def report(self, percent: float, message: str | None = None) -> None:
        with self._lock:
            self.progress = max(self.progress, min(float(percent), 100.0))
            if message:
                self.message = message
            self.version += 1

    def snapshot(self) -> SeparationJobSnapshot:
        with self._lock:
            return SeparationJobSnapshot(
                id=self.id,
                status=self.status,
                phase=self.phase,
                message=self.message,
                progress=round(self.progress, 1),
                model_id=self.model_id,
                model_name=self.model_name,
                input_file=self.input_file,
                metadata=self.metadata,
                song_id=self.song_id,
                song_dir=self.song_dir,
                outputs=dict(self.outputs),
                error=self.error,
                eta_seconds=self.eta_seconds,
                elapsed_seconds=round(time.monotonic() - self._monotonic_start, 1),
                started_at=self.started_at,
                finished_at=self.finished_at,
                version=self.version,
            )


class JobRegistry:
    """Registro en memoria de trabajos de separación."""

    def __init__(self) -> None:
        self._jobs: dict[str, SeparationJob] = {}
        self._lock = threading.Lock()

    def create(self, **kwargs: Any) -> SeparationJob:
        job = SeparationJob(**kwargs)
        with self._lock:
            self._jobs[job.id] = job
            # Se conservan los últimos 30 trabajos para no crecer sin límite.
            if len(self._jobs) > 30:
                oldest = list(self._jobs)[0]
                self._jobs.pop(oldest, None)
        return job

    def get(self, job_id: str) -> SeparationJob:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def submit(self, job: SeparationJob, target: Callable[..., None], *args: Any) -> None:
        thread = threading.Thread(
            target=target,
            args=args,
            name=f"separation-{job.id}",
            daemon=True,
        )
        thread.start()


job_registry = JobRegistry()
