"""Endpoint de salud usado por el frontend para verificar la conexión."""

import platform
import sys
import time
from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__
from app.config import SERVICE_NAME

router = APIRouter(tags=["health"])

_STARTED_AT = time.monotonic()


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    python_version: str
    python_executable: str
    platform: str
    uptime_seconds: float
    timestamp: str


@router.get("/health", response_model=HealthResponse, summary="Estado del backend")
def health() -> HealthResponse:
    """Devuelve el estado del servidor y la versión de Python en uso."""
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=__version__,
        python_version=platform.python_version(),
        python_executable=sys.executable,
        platform=f"{platform.system()} {platform.release()}",
        uptime_seconds=round(time.monotonic() - _STARTED_AT, 2),
        timestamp=datetime.now(UTC).isoformat(),
    )
