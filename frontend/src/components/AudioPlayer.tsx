import { useEffect, useMemo, useRef, useState, type MouseEvent } from "react";
import { formatDuration } from "../lib/format";
import { PauseIcon, PlayIcon } from "./icons";

interface AudioPlayerProps {
  title: string;
  description: string;
  src: string;
  tone?: "accent" | "mint";
}

export function AudioPlayer({ title, description, src, tone = "accent" }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const barRef = useRef<HTMLDivElement | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setIsPlaying(false);
    setCurrentTime(0);
    setDuration(0);
    setFailed(false);
  }, [src]);

  const percent = useMemo(
    () => (duration > 0 ? Math.min(100, (currentTime / duration) * 100) : 0),
    [currentTime, duration],
  );

  const toggle = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      void audio.play().catch(() => setFailed(true));
    } else {
      audio.pause();
    }
  };

  const seek = (event: MouseEvent<HTMLDivElement>) => {
    const audio = audioRef.current;
    const bar = barRef.current;
    if (!audio || !bar || duration <= 0) return;

    const rect = bar.getBoundingClientRect();
    const ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    audio.currentTime = ratio * duration;
    setCurrentTime(audio.currentTime);
  };

  const accentClass =
    tone === "mint"
      ? "bg-mint/15 text-mint hover:bg-mint/25"
      : "bg-accent/20 text-accent-soft hover:bg-accent/30";
  const fillClass = tone === "mint" ? "bg-mint" : "bg-accent";

  return (
    <div className="rounded-2xl border border-hairline/70 bg-panel-soft/40 p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-zinc-100">{title}</p>
          <p className="truncate text-[11px] text-zinc-500">{description}</p>
        </div>

        <button
          type="button"
          onClick={toggle}
          className={`grid size-10 shrink-0 place-items-center rounded-full transition ${accentClass}`}
          aria-label={isPlaying ? `Pausar ${title}` : `Reproducir ${title}`}
        >
          {isPlaying ? <PauseIcon className="size-4" /> : <PlayIcon className="size-4" />}
        </button>
      </div>

      <div className="mt-3 flex items-center gap-3">
        <span className="w-9 shrink-0 text-right font-mono text-[11px] text-zinc-500">
          {formatDuration(currentTime)}
        </span>

        <div
          ref={barRef}
          onClick={seek}
          className="group relative h-1.5 flex-1 cursor-pointer rounded-full bg-white/10"
          role="slider"
          aria-label={`Posición de ${title}`}
          aria-valuemin={0}
          aria-valuemax={Math.round(duration)}
          aria-valuenow={Math.round(currentTime)}
          tabIndex={0}
        >
          <div
            className={`absolute inset-y-0 left-0 rounded-full ${fillClass}`}
            style={{ width: `${percent}%` }}
          />
          <div
            className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white opacity-0 shadow transition group-hover:opacity-100"
            style={{ left: `${percent}%` }}
          />
        </div>

        <span className="w-9 shrink-0 font-mono text-[11px] text-zinc-500">
          {formatDuration(duration)}
        </span>
      </div>

      <audio
        ref={audioRef}
        src={src}
        preload="metadata"
        onLoadedMetadata={(event) => setDuration(event.currentTarget.duration || 0)}
        onTimeUpdate={(event) => setCurrentTime(event.currentTarget.currentTime)}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        onEnded={() => setIsPlaying(false)}
        onError={() => setFailed(true)}
      />

      {failed && (
        <p className="mt-2 text-[11px] text-coral">
          No se pudo cargar el audio. Comprueba que el backend siga en marcha.
        </p>
      )}
    </div>
  );
}
