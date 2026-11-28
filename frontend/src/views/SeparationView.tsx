import { useEffect, useState, type ReactNode } from "react";
import { AudioPlayer } from "../components/AudioPlayer";
import { ProgressBar } from "../components/ProgressBar";
import {
  AlertIcon,
  CheckIcon,
  FolderOpenIcon,
  MusicIcon,
  PlayIcon,
} from "../components/icons";
import { absoluteUrl, type ModelCatalogResponse, type SongSummary } from "../lib/api";
import {
  fileNameFromPath,
  formatDuration,
  formatSeconds,
} from "../lib/format";
import { useSongs } from "../hooks/useCatalog";
import { useSeparationJob } from "../hooks/useSeparationJob";

interface SeparationViewProps {
  catalog: ModelCatalogResponse | null;
  activeModelId: string | null;
  onSelectModel: (modelId: string) => void;
  onOpenModels: () => void;
}

function Step({
  index,
  title,
  children,
}: {
  index: number;
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="panel p-5">
      <header className="flex items-center gap-3">
        <span className="grid size-6 place-items-center rounded-full border border-accent/40 bg-accent/10 font-mono text-[11px] text-accent-soft">
          {index}
        </span>
        <h2 className="text-sm font-semibold text-white">{title}</h2>
      </header>
      <div className="mt-4">{children}</div>
    </section>
  );
}

async function revealInExplorer(folder: string) {
  try {
    const opener = await import("@tauri-apps/plugin-opener");
    await opener.revealItemInDir(folder);
  } catch {
    /* solo disponible dentro de Tauri */
  }
}

