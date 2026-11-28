"""Configuración del servidor local."""

from pathlib import Path

SERVICE_NAME = "karaoke-generator-backend"

# El backend es local: solo se expone en loopback.
HOST = "127.0.0.1"
PORT = 8000

# Orígenes permitidos para el WebView de Tauri (dev y producción en Windows).
ALLOWED_ORIGINS = [
    "http://localhost:1420",
    "http://127.0.0.1:1420",
    "tauri://localhost",
    "http://tauri.localhost",
    "https://tauri.localhost",
]

# Carpetas de trabajo del pipeline (se crearán cuando se implementen las etapas).
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
SONGS_DIR = PROJECT_ROOT / "songs"
