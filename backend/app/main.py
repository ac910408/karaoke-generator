"""Punto de entrada del backend local (FastAPI).

Ejecutar en desarrollo desde `backend/`:
    .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.hardware import router as hardware_router
from app.api.health import router as health_router
from app.api.models import router as models_router
from app.api.separation import router as separation_router
from app.bootstrap import ensure_directories, ensure_ffmpeg
from app.config import ALLOWED_ORIGINS, SERVICE_NAME

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_directories()
    if ensure_ffmpeg():
        logger.info("FFmpeg disponible para la separación de audio")
    else:
        logger.warning("FFmpeg no disponible: la separación fallará hasta instalarlo")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Karaoke Generator API",
        description="Motor local de separación, letras y render de video.",
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Range", "Accept-Ranges", "Content-Length"],
    )

    app.include_router(health_router)
    app.include_router(hardware_router)
    app.include_router(models_router)
    app.include_router(separation_router)

    @app.get("/", tags=["meta"], summary="Información del servicio")
    def root() -> dict[str, str]:
        return {"service": SERVICE_NAME, "version": __version__, "docs": "/docs"}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    from app.config import HOST, PORT

    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
