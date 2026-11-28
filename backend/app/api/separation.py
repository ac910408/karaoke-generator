"""Etapa 1 vía API: trabajos de separación, progreso SSE y reproducción de stems."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel

from app.config import MODELS_DIR, SONGS_DIR
from app.hardware import detect_hardware
from app.jobs import (
    SSE_HEADERS,
    TERMINAL_STATUSES,
    SeparationJob,
    SeparationJobSnapshot,
    job_registry,
    sse_event,
)
from app.model_manager import ModelNotAvailableError, ModelSpec, model_manager
from app.separator import (
    INSTRUMENTAL_FILENAME,
    METADATA_FILENAME,
    SUPPORTED_EXTENSIONS,
    VOCALS_FILENAME,
    read_audio_metadata,
    separate_file,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["separation"])

POLL_INTERVAL_SECONDS = 0.3
STREAM_CHUNK = 256 * 1024


class StartSeparationRequest(BaseModel):
    input_path: str
    model_id: str


class SongSummary(BaseModel):
    id: str
    title: str
    artist: str
    album: str | None = None
    duration_seconds: float | None = None
    sample_rate: int | None = None
    model_name: str | None = None
    created_at: str | None = None
    song_dir: str
    instrumental_url: str
    vocals_url: str


def _format_eta(hardware_cuda: bool, spec: ModelSpec, duration_seconds: float) -> float:
    factor = spec.speed_gpu if hardware_cuda else spec.speed_cpu
    return round(max(duration_seconds / max(factor, 0.05), 4.0), 1)


def _run_job(job: SeparationJob, spec: ModelSpec, input_path: Path, realtime_factor: float) -> None:
    job.update(status="running", phase="Separando", message="Preparando la separación")

    try:
        result = separate_file(
            input_path=input_path,
            spec=spec,
            models_dir=MODELS_DIR,
            songs_dir=SONGS_DIR,
            report=job.report,
            realtime_factor=realtime_factor,
        )

        song_segment = quote(result.song_id)
        job.update(
            status="done",
            phase="Listo",
            progress=100.0,
            message="Separación completada",
            song_id=result.song_id,
            song_dir=str(result.song_dir),
            outputs={
                "instrumental": f"/songs/{song_segment}/audio/instrumental",
                "vocals": f"/songs/{song_segment}/audio/vocals",
            },
            metadata=result.metadata.model_dump(),
            finished_at=datetime.now(UTC).isoformat(),
        )
    except Exception as exc:  # noqa: BLE001 - se reporta al cliente
        logger.exception("Fallo durante la separación")
        job.update(
            status="error",
            phase="Error",
            error=str(exc),
            message=str(exc),
            finished_at=datetime.now(UTC).isoformat(),
        )


@router.post(
    "/separation/jobs",
    response_model=SeparationJobSnapshot,
    status_code=202,
    summary="Inicia la Etapa 1 para un archivo",
)
def start_separation(request: StartSeparationRequest) -> SeparationJobSnapshot:
    input_path = Path(request.input_path)

    if not input_path.is_file():
        raise HTTPException(status_code=400, detail="El archivo indicado no existe.")
    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Solo se admiten archivos .mp3 o .flac.")

    try:
        spec = model_manager.ensure_downloaded(request.model_id)
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    try:
        metadata = read_audio_metadata(input_path)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    hardware = detect_hardware()
    use_gpu = hardware.cuda_available or hardware.onnx_cuda_available
    eta = _format_eta(use_gpu, spec, metadata.duration_seconds)

    job = job_registry.create(
        input_path=str(input_path),
        model_id=spec.id,
        model_name=spec.name,
        metadata=metadata.model_dump(),
        eta_seconds=eta,
    )

    job_registry.submit(
        job,
        _run_job,
        job,
        spec,
        input_path,
        spec.speed_gpu if use_gpu else spec.speed_cpu,
    )

    return job.snapshot()


@router.get(
    "/separation/jobs/{job_id}",
    response_model=SeparationJobSnapshot,
    summary="Estado actual del trabajo",
)
def get_job(job_id: str) -> SeparationJobSnapshot:
    try:
        return job_registry.get(job_id).snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.") from exc


@router.get(
    "/separation/jobs/{job_id}/events",
    summary="Progreso de la separación (Server-Sent Events)",
)
def job_events(job_id: str) -> StreamingResponse:
    try:
        job = job_registry.get(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.") from exc

    async def generator():  # type: ignore[no-untyped-def]
        last_version = -1
        while True:
            snapshot = job.snapshot()
            if snapshot.version != last_version:
                last_version = snapshot.version
                yield sse_event(snapshot.model_dump())

            if snapshot.status in TERMINAL_STATUSES:
                break

            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    return StreamingResponse(generator(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.get("/songs", response_model=list[SongSummary], summary="Canciones procesadas")
def list_songs() -> list[SongSummary]:
    if not SONGS_DIR.is_dir():
        return []

    songs: list[SongSummary] = []

    for folder in sorted(SONGS_DIR.iterdir(), reverse=True):
        if not folder.is_dir():
            continue
        if not (folder / INSTRUMENTAL_FILENAME).is_file():
            continue
        if not (folder / VOCALS_FILENAME).is_file():
            continue

        record: dict[str, Any] = {}
        metadata_file = folder / METADATA_FILENAME
        if metadata_file.is_file():
            try:
                record = json.loads(metadata_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                logger.warning("metadata.json inválido en %s", folder)

        segment = quote(folder.name)
        songs.append(
            SongSummary(
                id=folder.name,
                title=str(record.get("title") or folder.name),
                artist=str(record.get("artist") or "Desconocido"),
                album=record.get("album"),
                duration_seconds=record.get("duration_seconds"),
                sample_rate=record.get("sample_rate"),
                model_name=record.get("model_name"),
                created_at=record.get("created_at"),
                song_dir=str(folder),
                instrumental_url=f"/songs/{segment}/audio/instrumental",
                vocals_url=f"/songs/{segment}/audio/vocals",
            )
        )

    return songs


def _audio_response(request: Request, path: Path, media_type: str = "audio/flac"):
    """Sirve audio con soporte de Range para que el navegador pueda buscar."""
    file_size = path.stat().st_size
    range_header = request.headers.get("range")

    if not range_header:
        return FileResponse(
            path, media_type=media_type, headers={"Accept-Ranges": "bytes"}
        )

    match = re.match(r"bytes=(\d*)-(\d*)", range_header)
    if match is None:
        return FileResponse(
            path, media_type=media_type, headers={"Accept-Ranges": "bytes"}
        )

    start_raw, end_raw = match.groups()
    start = int(start_raw) if start_raw else 0
    end = int(end_raw) if end_raw else file_size - 1

    if start >= file_size:
        return Response(
            status_code=416, headers={"Content-Range": f"bytes */{file_size}"}
        )

    end = min(end, file_size - 1)
    if end < start:
        return Response(
            status_code=416, headers={"Content-Range": f"bytes */{file_size}"}
        )

    length = end - start + 1

    def iterator():  # type: ignore[no-untyped-def]
        with path.open("rb") as handle:
            handle.seek(start)
            remaining = length
            while remaining > 0:
                chunk = handle.read(min(STREAM_CHUNK, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(length),
    }

    return StreamingResponse(
        iterator(), status_code=206, media_type=media_type, headers=headers
    )


@router.get("/songs/{song_id}/audio/{stem}", summary="Audio de un stem para reproducción")
def get_stem_audio(
    song_id: str,
    stem: Literal["instrumental", "vocals"],
    request: Request,
):
    song_dir = (SONGS_DIR / song_id).resolve()
    root = SONGS_DIR.resolve()

    if root not in song_dir.parents or not song_dir.is_dir():
        raise HTTPException(status_code=404, detail="Canción no encontrada.")

    filename = INSTRUMENTAL_FILENAME if stem == "instrumental" else VOCALS_FILENAME
    audio_path = song_dir / filename

    if not audio_path.is_file():
        raise HTTPException(status_code=404, detail="Stem no disponible.")

    return _audio_response(request, audio_path)
