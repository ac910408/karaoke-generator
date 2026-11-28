"""Etapa 1: separación de una canción en instrumental y voz.

El pipeline es: leer metadatos -> copiar el original a `songs/<Artista - Cancion>/`
-> separar con `audio-separator` -> normalizar duración/sample rate -> liberar VRAM.
"""

from __future__ import annotations

import gc
import json
import logging
import re
import shutil
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Self

import numpy as np
import soundfile as sf
from pydantic import BaseModel

from app.model_manager import ModelSpec

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".mp3", ".flac"}
INSTRUMENTAL_FILENAME = "instrumental.flac"
VOCALS_FILENAME = "vocals.flac"
METADATA_FILENAME = "metadata.json"

_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class AudioMetadata(BaseModel):
    title: str
    artist: str
    album: str | None = None
    duration_seconds: float
    sample_rate: int
    channels: int
    frames: int
    file_name: str


@dataclass
class SeparationResult:
    song_id: str
    song_dir: Path
    instrumental_path: Path
    vocals_path: Path
    metadata: AudioMetadata
    model_id: str
    model_name: str
    elapsed_seconds: float


def _read_tags(path: Path) -> dict[str, str]:
    try:
        from mutagen import File as MutagenFile

        audio = MutagenFile(str(path), easy=True)
        if audio is None or not audio.tags:
            return {}
    except Exception:  # noqa: BLE001 - etiquetas opcionales
        return {}

    def first(key: str) -> str:
        value = audio.tags.get(key)  # type: ignore[union-attr]
        if isinstance(value, list):
            return str(value[0]).strip() if value else ""
        return str(value).strip() if value else ""

    return {
        "title": first("title"),
        "artist": first("artist"),
        "album": first("album"),
    }


def read_audio_metadata(input_path: str | Path) -> AudioMetadata:
    """Lee etiquetas y datos técnicos del archivo de entrada."""
    path = Path(input_path)

    if not path.is_file():
        raise FileNotFoundError(f"No existe el archivo: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Formato no soportado ({path.suffix}). Usa .mp3 o .flac."
        )

    frames = 0
    sample_rate = 0
    channels = 0

    try:
        with sf.SoundFile(str(path)) as handle:
            frames = len(handle)
            sample_rate = handle.samplerate
            channels = handle.channels
    except Exception as exc:  # noqa: BLE001 - se intenta el respaldo con mutagen
        logger.warning("soundfile no pudo leer %s: %s", path.name, exc)

    if not frames or not sample_rate:
        from mutagen import File as MutagenFile

        info = MutagenFile(str(path)).info  # type: ignore[union-attr]
        sample_rate = int(getattr(info, "sample_rate", 44100) or 44100)
        channels = int(getattr(info, "channels", 2) or 2)
        frames = int(round(float(getattr(info, "length", 0) or 0) * sample_rate))

    tags = _read_tags(path)

    return AudioMetadata(
        title=tags.get("title") or path.stem,
        artist=tags.get("artist") or "Artista desconocido",
        album=tags.get("album") or None,
        duration_seconds=round(frames / sample_rate, 3) if sample_rate else 0.0,
        sample_rate=sample_rate,
        channels=channels,
        frames=frames,
        file_name=path.name,
    )


def _sanitize(value: str, fallback: str) -> str:
    cleaned = _INVALID_CHARS.sub("", value).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:120] or fallback


def song_folder_name(metadata: AudioMetadata) -> str:
    artist = _sanitize(metadata.artist, "Artista desconocido")
    title = _sanitize(metadata.title, "Sin titulo")
    return f"{artist} - {title}"


