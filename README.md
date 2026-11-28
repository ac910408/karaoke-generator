# Generador Local de Karaoke

Aplicación local que convierte `.mp3` / `.flac` en pistas instrumentales, `.lrc` sincronizado y
video `.mp4` generado de forma 100 % programática. Todo el procesamiento ocurre en el equipo.

> Estado actual: **Hito 1** — gestión de modelos (Sección 2 del PRD) y **Etapa 1: separación de
> audio en 2 stems**. Las letras (Etapa 2) y el video (Etapa 3) se implementan en hitos posteriores.
> Alcance y arquitectura: [`docs/PRD.md`](docs/PRD.md).

## Estructura

```
backend/                    Motor local en Python 3.12 (FastAPI + audio-separator)
  .venv/                    Entorno virtual aislado (no se versiona)
  app/
    main.py                 App, CORS, routers y arranque (FFmpeg + carpetas)
    config.py               Host, puerto, orígenes permitidos y rutas de trabajo
    bootstrap.py            Prepara FFmpeg estático y crea models/ y songs/
    hardware.py             Detección de GPU/CUDA, VRAM, RAM y núcleos
    model_manager.py        Catálogo curado, caché y descargas con progreso
    separator.py            Metadatos, separación 2 stems y liberación de VRAM
    jobs.py                 Trabajos en segundo plano con progreso SSE
    api/                    health.py · models.py · separation.py
  scripts/
    generate_test_song.py   Canción sintética para probar el pipeline
frontend/                   Shell de escritorio (Tauri v2 + React + TypeScript + Tailwind v4)
  src/
    App.tsx                 Shell con pestañas «Separación» y «Modelos»
    views/                  ModelsView.tsx · SeparationView.tsx
    components/             HardwareCard, ModelCard, AudioPlayer, EnginePanel, …
    hooks/                  Catálogo, descargas SSE y trabajos de separación
    lib/api.ts              Cliente del backend local
  src-tauri/                Configuración de Tauri, permisos y plugins (dialog, opener)
models/                     Caché local de pesos (se descarga bajo demanda, no se versiona)
songs/<Artista - Cancion>/  Salidas por canción (no se versiona)
```

## Requisitos

- Python 3.11 o superior (probado con 3.12)
- Node.js 20+ y `pnpm`
- Rust (toolchain estable) y, en Windows, WebView2
- GPU NVIDIA opcional (recomendada). Sin GPU funciona en CPU con modelos ligeros.
- FFmpeg: **no hace falta instalarlo**, `static-ffmpeg` lo descarga la primera vez que arranca
  el backend y lo deja disponible para `audio-separator` y `pydub`.

## Preparación (solo la primera vez)

Backend:

```sh
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

Con GPU NVIDIA, añadir PyTorch con CUDA (PyPI sirve solo la rueda CPU):

```sh
.venv/Scripts/python -m pip install -r requirements-cuda.txt
```

Frontend:

```sh
cd frontend
pnpm install
```

## Desarrollo — dos terminales

**Terminal 1 · Backend** (desde la raíz del proyecto):

```sh
cd backend
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 · Escritorio**:

```sh
cd frontend
pnpm tauri dev
```

La primera compilación de Rust tarda unos minutos; las siguientes son incrementales.

## Flujo de trabajo (Hito 1)

### 1. Gestor de modelos

En la pestaña **Modelos** la app muestra el hardware detectado (GPU, VRAM libre, RAM y núcleos)
y resalta el modelo recomendado para ese equipo. Cada modelo del catálogo indica tamaño, calidad
(SDR), VRAM mínima y licencia, y se descarga con barra de progreso en vivo (SSE).

Los pesos se guardan en `models/` y solo se descargan una vez por modelo.

### 2. Etapa 1: separación

En la pestaña **Separación**:

1. Elige un `.mp3` o `.flac` con el selector nativo.
2. Elige uno de los modelos ya descargados (se preselecciona el recomendado).
3. Pulsa **Separar voz e instrumental** y sigue el progreso en vivo.

Al terminar se crea `songs/<Artista> - <Canción>/` con:

| Archivo | Contenido |
| :--- | :--- |
| archivo original (`.mp3`/`.flac`) | Copia de la entrada |
| `instrumental.flac` | Pista base del karaoke |
| `vocals.flac` | Voz limpia para el análisis de letra |
| `metadata.json` | Etiquetas, duración, sample rate y modelo usado |

Ambas pistas conservan **exactamente** la duración y el sample rate del original (se verifica
al final del proceso) y se pueden reproducir en la propia app.

### Probar con una canción de prueba

Si no quieres usar una canción real, genera una sintética libre de derechos (30 s, con etiquetas):

```sh
cd backend
.venv/Scripts/python -m scripts.generate_test_song
```

Crea `backend/.tmp-test/Cancion de Prueba.flac` y un `.mp3`. Selecciona cualquiera de los dos en
la pestaña **Separación**. Después borra la carpeta `.tmp-test` y `songs/Cancion…` cuando quieras.

## API local

Documentación interactiva en <http://127.0.0.1:8000/docs>.

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/health` | Estado del servidor y versión de Python |
| `GET` | `/hardware` | Hardware detectado |
| `GET` | `/models` | Catálogo + estado de caché + recomendación |
| `POST` | `/models/{id}/download` | Inicia la descarga de un modelo |
| `GET` | `/models/{id}/download/events` | Progreso de descarga (SSE) |
| `POST` | `/separation/jobs` | Inicia la Etapa 1 (`input_path`, `model_id`) |
| `GET` | `/separation/jobs/{id}` | Estado del trabajo |
| `GET` | `/separation/jobs/{id}/events` | Progreso de la separación (SSE) |
| `GET` | `/songs` | Canciones ya procesadas |
| `GET` | `/songs/{id}/audio/{stem}` | Audio (`instrumental`/`vocals`) con Range |

## Catálogo de modelos

| Modelo | Perfil | Tamaño | Calidad (SDR) | VRAM mínima |
| :--- | :--- | :--- | :--- | :--- |
| BS-RoFormer (ViperX 1297) | Máxima limpieza | 610 MB | 11.77 dB | 8 GB |
| Mel-Band RoFormer (vocals) | Equilibrado | 871 MB | 12.60 dB | 6 GB |
| Kim Vocal 2 (MDX-Net) | Rápido y ligero | 64 MB | 10.18 dB | 2 GB |
| UVR-MDX-NET Inst HQ 3 | Rápido y ligero | 64 MB | 15.42 dB (inst.) | 2 GB |
| Demucs v4 (htdemucs) | Versátil · MIT | 80 MB | 9.87 dB | 4 GB |

Los modelos entregan la instrumental de forma nativa o combinando stems (`Other`/4 pistas de
Demucs); cuando el modelo solo devuelve voz, la instrumental se calcula como mezcla − voz.

## Rendimiento observado (RTX 4070, clip de 30 s)

| Modelo | Tiempo de separación |
| :--- | :--- |
| Kim Vocal 2 | ~3 s |
| UVR-MDX-NET Inst HQ 3 | ~3 s |
| Demucs htdemucs | ~4 s |
| BS-RoFormer | ~13 s |

La VRAM se libera al terminar cada trabajo (`torch.cuda.empty_cache()`).

## Scripts útiles

| Comando | Descripción |
| :--- | :--- |
| `pnpm typecheck` | Verificación de tipos del frontend |
| `pnpm build` | Build de la interfaz web |
| `pnpm tauri build` | App de escritorio empaquetada |

## Política de modelos

No se versionan pesos de modelos ni se descargan al instalar dependencias: todos son libres y se
guardan bajo demanda en `models/`.
