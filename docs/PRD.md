# Documento de Requerimientos — Generador Local de Karaoke

## 1. Propósito y Alcance
* **Uso:** Aplicación local de uso personal para transformar archivos de audio `.mp3` o `.flac` en pistas instrumentales, archivos de letra sincronizada `.lrc` y videos `.mp4` generados de forma **100 % programática** (sin pasar por editores de video).
* **Política de modelos y licencias:**
  * La aplicación **no incluye pesos de modelos preinstalados** en su distribución.
  * Todos los modelos deben ser **libres y gratuitos**, descargables bajo demanda desde fuentes oficiales/abiertas y almacenados en una caché local.
  * El formato `.lrc` de salida debe ser estándar para poder compartirse o subirse a plataformas abiertas de la comunidad (como LRCLIB), complementado con un archivo de coloreado progresivo generado automáticamente por el modelo.

---

## 2. Arquitectura Modular y Gestión de Modelos

### 2.1. Detector de Hardware y Recomendación
* Al iniciar o abrir la configuración de modelos, el sistema inspecciona el equipo local: **GPU NVIDIA (CUDA) y VRAM disponible**, aceleración alternativa/CPU, **memoria RAM** y **núcleos de CPU**.
* Presenta opciones seleccionables de modelos libres con información de **tamaño**, **requisitos de hardware**, **velocidad** y **calidad**, marcando cuál se adecua mejor al equipo actual (por ejemplo, perfiles de máxima calidad en GPU con VRAM suficiente, o modelos ligeros/rápidos para equipos más modestos).
* Descarga los modelos seleccionados bajo demanda, los guarda en caché local y los reutiliza en futuras ejecuciones.

### 2.2. Catálogo Seleccionable — Separación de Audio (2 Stems: Voz + Instrumental)

| Perfil | Ejemplos de modelos libres | Tamaño aprox. | Requisitos orientativos | Uso ideal |
| :--- | :--- | :--- | :--- | :--- |
| **Máxima limpieza** | Familias `BS-RoFormer` / `Mel-Band-RoFormer` vocales | ~200–600 MB | GPU con VRAM holgada (ej. ≥ 6–8 GB) | Separación más limpia posible entre voz e instrumental. |
| **Rápido y ligero** | `Kim_Vocal_2` / `UVR-MDX-NET-Inst_HQ_3` | ~65 MB | GPU básica o CPU moderna | Descarga pequeña, baja latencia y buen rendimiento general. |
| **Versátil / MIT** | `Demucs` (`htdemucs` / `htdemucs_ft` en modo 2 stems) | ~80–300 MB | GPU o CPU multinúcleo | Estabilidad, licencia abierta y buen comportamiento en distintos géneros. |

### 2.3. Catálogo Seleccionable — Obtención y Alineación de Letra (STT / Alineación)

| Perfil | Ejemplos de modelos libres (`faster-whisper` / WhisperX) | Tamaño aprox. | Requisitos orientativos | Uso ideal |
| :--- | :--- | :--- | :--- | :--- |
| **Máxima precisión** | `large-v3` / `large-v3-turbo` + alineación fonética | ~1.5–3.0 GB | GPU con VRAM suficiente (ej. ≥ 6–8 GB) | Mayor fidelidad en transcripción y alineación sobre `vocals.flac`. |
| **Equilibrado** | `medium` + alineación fonética | ~1.5 GB | GPU media o RAM amplia en CPU | Buen balance entre precisión y consumo de memoria. |
| **Ligero / Rápido** | `small` / `base` + alineación fonética | ~150–500 MB | CPU o GPU de entrada | Descarga rápida y menor demanda de recursos. |

---

## 3. Requerimientos por Etapa

### Etapa 1: Separación de Voz e Instrumental
* **Entrada:** Archivo `.mp3` o `.flac`.
* **Proceso:** Separación en **2 stems** (**voz** y **pista instrumental**) usando el modelo libre elegido, aprovechando GPU si está disponible y conservando exactamente la duración y *sample rate* de la canción original para evitar desfases.
* **Salida:** `instrumental.flac` (base del karaoke) y `vocals.flac` (voz limpia para el análisis de letra), guardados en una carpeta dedicada por canción.

### Etapa 2: Letra, Doble Check, Corrección de Texto y Sincronización Posterior por Modelo
* **Consulta abierta:** Busca la letra en servicios abiertos (como **LRCLIB**) a partir de los metadatos de la canción.
* **Doble check con STT local:** Ejecuta el modelo STT sobre `vocals.flac` para contrastar lo extraído de la canción frente a la letra obtenida de internet y ayudar a detectar omisiones, errores de transcripción o coros/ad-libs.
* **Limpieza de etiquetas no cantadas:** Omite leyendas o marcadores como *"solo"* o *"instrumental"* para que no aparezcan como texto cantado, conservando el hueco temporal como pausa instrumental.
* **Edición exclusiva de texto (antes de sincronizar tiempos):**
  * El usuario **solo edita el texto de la letra** (por ejemplo, corregir palabras o separar coristas entre paréntesis `()`, como `No me digas adiós (adiós)`), **sin editar manualmente los tiempos ni el coloreado**, ya que tanto la sincronización como el coloreado provienen del modelo.
