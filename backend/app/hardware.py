"""Detección del hardware local (GPU/VRAM, RAM y CPU).

Todas las comprobaciones son tolerantes a fallos: si PyTorch o nvidia-smi no están
disponibles, el informe refleja que no hay GPU en lugar de romper el servidor.
"""

from __future__ import annotations

import functools
import platform
import shutil
import subprocess
import sys

import psutil
from pydantic import BaseModel


class GpuInfo(BaseModel):
    available: bool
    name: str | None = None
    vram_total_gb: float | None = None
    vram_free_gb: float | None = None
    driver_version: str | None = None
    cuda_version: str | None = None
    source: str | None = None


class HardwareReport(BaseModel):
    os: str
    python_version: str
    python_executable: str
    cpu_model: str
    cpu_physical_cores: int
    cpu_logical_cores: int
    ram_total_gb: float
    ram_available_gb: float
    gpu: GpuInfo
    cuda_available: bool
    onnx_cuda_available: bool
    ffmpeg_available: bool


def _clean_gb(value: float) -> float:
    return round(value / 1024**3, 2)


@functools.lru_cache(maxsize=1)
def _cpu_model() -> str:
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except OSError:
            pass

    model = platform.processor()
    return model.strip() if model else "CPU desconocida"


@functools.lru_cache(maxsize=1)
def _nvidia_smi_info() -> dict[str, str]:
    try:
        output = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,driver_version",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return {}

    if not output:
        return {}

    parts = [part.strip() for part in output.splitlines()[0].split(",")]
    if len(parts) < 4:
        return {}

    return {
        "name": parts[0],
        "memory_total": parts[1],
        "memory_free": parts[2],
        "driver_version": parts[3],
    }


@functools.lru_cache(maxsize=1)
def _torch_probe() -> dict[str, object]:
    try:
        import torch
    except ImportError:
        return {"available": False}

    try:
        available = bool(torch.cuda.is_available())
        if not available:
            return {"available": False, "cuda_version": torch.version.cuda}

        props = torch.cuda.get_device_properties(0)
        return {
            "available": True,
            "name": props.name,
            "total_memory": float(props.total_memory),
            "cuda_version": torch.version.cuda,
        }
    except (RuntimeError, AssertionError):
        return {"available": False}


def _torch_free_vram() -> float | None:
    try:
        import torch

        if not torch.cuda.is_available():
            return None

        free_bytes, _ = torch.cuda.mem_get_info()
        return _clean_gb(float(free_bytes))
    except (ImportError, RuntimeError):
        return None


@functools.lru_cache(maxsize=1)
def _onnx_cuda_available() -> bool:
    try:
        import onnxruntime as ort

        return "CUDAExecutionProvider" in ort.get_available_providers()
    except ImportError:
        return False


def _gpu_info() -> GpuInfo:
    torch_probe = _torch_probe()
    smi = _nvidia_smi_info()

    if torch_probe.get("available"):
        return GpuInfo(
            available=True,
            name=str(torch_probe.get("name") or smi.get("name") or "GPU NVIDIA"),
            vram_total_gb=_clean_gb(float(torch_probe["total_memory"])),  # type: ignore[arg-type]
            vram_free_gb=_torch_free_vram(),
            driver_version=smi.get("driver_version"),
            cuda_version=str(torch_probe.get("cuda_version") or ""),
            source="torch",
        )

    if smi.get("memory_total"):
        try:
            total = float(smi["memory_total"])
            free = float(smi.get("memory_free") or 0)
        except ValueError:
            return GpuInfo(available=False)

        return GpuInfo(
            available=True,
            name=smi.get("name"),
            vram_total_gb=_clean_gb(total * 1024**2),
            vram_free_gb=_clean_gb(free * 1024**2),
            driver_version=smi.get("driver_version"),
            source="nvidia-smi",
        )

    return GpuInfo(available=False)


def detect_hardware() -> HardwareReport:
    """Inspecciona el equipo. La disponibilidad de CUDA se reutiliza entre llamadas."""
    from app.bootstrap import ensure_ffmpeg

    ensure_ffmpeg()

    memory = psutil.virtual_memory()
    gpu = _gpu_info()

    return HardwareReport(
        os=f"{platform.system()} {platform.release()}",
        python_version=platform.python_version(),
        python_executable=sys.executable,
        cpu_model=_cpu_model(),
        cpu_physical_cores=psutil.cpu_count(logical=False) or 1,
        cpu_logical_cores=psutil.cpu_count(logical=True) or 1,
        ram_total_gb=_clean_gb(memory.total),
        ram_available_gb=_clean_gb(memory.available),
        gpu=gpu,
        cuda_available=gpu.available and gpu.source == "torch",
        onnx_cuda_available=_onnx_cuda_available(),
        ffmpeg_available=shutil.which("ffmpeg") is not None,
    )
