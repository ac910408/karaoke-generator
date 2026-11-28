"""Catálogo curado de modelos libres y descarga bajo demanda en `models/`.

Los pesos nunca se incluyen en el repositorio: se descargan de los espejos oficiales
del proyecto `audio-separator` (que reflejan los repositorios de UVR y Demucs) y se
guardan en la carpeta local `models/` para reutilizarlos en futuras ejecuciones.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import requests
from pydantic import BaseModel, computed_field

from app.config import MODELS_DIR
from app.hardware import HardwareReport

logger = logging.getLogger(__name__)

MIRROR_URL = "https://github.com/nomadkaraoke/python-audio-separator/releases/download/model-configs"
CHUNK_SIZE = 256 * 1024


class ModelFile(BaseModel):
    filename: str
    size_bytes: int

    @property
    def url(self) -> str:
        return f"{MIRROR_URL}/{self.filename}"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def size_mb(self) -> float:
        return round(self.size_bytes / 1024**2, 1)


class ModelSpec(BaseModel):
    id: str
    name: str
    family: str
    tier: Literal["max_quality", "balanced", "fast", "versatile"]
    tier_label: str
    description: str
    quality_sdr: float
    quality_note: str
    min_vram_gb: int
    runs_on_cpu: bool
    license: str
    stems: list[str]
    primary_file: str
    config_file: str | None = None
    speed_gpu: float
    speed_cpu: float
    files: list[ModelFile]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def size_bytes(self) -> int:
        return sum(item.size_bytes for item in self.files)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def size_mb(self) -> float:
        return round(self.size_bytes / 1024**2, 1)


CATALOG: list[ModelSpec] = [
    ModelSpec(
        id="bs-roformer-1297",
        name="BS-RoFormer (ViperX 1297)",
        family="RoFormer",
        tier="max_quality",
        tier_label="Máxima limpieza",
        description=(
            "Separación más limpia entre voz e instrumental. Recomendado si la GPU "
            "tiene VRAM holgada; tarda algo más por canción."
        ),
        quality_sdr=11.77,
        quality_note="SDR de voz 11.77 dB · referencia de calidad de la comunidad",
        min_vram_gb=8,
        runs_on_cpu=False,
        license="Pesos públicos (comunidad UVR)",
        stems=["vocals", "instrumental"],
        primary_file="model_bs_roformer_ep_317_sdr_12.9755.ckpt",
        config_file="model_bs_roformer_ep_317_sdr_12.9755.yaml",
        speed_gpu=2.2,
        speed_cpu=0.1,
        files=[
            ModelFile(filename="model_bs_roformer_ep_317_sdr_12.9755.ckpt", size_bytes=639331213),
            ModelFile(filename="model_bs_roformer_ep_317_sdr_12.9755.yaml", size_bytes=2273),
        ],
    ),
    ModelSpec(
        id="mel-band-roformer-vocals",
        name="Mel-Band RoFormer (vocals)",
        family="RoFormer",
        tier="balanced",
        tier_label="Equilibrado",
        description=(
            "Muy buena definición de voz con menor huella que BS-RoFormer. "
            "Buen equilibrio entre calidad y consumo de VRAM."
        ),
        quality_sdr=12.6,
        quality_note="SDR de voz 12.6 dB · Mel-Band entrenado para voces",
        min_vram_gb=6,
        runs_on_cpu=False,
        license="Pesos públicos (comunidad UVR)",
        stems=["vocals", "other"],
        primary_file="vocals_mel_band_roformer.ckpt",
        config_file="vocals_mel_band_roformer.yaml",
        speed_gpu=2.0,
        speed_cpu=0.1,
        files=[
            ModelFile(filename="vocals_mel_band_roformer.ckpt", size_bytes=913106900),
            ModelFile(filename="vocals_mel_band_roformer.yaml", size_bytes=944),
        ],
    ),
    ModelSpec(
        id="kim-vocal-2",
        name="Kim Vocal 2 (MDX-Net)",
        family="MDX-Net",
        tier="fast",
        tier_label="Rápido y ligero",
        description=(
            "Descarga pequeña y baja latencia. Funciona bien en GPU básica "
            "e incluso en CPU moderna."
        ),
        quality_sdr=10.18,
        quality_note="SDR de voz 10.18 dB · el clásico equilibrado de UVR",
        min_vram_gb=2,
        runs_on_cpu=True,
        license="Uso libre (UVR)",
        stems=["vocals", "instrumental"],
        primary_file="Kim_Vocal_2.onnx",
        speed_gpu=9.0,
        speed_cpu=0.8,
        files=[ModelFile(filename="Kim_Vocal_2.onnx", size_bytes=66759214)],
    ),
    ModelSpec(
        id="uvr-mdx-inst-hq3",
        name="UVR-MDX-NET Inst HQ 3",
        family="MDX-Net",
        tier="fast",
        tier_label="Rápido y ligero",
        description=(
            "Pensado para conservar la instrumental con la máxima fidelidad "
            "posible en modelos ligeros."
        ),
        quality_sdr=15.42,
        quality_note="SDR de instrumental 15.42 dB · muy alto para su tamaño",
        min_vram_gb=2,
        runs_on_cpu=True,
        license="Uso libre (UVR)",
        stems=["instrumental", "vocals"],
        primary_file="UVR-MDX-NET-Inst_HQ_3.onnx",
        speed_gpu=9.0,
        speed_cpu=0.8,
        files=[ModelFile(filename="UVR-MDX-NET-Inst_HQ_3.onnx", size_bytes=66759214)],
    ),
    ModelSpec(
        id="demucs-htdemucs",
        name="Demucs v4 (htdemucs)",
        family="Demucs",
        tier="versatile",
        tier_label="Versátil · MIT",
        description=(
            "Licencia MIT y comportamiento estable en distintos géneros. Separa "
            "cuatro pistas y se combinan para obtener la instrumental."
        ),
        quality_sdr=9.87,
        quality_note="SDR de voz 9.87 dB · referencia académica abierta",
        min_vram_gb=4,
        runs_on_cpu=True,
        license="MIT",
        stems=["vocals", "drums", "bass", "other"],
        primary_file="htdemucs.yaml",
        config_file="htdemucs.yaml",
        speed_gpu=8.0,
        speed_cpu=0.3,
        files=[
            ModelFile(filename="955717e8-8726e21a.th", size_bytes=84141911),
            ModelFile(filename="htdemucs.yaml", size_bytes=21),
        ],
    ),
]

CATALOG_BY_ID: dict[str, ModelSpec] = {spec.id: spec for spec in CATALOG}


class ModelNotAvailableError(RuntimeError):
    """El modelo no está descargado o no existe."""


class DownloadState(BaseModel):
    model_id: str
    status: Literal["idle", "downloading", "done", "error"]
    downloaded_bytes: int = 0
    total_bytes: int = 0
    percent: float = 0.0
    speed_bps: float = 0.0
    current_file: str | None = None
    error: str | None = None
    updated_at: str = ""
    version: int = 0

    def as_event(self) -> dict[str, object]:
        return self.model_dump()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def recommend_model(hardware: HardwareReport) -> tuple[ModelSpec, str, str]:
    """Elige modelo y dispositivo según el hardware detectado."""
    gpu = hardware.gpu
    vram = gpu.vram_total_gb or 0.0

    if hardware.cuda_available and vram >= 8:
        return (
            CATALOG_BY_ID["bs-roformer-1297"],
            "cuda",
            f"GPU «{gpu.name}» con {vram:.1f} GB de VRAM: hay margen para el modelo "
            "de máxima limpieza.",
        )

    if hardware.cuda_available and vram >= 6:
        return (
            CATALOG_BY_ID["mel-band-roformer-vocals"],
            "cuda",
            f"GPU «{gpu.name}» con {vram:.1f} GB de VRAM: Mel-Band RoFormer da muy "
            "buena voz sin apurar la memoria.",
        )

    if hardware.cuda_available:
        return (
            CATALOG_BY_ID["uvr-mdx-inst-hq3"],
            "cuda",
            f"GPU «{gpu.name}» con {vram:.1f} GB de VRAM: se prioriza un modelo "
            "ligero acelerado por CUDA.",
        )

    if hardware.onnx_cuda_available:
        return (
            CATALOG_BY_ID["uvr-mdx-inst-hq3"],
            "cuda",
            "La GPU no está disponible desde PyTorch, pero ONNX Runtime sí expone "
            "CUDA: se usarán modelos MDX-Net acelerados.",
        )

    if hardware.cpu_physical_cores >= 8 and hardware.ram_total_gb >= 16:
        return (
            CATALOG_BY_ID["kim-vocal-2"],
            "cpu",
            f"Sin GPU NVIDIA: {hardware.cpu_physical_cores} núcleos y "
            f"{hardware.ram_total_gb:.0f} GB de RAM bastan para el modelo ligero en CPU.",
        )

    return (
        CATALOG_BY_ID["kim-vocal-2"],
        "cpu",
        "Sin GPU NVIDIA: se usará el modelo ligero en CPU (más lento, misma calidad).",
    )


class ModelManager:
    """Descarga y controla la caché local de pesos."""

    def __init__(self, models_dir: Path | None = None) -> None:
        self.models_dir = models_dir or MODELS_DIR
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._states: dict[str, DownloadState] = {}
        self._threads: dict[str, threading.Thread] = {}

    # -- catálogo ---------------------------------------------------------
    def specs(self) -> list[ModelSpec]:
        return CATALOG

    def spec(self, model_id: str) -> ModelSpec:
        spec = CATALOG_BY_ID.get(model_id)
        if spec is None:
            raise ModelNotAvailableError(f"Modelo desconocido: {model_id}")
        return spec

    # -- caché ------------------------------------------------------------
    def is_downloaded(self, model_id: str) -> bool:
        spec = self.spec(model_id)
        for item in spec.files:
            path = self.models_dir / item.filename
            if not path.is_file() or path.stat().st_size != item.size_bytes:
                return False
        return True

    def downloaded_ids(self) -> list[str]:
        return [spec.id for spec in CATALOG if self.is_downloaded(spec.id)]

    def cached_bytes(self) -> int:
        total = 0
        for spec in CATALOG:
            for item in spec.files:
                path = self.models_dir / item.filename
                if path.is_file():
                    total += path.stat().st_size
        return total

    def primary_path(self, model_id: str) -> Path:
        spec = self.spec(model_id)
        if not self.is_downloaded(model_id):
            raise ModelNotAvailableError(
                f"El modelo «{spec.name}» no está descargado todavía."
            )
        return self.models_dir / spec.primary_file

    def ensure_downloaded(self, model_id: str) -> ModelSpec:
        spec = self.spec(model_id)
        if not self.is_downloaded(model_id):
            raise ModelNotAvailableError(
                f"El modelo «{spec.name}» no está descargado todavía."
            )
        return spec

    # -- descarga ---------------------------------------------------------
    def state(self, model_id: str) -> DownloadState:
        spec = self.spec(model_id)

        with self._lock:
            current = self._states.get(model_id)
            if current is not None:
                return current.model_copy()

        if self.is_downloaded(model_id):
            return DownloadState(
                model_id=model_id,
                status="done",
                downloaded_bytes=spec.size_bytes,
                total_bytes=spec.size_bytes,
                percent=100.0,
                updated_at=_now(),
            )

        return DownloadState(
            model_id=model_id,
            status="idle",
            total_bytes=spec.size_bytes,
            updated_at=_now(),
        )

    def start_download(self, model_id: str) -> DownloadState:
        spec = self.spec(model_id)

        with self._lock:
            current = self._states.get(model_id)
            if current is not None and current.status == "downloading":
                return current.model_copy()

            state = DownloadState(
                model_id=model_id,
                status="downloading",
                total_bytes=spec.size_bytes,
                updated_at=_now(),
                version=(current.version + 1) if current else 1,
            )
            self._states[model_id] = state

            thread = threading.Thread(
                target=self._download_worker,
                args=(spec,),
                name=f"model-download-{model_id}",
                daemon=True,
            )
            self._threads[model_id] = thread
            thread.start()

            return state.model_copy()

    def _update(self, model_id: str, **fields: object) -> None:
        with self._lock:
            state = self._states.get(model_id)
            if state is None:
                return
            for key, value in fields.items():
                setattr(state, key, value)
            state.updated_at = _now()
            state.version += 1

    def _download_worker(self, spec: ModelSpec) -> None:
        already = 0
        for item in spec.files:
            path = self.models_dir / item.filename
            if path.is_file() and path.stat().st_size == item.size_bytes:
                already += item.size_bytes

        self._update(
            spec.id,
            downloaded_bytes=already,
            percent=round(100 * already / spec.size_bytes, 2),
        )
        started = time.monotonic()

        try:
            for item in spec.files:
                path = self.models_dir / item.filename
                if path.is_file() and path.stat().st_size == item.size_bytes:
                    continue

                self._update(spec.id, current_file=item.filename)
                self._download_file(spec, item, started=started, already=already)

            elapsed = max(time.monotonic() - started, 0.001)
            downloaded = self.state(spec.id).downloaded_bytes - already
            self._update(
                spec.id,
                status="done",
                downloaded_bytes=spec.size_bytes,
                percent=100.0,
                speed_bps=round(max(downloaded, 0) / elapsed, 1),
                current_file=None,
                error=None,
            )
            logger.info("Modelo descargado: %s", spec.name)
        except Exception as exc:  # noqa: BLE001 - se reporta al cliente
            logger.exception("Fallo al descargar el modelo %s", spec.id)
            self._update(spec.id, status="error", error=str(exc), current_file=None)

    def _download_file(
        self, spec: ModelSpec, item: ModelFile, *, started: float, already: int
    ) -> None:
        target = self.models_dir / item.filename
        partial = target.with_name(f"{target.name}.part")

        with requests.get(item.url, stream=True, timeout=(30, 120)) as response:
            response.raise_for_status()

            with partial.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if not chunk:
                        continue
                    handle.write(chunk)

                    with self._lock:
                        state = self._states.get(spec.id)
                        if state is None:
                            continue
                        state.downloaded_bytes += len(chunk)
                        state.percent = round(
                            min(99.9, 100 * state.downloaded_bytes / max(state.total_bytes, 1)),
                            2,
                        )
                        elapsed = max(time.monotonic() - started, 0.001)
                        state.speed_bps = round(
                            max(state.downloaded_bytes - already, 0) / elapsed, 1
                        )
                        state.updated_at = _now()
                        state.version += 1

        received = partial.stat().st_size if partial.exists() else 0
        if received != item.size_bytes:
            partial.unlink(missing_ok=True)
            raise OSError(
                f"Descarga incompleta de {item.filename}: {received} de {item.size_bytes} bytes"
            )

        partial.replace(target)


model_manager = ModelManager()