* **Sincronización y coloreado posteriores a la corrección de texto:**
  * Una vez guardado y corregido el texto definitivo, el **modelo realiza la sincronización/alineación contra `vocals.flac` posteriormente a esa edición**, tomando la letra ya corregida como referencia.
  * A partir de esa alineación posterior, el sistema genera automáticamente tanto el archivo **`cancion.lrc` estándar** (apto para compartir o subir a plataformas comunitarias) como el archivo de coloreado (`coloring.json` / datos de alineación del modelo), el cual no es editable manualmente por el usuario.
  * **Coloreado progresivo al ritmo de la canción:** Con base en la alineación calculada por el modelo sobre `vocals.flac`, el color avanza de forma progresiva según la duración/ritmo de cada palabra o sonido sostenido (por ejemplo, una vocal larga como la *"o"* en *"error"*), en lugar de saltar en bloque.

### Etapa 3: Generación Programática de Video
* **Arte del álbum:** Consulta la API de **Deezer** para descargar la portada del álbum en alta resolución, con respaldo local si no se encuentra.
* **Sin edición manual:** Genera el archivo `.mp4` directamente desde código combinando `instrumental.flac`, la letra sincronizada, los datos de coloreado del modelo y los recursos visuales.
* **Resoluciones y cadencia seleccionables:**
  * Resoluciones estándar: **720p (`1280x720`)**, **1080p (`1920x1080`)**, **1440p (`2560x1440`)** y **4K (`3840x2160`)**, escalando proporcionalmente tipografías, márgenes, portada, desenfoque y barra de progreso.
  * Cuadros por segundo (**FPS**): soporte para **30 fps** y **60 fps** (recomendado 60 fps para que el coloreado progresivo al ritmo de la canción y el desplazamiento de la portada se vean fluidos).
* **Estética y comportamiento visual:**
  * **Fondo:** Portada del álbum ocupando toda la pantalla con desenfoque (*blur*) y oscurecimiento suave para no estorbar la lectura.
  * **Tipografía:** Fuentes limpias y fáciles de leer a distancia, con letra en **1 o 2 líneas** grandes, coloreado progresivo según el ritmo calculado por el modelo y diferenciación visual sutil para los coristas entre `()`.
  * **Datos de reproductor:** Muestra **nombre de la canción** y **artista** de forma discreta sin quitar protagonismo a la letra.
  * **Silencios largos / tramos instrumentales:** Omite leyendas de *"solo"* o *"instrumental"* y hace que la **portada se mueva al centro y tome protagonismo** durante los silencios largos, regresando a su costado cuando vuelve la letra.
  * **Barra de progreso:** Estilo **YouTube**, con un **circulito avanzando sobre una línea** a lo largo de la canción.

---

## 4. Stack Tecnológico Recomendado (Interfaz Moderna + Motor Local)
* **Shell de escritorio e interfaz moderna:**
  * **Tauri v2** (backend en Rust ligero + WebView nativa) con **React + TypeScript** y **Tailwind CSS** (o **Svelte + TypeScript + Tailwind CSS**). Ofrece una UI moderna, fluida, bajo consumo de RAM y comunicación directa con el backend local.
* **Backend local / Pipeline de audio, IA y video (Python):**
  * **Python 3.11+** como motor local (comunicándose con la UI mediante servidor HTTP local / WebSockets / JSON-RPC).
  * **Separación de audio:** `audio-separator` (soporte para modelos BS-RoFormer/Mel-Band RoFormer, MDX y Demucs en CUDA/CPU) + `soundfile` / `librosa`.
  * **STT y alineación/coloreado por modelo:** `faster-whisper` y `whisperx` (con `torch` + CUDA para aceleración en GPU) para calcular la alineación posterior al texto y el ritmo de coloreado sobre `vocals.flac`.
  * **Metadatos, letras y portada:** `httpx` / `requests` (consultas a LRCLIB y API de Deezer) + `mutagen` (lectura de etiquetas `.mp3`/`.flac`).
  * **Renderizado programático de video:** `FFmpeg` (con soporte `h264_nvenc` / `libx264` y `aac`) combinado con generación de cuadros/capas mediante `Pillow` / `Cairo` o renderizado HTML/Canvas programático para clavar el coloreado progresivo, la animación de la portada en pausas largas y la barra estilo YouTube.

---

## 5. Organización de Archivos Sugerida
* `models/` — Caché local de modelos descargados bajo demanda.
* `songs/<Artista - Cancion>/`
  * Archivo original (`.mp3` o `.flac`)
  * `instrumental.flac` y `vocals.flac`
  * Portada descargada (`cover.jpg`)
  * Referencia del doble check / comparación STT
  * Letra corregida y archivo `.lrc` sincronizado por el modelo (para uso y publicación comunitaria)
  * Archivo de coloreado (`coloring.json`) generado automáticamente por el modelo tras la corrección
  * Video final `.mp4` en la resolución y FPS elegidos