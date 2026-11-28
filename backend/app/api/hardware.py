"""Hardware detectado en el equipo anfitrión."""

from fastapi import APIRouter

from app.hardware import HardwareReport, detect_hardware

router = APIRouter(tags=["hardware"])


@router.get("/hardware", response_model=HardwareReport, summary="Hardware detectado")
def get_hardware() -> HardwareReport:
    """Devuelve GPU/VRAM, RAM, núcleos y aceleración disponible."""
    return detect_hardware()
