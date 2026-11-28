import type { DownloadState, ModelEntry, ModelTier } from "../lib/api";
import { formatBytes, formatSpeed } from "../lib/format";
import { AlertIcon, CheckIcon, DownloadIcon } from "./icons";
import { ProgressBar } from "./ProgressBar";

interface ModelCardProps {
  model: ModelEntry;
  downloadState: DownloadState | undefined;
  isRecommended: boolean;
  isSelected: boolean;
  device: string;
  onSelect: () => void;
  onDownload: () => void;
}

const TIER_TONE: Record<ModelTier, string> = {
  max_quality: "border-accent/40 bg-accent/10 text-accent-soft",
  balanced: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  fast: "border-mint/30 bg-mint/10 text-mint",
  versatile: "border-amber/30 bg-amber/10 text-amber",
};

function Stat({ label, value, title }: { label: string; value: string; title?: string }) {
  return (
    <div className="min-w-0">
      <dt className="text-[10px] uppercase tracking-[0.14em] text-zinc-600">{label}</dt>
      <dd className="truncate text-[12px] text-zinc-300" title={title ?? value}>
        {value}
      </dd>
    </div>
  );
}

export function ModelCard({
  model,
  downloadState,
  isRecommended,
  isSelected,
  device,
  onSelect,
  onDownload,
}: ModelCardProps) {
  const status = downloadState?.status ?? (model.downloaded ? "done" : "idle");
  const isDownloading = status === "downloading";
  const hasError = status === "error";
  const downloaded = status === "done" || model.downloaded;
  const cpuWarning = !model.runs_on_cpu && device === "cpu";

  return (
    <article
      className={`panel flex h-full flex-col gap-4 p-5 transition ${
        isSelected ? "border-accent/40 ring-1 ring-accent/40" : ""
      }`}
    >
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-[13px] font-semibold text-white">{model.name}</h3>
            {isRecommended && (
              <span className="rounded-full border border-mint/40 bg-mint/10 px-2 py-0.5 text-[10px] font-medium text-mint">
                Recomendado
              </span>
            )}
          </div>
          <p className="mt-1 text-[11px] text-zinc-500">
            {model.family} · {model.tier_label}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-lg border px-2 py-1 font-mono text-[10px] font-medium ${TIER_TONE[model.tier]}`}
        >
          {formatBytes(model.size_bytes)}
        </span>
      </header>

      <p className="text-[12px] leading-relaxed text-zinc-400">{model.description}</p>

      <dl className="grid grid-cols-2 gap-2">
        <Stat label="Calidad" value={`SDR ${model.quality_sdr} dB`} title={model.quality_note} />
        <Stat label="VRAM mínima" value={`${model.min_vram_gb} GB`} />
        <Stat label="Licencia" value={model.license} />
        <Stat
          label="En CPU"
          value={model.runs_on_cpu ? "Posible" : "No recomendado"}
        />
      </dl>

      {cpuWarning && (
        <p className="flex items-start gap-1.5 rounded-lg border border-amber/25 bg-amber/5 px-2.5 py-2 text-[11px] text-amber">
          <AlertIcon className="mt-0.5 size-3.5 shrink-0" />
          Este modelo rinde mucho mejor con GPU.
        </p>
      )}

      <div className="mt-auto pt-1">
        {isDownloading && downloadState ? (
          <div className="space-y-1.5">
            <ProgressBar value={downloadState.percent} height="sm" />
            <div className="flex items-center justify-between gap-2 text-[11px] text-zinc-500">
              <span className="truncate">{downloadState.current_file ?? "Descargando…"}</span>
              <span className="shrink-0 font-mono">
                {downloadState.percent.toFixed(1)}% · {formatSpeed(downloadState.speed_bps)}
              </span>
            </div>
          </div>
        ) : downloaded ? (
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] text-mint">
              <CheckIcon className="size-3.5" />
              En caché local
            </span>
            <button
              type="button"
              onClick={onSelect}
              disabled={isSelected}
              className={
                isSelected
                  ? "inline-flex items-center gap-1.5 rounded-xl border border-accent/40 bg-accent/15 px-3 py-2 text-xs font-medium text-accent-soft"
                  : "ghost-button"
              }
            >
              {isSelected ? "En uso" : "Usar modelo"}
            </button>
          </div>
        ) : (
          <div className="flex items-center justify-between gap-2">
            {hasError ? (
              <span className="inline-flex min-w-0 items-center gap-1.5 text-[11px] text-coral">
                <AlertIcon className="size-3.5 shrink-0" />
                <span className="truncate" title={downloadState?.error ?? undefined}>
                  {downloadState?.error ?? "Descarga fallida"}
                </span>
              </span>
            ) : (
              <span className="text-[11px] text-zinc-600">
                Descarga bajo demanda ({formatBytes(model.size_bytes)})
              </span>
            )}
            <button type="button" onClick={onDownload} className="ghost-button shrink-0">
              <DownloadIcon className="size-4" />
              {hasError ? "Reintentar" : "Descargar"}
            </button>
          </div>
        )}
      </div>
    </article>
  );
}