export function SeparationView({
  catalog,
  activeModelId,
  onSelectModel,
  onOpenModels,
}: SeparationViewProps) {
  const { job, error: jobError, isStarting, start, reset } = useSeparationJob();
  const [songsVersion, setSongsVersion] = useState(0);
  const songs = useSongs(songsVersion);
  const [preview, setPreview] = useState<SongSummary | null>(null);

  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [isPicking, setIsPicking] = useState(false);
  const [pickerError, setPickerError] = useState<string | null>(null);

  const downloadedModels = catalog?.models.filter((model) => model.downloaded) ?? [];
  const activeModel = downloadedModels.find((model) => model.id === activeModelId) ?? null;

  useEffect(() => {
    if (job?.status === "done") {
      setSongsVersion((value) => value + 1);
      setPreview(null);
    }
  }, [job?.status, job?.id]);

  const isBusy = job?.status === "running" || job?.status === "queued";
  const canStart = Boolean(selectedFile && activeModel) && !isBusy && !isStarting;
  const finishedJob = job?.status === "done" ? job : null;

  async function pickFile() {
    setIsPicking(true);
    setPickerError(null);

    try {
      const { open } = await import("@tauri-apps/plugin-dialog");
      const selection = await open({
        multiple: false,
        directory: false,
        title: "Selecciona una canción",
        filters: [{ name: "Audio", extensions: ["mp3", "flac"] }],
      });

      if (typeof selection === "string") {
        setSelectedFile(selection);
        reset();
      }
    } catch {
      setPickerError(
        "El selector nativo solo está disponible dentro de la app de escritorio (pnpm tauri dev).",
      );
    } finally {
      setIsPicking(false);
    }
  }

  function handleStart() {
    if (!selectedFile || !activeModel) return;
    setPreview(null);
    void start(selectedFile, activeModel.id);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      <div className="flex flex-col gap-6">
        <Step index={1} title="Archivo de entrada">
          <button
            type="button"
            onClick={() => void pickFile()}
            disabled={isPicking || isBusy}
            className="group w-full rounded-2xl border border-dashed border-hairline bg-white/2 px-4 py-5 text-center transition hover:border-accent/40 hover:bg-accent/5 disabled:opacity-60"
          >
            <FolderOpenIcon className="mx-auto size-6 text-zinc-500 transition group-hover:text-accent-soft" />
            <p className="mt-2 truncate text-sm text-zinc-200">
              {selectedFile ? fileNameFromPath(selectedFile) : "Selecciona un .mp3 o .flac"}
            </p>
            <p className="mt-1 truncate text-[11px] text-zinc-600" title={selectedFile ?? undefined}>
              {selectedFile ?? "El audio nunca sale de tu equipo"}
            </p>
            <p className="mt-2 text-[11px] font-medium text-accent-soft">
              {isPicking ? "Abriendo…" : "Elegir archivo"}
            </p>
          </button>

          {pickerError && (
            <p className="mt-3 rounded-xl border border-coral/30 bg-coral/10 px-3 py-2 text-[12px] text-coral">
              {pickerError}
            </p>
          )}
        </Step>

        <Step index={2} title="Modelo de separación">
          {downloadedModels.length === 0 ? (
            <div className="rounded-xl border border-amber/30 bg-amber/5 px-3 py-3 text-[12px] text-amber">
              Todavía no hay modelos descargados.
              <button
                type="button"
                onClick={onOpenModels}
                className="ml-1 font-medium underline underline-offset-2 hover:text-amber/80"
              >
                Abrir el gestor de modelos
              </button>
            </div>
          ) : (
            <div className="max-h-52 space-y-2 overflow-y-auto pr-1">
              {downloadedModels.map((model) => {
                const isActive = activeModel?.id === model.id;
                const isRecommended = model.id === catalog?.recommended_model_id;

                return (
                  <label
                    key={model.id}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5 transition ${
                      isActive
                        ? "border-accent/40 bg-accent/10"
                        : "border-hairline/70 bg-white/2 hover:border-accent/25"
                    }`}
                  >
                    <input
                      type="radio"
                      name="separation-model"
                      className="mt-1 size-3.5 accent-accent"
                      checked={isActive}
                      onChange={() => onSelectModel(model.id)}
                      disabled={isBusy}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className="text-[13px] font-medium text-zinc-100">
                          {model.name}
                        </span>
                        {isRecommended && (
                          <span className="rounded-full border border-mint/40 bg-mint/10 px-2 py-0.5 text-[10px] text-mint">
                            Recomendado
                          </span>
                        )}
                      </span>
                      <span className="mt-0.5 block text-[11px] text-zinc-500">
                        {model.tier_label} · {model.size_mb.toFixed(0)} MB · SDR{" "}
                        {model.quality_sdr} dB
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>
          )}
        </Step>

        <Step index={3} title="Procesar">
          <button
            type="button"
            onClick={handleStart}
            disabled={!canStart}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-linear-to-r from-accent-strong to-accent px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-accent/25 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <MusicIcon className="size-4" />
            {isStarting
              ? "Iniciando…"
              : isBusy
                ? "Separando…"
                : "Separar voz e instrumental"}
          </button>

          {!selectedFile && (
            <p className="mt-2 text-[11px] text-zinc-600">
              Elige primero un archivo .mp3 o .flac.
            </p>
          )}

          {isBusy && (
            <p className="mt-2 flex items-center gap-1.5 text-[11px] text-accent-soft">
              <MusicIcon className="size-3.5 animate-pulse" />
              Procesando… el avance aparece en el panel de resultado.
            </p>
          )}

          {jobError && (
            <p className="mt-4 flex items-start gap-2 rounded-xl border border-coral/30 bg-coral/10 px-3 py-2 text-[12px] text-coral">
              <AlertIcon className="mt-0.5 size-4 shrink-0" />
              {jobError}
            </p>
          )}
        </Step>
      </div>

      <div className="flex flex-col gap-6">
        <section className="panel p-6">
          <header className="flex items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-zinc-500">
                Resultado
              </p>
              <h2 className="mt-1 truncate text-lg font-semibold tracking-tight text-white">
                {finishedJob
                  ? finishedJob.metadata?.title
                  : isBusy && job
                    ? job.metadata?.title
                    : preview
                      ? preview.title
                      : "Sin resultados todavía"}
              </h2>
              <p className="truncate text-[12px] text-zinc-500">
                {finishedJob
                  ? `${finishedJob.metadata?.artist ?? "—"} · ${formatDuration(
                      finishedJob.metadata?.duration_seconds,
                    )} · ${finishedJob.metadata?.sample_rate ?? "—"} Hz`
                  : isBusy && job
                    ? `${job.metadata?.artist ?? "—"} · procesando con ${job.model_name}`
                    : preview
                      ? `${preview.artist} · ${formatDuration(preview.duration_seconds)} · ${
                          preview.sample_rate ?? "—"
                        } Hz`
                      : "Selecciona un archivo y un modelo para empezar"}
              </p>
            </div>
            {finishedJob?.song_dir && (
              <button
                type="button"
                onClick={() => void revealInExplorer(finishedJob.song_dir as string)}
                className="ghost-button shrink-0"
                title="Abrir carpeta de la canción"
              >
                <FolderOpenIcon className="size-4" />
              </button>
            )}
          </header>

          {finishedJob?.outputs.instrumental || preview ? (
            <div className="mt-5 space-y-3">
              <AudioPlayer
                title="Instrumental"
                description={
                  finishedJob
                    ? `${finishedJob.model_name} · pista base del karaoke`
                    : `${preview?.model_name ?? "Modelo"} · pista base del karaoke`
                }
                src={absoluteUrl(
                  finishedJob ? finishedJob.outputs.instrumental : preview!.instrumental_url,
                )}
              />
              <AudioPlayer
                title="Voz"
                description="Pista limpia usada para el análisis de letra (Etapa 2)"
                tone="mint"
                src={absoluteUrl(finishedJob ? finishedJob.outputs.vocals : preview!.vocals_url)}
              />

              <div className="flex flex-wrap gap-2 pt-1">
                <span className="inline-flex items-center gap-1.5 rounded-lg border border-mint/25 bg-mint/5 px-2.5 py-1 text-[11px] text-mint">
                  <CheckIcon className="size-3.5" />
                  Duración y sample rate originales
                </span>
                <button
                  type="button"
                  onClick={() => {
                    reset();
                    setSelectedFile(null);
                    setPreview(null);
                  }}
                  className="ghost-button"
                >
                  <PlayIcon className="size-3.5" />
                  Nueva canción
                </button>
              </div>
            </div>
          ) : isBusy && job ? (
            <div className="mt-5 space-y-3">
              <div className="flex items-baseline justify-between gap-3">
                <p className="truncate text-[12px] text-zinc-300">{job.message}</p>
                <p className="shrink-0 font-mono text-[12px] text-zinc-400">
                  {job.progress.toFixed(0)}%
                </p>
              </div>

              <ProgressBar value={job.progress} />

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-zinc-500">
                <span className="truncate">{job.model_name}</span>
                <span>
                  ≈ {formatSeconds(job.eta_seconds)} estimados ·{" "}
                  {formatSeconds(job.elapsed_seconds)} transcurridos
                </span>
              </div>

              <div className="flex items-center gap-2 rounded-xl border border-hairline/60 bg-white/2 px-3 py-2 text-[11px] text-zinc-500">
                <MusicIcon className="size-4 shrink-0 animate-pulse text-accent-soft" />
                Puedes cambiar de vista; el proceso continúa en el motor local.
              </div>
            </div>
          ) : (
            <div className="mt-6 flex flex-col items-center gap-3 rounded-2xl border border-hairline/60 bg-white/2 py-10 text-center">
              <MusicIcon className="size-7 text-zinc-600" />
              <p className="max-w-56 text-[12px] leading-relaxed text-zinc-500">
                Cuando termine la separación podrás escuchar aquí la instrumental y la voz.
              </p>
            </div>
          )}
        </section>

        {songs.length > 0 && (
          <section className="panel p-6">
            <header className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">Canciones procesadas</h2>
                <p className="text-[11px] text-zinc-500">
                  Guardadas en <span className="font-mono">songs/</span>
                </p>
              </div>
              <span className="font-mono text-[11px] text-zinc-500">{songs.length}</span>
            </header>

            <ul className="mt-4 space-y-1.5">
              {songs.slice(0, 6).map((song) => (
                <li key={song.id}>
                  <button
                    type="button"
                    onClick={() => {
                      reset();
                      setPreview(song);
                    }}
                    className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2 text-left transition ${
                      preview?.id === song.id
                        ? "border-accent/40 bg-accent/10"
                        : "border-hairline/60 bg-white/2 hover:border-accent/25"
                    }`}
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-[12px] text-zinc-200">
                        {song.title}
                      </span>
                      <span className="block truncate text-[11px] text-zinc-500">
                        {song.artist} · {formatDuration(song.duration_seconds)}
                      </span>
                    </span>
                    <span className="shrink-0 font-mono text-[10px] text-zinc-600">
                      {song.sample_rate ?? "—"} Hz
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
