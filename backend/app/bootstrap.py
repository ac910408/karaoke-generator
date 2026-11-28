"""Arranque: rutas de FFmpeg y carpetas de trabajo.

`audio-separator` y `pydub` invocan el binario `ffmpeg` desde el PATH. El paquete
`static-ffmpeg` lo descarga la primera vez y aquí lo dejamos disponible sin exigir
una instalación manual en el sistema.
"""

from __future__ import annotations

import logging
import shutil

from app.config import MODELS_DIR, SONGS_DIR

logger = logging.getLogger(__name__)

_ffmpeg_ready = False


def ensure_ffmpeg() -> bool:
    global _ffmpeg_ready

    if _ffmpeg_ready:
        return True

    if shutil.which("ffmpeg"):
        _ffmpeg_ready = True
        return True

    try:
        import static_ffmpeg

        static_ffmpeg.add_paths()
        _ffmpeg_ready = True
    except Exception:  # noqa: BLE001 - la falta de ffmpeg no debe tumbar el servidor
        logger.warning("No se pudo preparar FFmpeg; la separación de audio fallará.")

    return _ffmpeg_ready


def ensure_directories() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    SONGS_DIR.mkdir(parents=True, exist_ok=True)
