"""Genera una canción sintética de prueba (voz + acompañamiento) para validar la Etapa 1.

Uso (desde `backend/`):
    .venv/Scripts/python -m scripts.generate_test_song
    .venv/Scripts/python -m scripts.generate_test_song --out C:/ruta --seconds 45

Es material sintético libre de derechos, pensado solo para comprobar el pipeline.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf


def build_audio(seconds: float, sample_rate: int) -> np.ndarray:
    time = np.arange(int(sample_rate * seconds)) / sample_rate
    rng = np.random.default_rng(7)

    # "Voz": barrido con vibrato que aparece y desaparece por frases.
    pitch = 320 + 40 * np.sin(2 * np.pi * 0.25 * time)
    vibrato = 0.4 * np.sin(2 * np.pi * 5.5 * time)
    vocal = np.sin(2 * np.pi * np.cumsum(pitch + vibrato) / sample_rate)
    vocal += 0.35 * np.sin(4 * np.pi * np.cumsum(pitch) / sample_rate)
    phrase = (np.sin(2 * np.pi * 0.15 * time) > -0.3).astype(float)
    vocal *= phrase * 0.45

    # Acompañamiento: acorde sostenido + ruido suave a modo de percusión.
    chord = sum(0.12 * np.sin(2 * np.pi * freq * time) for freq in (110.0, 164.81, 220.0))
    hats = rng.normal(0, 0.03, time.size) * ((np.floor(time * 4) % 2) == 0)

    mix = np.clip(vocal + chord + hats, -1.0, 1.0)
    return np.stack([mix * 0.9, mix], axis=1).astype(np.float32)


def write_tags(path: Path, title: str, artist: str, album: str) -> None:
    from mutagen import File as MutagenFile

    audio = MutagenFile(str(path), easy=True)
    audio["title"] = title
    audio["artist"] = artist
    audio["album"] = album
    audio.save()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=".tmp-test", help="Carpeta de salida")
    parser.add_argument("--seconds", type=float, default=30.0, help="Duración en segundos")
    parser.add_argument("--sample-rate", type=int, default=44100)
    args = parser.parse_args()

    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio = build_audio(args.seconds, args.sample_rate)
    flac_path = output_dir / "Cancion de Prueba.flac"
    sf.write(str(flac_path), audio, args.sample_rate, subtype="PCM_16")
    write_tags(flac_path, "Canción de Prueba", "Karaoke Test", "Hito 1")
    print("FLAC:", flac_path)

    try:
        from static_ffmpeg import run as static_ffmpeg_run

        ffmpeg, _ = static_ffmpeg_run.get_or_fetch_platform_executables_else_raise()
    except Exception:  # noqa: BLE001 - el MP3 es opcional
        print("FFmpeg no disponible: se omite el MP3")
        return

    mp3_path = output_dir / "Cancion de Prueba.mp3"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(flac_path), "-codec:a", "libmp3lame", "-q:a", "2", str(mp3_path)],
        check=True,
        capture_output=True,
    )
    write_tags(mp3_path, "Canción de Prueba", "Karaoke Test", "Hito 1")
    print("MP3:", mp3_path)


if __name__ == "__main__":
    main()