def _resample(data: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    try:
        import soxr

        return np.asarray(soxr.resample(data, source_rate, target_rate), dtype=np.float32)
    except ImportError:
        import librosa

        return np.asarray(
            librosa.resample(data.T, orig_sr=source_rate, target_sr=target_rate).T,
            dtype=np.float32,
        )


def _match_channels(data: np.ndarray, channels: int) -> np.ndarray:
    if data.ndim == 1:
        data = data[:, None]
    if data.shape[1] == channels:
        return data
    if channels == 1:
        return data.mean(axis=1, keepdims=True)
    if data.shape[1] == 1:
        return np.repeat(data, channels, axis=1)
    return data[:, :channels]


def _fit_frames(data: np.ndarray, frames: int) -> np.ndarray:
    if data.shape[0] == frames:
        return data
    if data.shape[0] > frames:
        return data[:frames]
    return np.pad(data, ((0, frames - data.shape[0]), (0, 0)))


def _prepare_stem(
    data: np.ndarray, source_rate: int, target_rate: int, channels: int, frames: int
) -> np.ndarray:
    prepared = _match_channels(np.asarray(data, dtype=np.float32), channels)
    if source_rate != target_rate:
        prepared = _resample(prepared, source_rate, target_rate)
    return _fit_frames(prepared, frames)


def release_vram() -> None:
    """Libera la caché de CUDA al terminar un proceso pesado."""
    gc.collect()

    try:
        import torch
    except ImportError:
        return

    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except RuntimeError:
        logger.debug("No se pudo liberar la memoria CUDA", exc_info=True)


class _PhaseTicker:
    """Avance aproximado dentro de una fase larga que no reporta progreso."""

    def __init__(
        self,
        report: Callable[[float, str], None],
        start: float,
        end: float,
        eta_seconds: float,
        message: str,
    ) -> None:
        self._report = report
        self._start = start
        self._end = end
        self._eta = max(eta_seconds, 3.0)
        self._message = message
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def __enter__(self) -> Self:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        started = time.monotonic()
        while not self._stop_event.wait(0.5):
            elapsed = time.monotonic() - started
            ratio = min(1.0, elapsed / self._eta)
            self._report(self._start + (self._end - self._start) * ratio, self._message)


def separate_file(
    *,
    input_path: str | Path,
    spec: ModelSpec,
    models_dir: Path,
    songs_dir: Path,
    report: Callable[[float, str], None] | None = None,
    realtime_factor: float = 5.0,
) -> SeparationResult:
    """Separa una canción en `instrumental.flac` y `vocals.flac`.

    Conserva exactamente la duración y el sample rate del archivo original.
    """
    emit = report or (lambda _percent, _message: None)
    started_at = time.monotonic()

    metadata = read_audio_metadata(input_path)
    emit(3, "Metadatos leídos")

    song_dir = songs_dir / song_folder_name(metadata)
    song_dir.mkdir(parents=True, exist_ok=True)

    source = Path(input_path).resolve()
    stored = song_dir / source.name
    if stored.resolve() != source:
        shutil.copy2(source, stored)

    emit(6, "Canción copiada a la carpeta del proyecto")

    # Import tardío: cargar torch/audio-separator es costoso.
    from audio_separator.separator import Separator

    raw_paths: list[str] = []

    try:
        separator = Separator(
            model_file_dir=str(models_dir),
            output_dir=str(song_dir),
            output_format="FLAC",
            # El escritor con soundfile reutiliza el subtype del archivo original, que
            # no es válido para FLAC cuando la entrada es MP3; FFmpeg lo convierte bien.
            use_soundfile=False,
            log_level=logging.WARNING,
        )

        emit(10, f"Cargando {spec.name}")
        separator.load_model(model_filename=spec.primary_file)
        emit(18, "Modelo cargado")

        custom_names = {stem.capitalize(): f"raw_{stem}" for stem in spec.stems}
        eta = max(metadata.duration_seconds / max(realtime_factor, 0.05), 4.0)

        with _PhaseTicker(emit, 18.0, 82.0, eta, "Separando voz e instrumental"):
            raw_paths = separator.separate(str(source), custom_names)

        emit(85, "Uniendo pistas")

        resolved: dict[str, Path] = {}
        for raw in raw_paths:
            candidate = Path(raw)
            if not candidate.is_absolute():
                candidate = song_dir / candidate.name
            if candidate.is_file():
                resolved[candidate.stem.lower()] = candidate

        stems = resolved
        vocals_raw = stems.get("raw_vocals")
        if vocals_raw is None:
            raise RuntimeError("El modelo no generó la pista de voz.")

        instrumental_raw = stems.get("raw_instrumental") or stems.get("raw_other")

        mix, mix_rate = sf.read(str(source), dtype="float32", always_2d=True)
        frames = mix.shape[0]
        channels = mix.shape[1]

        vocals_data, vocals_rate = sf.read(str(vocals_raw), dtype="float32", always_2d=True)
        vocals = _prepare_stem(vocals_data, vocals_rate, mix_rate, channels, frames)

        if instrumental_raw is not None:
            inst_data, inst_rate = sf.read(
                str(instrumental_raw), dtype="float32", always_2d=True
            )
            instrumental = _prepare_stem(inst_data, inst_rate, mix_rate, channels, frames)
        else:
            # Modelos que solo devuelven voz: la instrumental es la mezcla menos la voz.
            instrumental = (mix - vocals).astype(np.float32)

        instrumental_path = song_dir / INSTRUMENTAL_FILENAME
        vocals_path = song_dir / VOCALS_FILENAME

        emit(92, "Guardando instrumental y voz")
        sf.write(str(instrumental_path), instrumental, mix_rate, subtype="PCM_24")
        sf.write(str(vocals_path), vocals, mix_rate, subtype="PCM_24")

        for raw in stems.values():
            raw.unlink(missing_ok=True)
        for leftover in song_dir.glob("raw_*"):
            if leftover.is_file():
                leftover.unlink(missing_ok=True)

        emit(96, "Verificando duración y sample rate")
        for output in (instrumental_path, vocals_path):
            info = sf.info(str(output))
            if info.frames != frames or info.samplerate != mix_rate:
                raise RuntimeError(
                    f"{output.name} no conserva la duración original "
                    f"({info.frames} vs {frames} frames, {info.samplerate} vs {mix_rate} Hz)."
                )

        record = {
            "title": metadata.title,
            "artist": metadata.artist,
            "album": metadata.album,
            "duration_seconds": metadata.duration_seconds,
            "sample_rate": mix_rate,
            "channels": channels,
            "model_id": spec.id,
            "model_name": spec.name,
            "source_file": stored.name,
            "instrumental": INSTRUMENTAL_FILENAME,
            "vocals": VOCALS_FILENAME,
            "created_at": datetime.now(UTC).isoformat(),
        }
        (song_dir / METADATA_FILENAME).write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        emit(100, "Separación completada")

        return SeparationResult(
            song_id=song_dir.name,
            song_dir=song_dir,
            instrumental_path=instrumental_path,
            vocals_path=vocals_path,
            metadata=metadata.model_copy(update={"sample_rate": mix_rate, "channels": channels}),
            model_id=spec.id,
            model_name=spec.name,
            elapsed_seconds=round(time.monotonic() - started_at, 2),
        )
    finally:
        separator = None
        release_vram()
