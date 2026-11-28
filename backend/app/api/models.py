"""Catálogo de modelos, descargas con progreso SSE y recomendación por hardware."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.hardware import HardwareReport, detect_hardware
from app.jobs import SSE_HEADERS, TERMINAL_STATUSES, sse_event
from app.model_manager import (
    DownloadState,
    ModelManager,
    ModelNotAvailableError,
    ModelSpec,
    model_manager,
    recommend_model,
)

router = APIRouter(tags=["models"])

POLL_INTERVAL_SECONDS = 0.25


class ModelEntry(ModelSpec):
    downloaded: bool
    download: DownloadState


class ModelCatalogResponse(BaseModel):
    hardware: HardwareReport
    recommended_model_id: str
    recommended_device: str
    recommendation_reason: str
    downloaded_ids: list[str]
    cached_bytes: int
    models: list[ModelEntry]


def _manager() -> ModelManager:
    return model_manager


@router.get("/models", response_model=ModelCatalogResponse, summary="Catálogo y estado")
def list_models() -> ModelCatalogResponse:
    manager = _manager()
    hardware = detect_hardware()
    recommended, device, reason = recommend_model(hardware)

    return ModelCatalogResponse(
        hardware=hardware,
        recommended_model_id=recommended.id,
        recommended_device=device,
        recommendation_reason=reason,
        downloaded_ids=manager.downloaded_ids(),
        cached_bytes=manager.cached_bytes(),
        models=[
            ModelEntry(
                **spec.model_dump(),
                downloaded=manager.is_downloaded(spec.id),
                download=manager.state(spec.id),
            )
            for spec in manager.specs()
        ],
    )


@router.post(
    "/models/{model_id}/download",
    response_model=DownloadState,
    summary="Inicia la descarga de un modelo",
)
def start_download(model_id: str) -> DownloadState:
    try:
        return _manager().start_download(model_id)
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/models/{model_id}/download/events",
    summary="Progreso de descarga (Server-Sent Events)",
)
def download_events(model_id: str) -> StreamingResponse:
    manager = _manager()

    try:
        manager.spec(model_id)
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    async def generator():  # type: ignore[no-untyped-def]
        last_version = -1
        while True:
            state = manager.state(model_id)
            if state.version != last_version:
                last_version = state.version
                yield sse_event(state.as_event())

            if state.status in TERMINAL_STATUSES:
                break
            if state.status == "idle":
                break

            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    return StreamingResponse(generator(), media_type="text/event-stream", headers=SSE_HEADERS)
