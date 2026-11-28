import { useState } from "react";
import { EnginePanel } from "../components/EnginePanel";
import { HardwareCard } from "../components/HardwareCard";
import { ModelCard } from "../components/ModelCard";
import { AlertIcon, DownloadIcon } from "../components/icons";
import type { DownloadState, ModelCatalogResponse } from "../lib/api";
import type { BackendState, HealthCheck } from "../lib/backend";
import { formatBytes } from "../lib/format";
import { useModelDownloads } from "../hooks/useCatalog";

interface ModelsViewProps {
  catalog: ModelCatalogResponse | null;
  isLoading: boolean;
  loadError: string | null;
  onReload: () => void;
  selectedModelId: string | null;
  onSelectModel: (modelId: string) => void;
  onGoToSeparation: () => void;
  engine: {
    state: BackendState;
    health: HealthCheck | null;
    isRefreshing: boolean;
    refresh: () => void;
  };
}

export function ModelsView({
  catalog,
  isLoading,
  loadError,
  onReload,
  selectedModelId,
  onSelectModel,
  onGoToSeparation,
  engine,
}: ModelsViewProps) {
  const { states, download, error: downloadError } = useModelDownloads(onReload);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const refreshCatalog = () => {
    setIsRefreshing(true);
    void Promise.resolve(onReload()).finally(() => setIsRefreshing(false));
  };

  if (!catalog) {
    return (
      <div className="panel p-8">
        <p className="text-sm text-zinc-300">
          {isLoading ? "Detectando hardware y catálogo…" : "Sin datos del backend."}
        </p>
        {loadError && (
          <p className="mt-2 flex items-center gap-2 text-[12px] text-coral">
            <AlertIcon className="size-4" />
            {loadError}
          </p>
        )}
      </div>
    );
  }

  const recommended = catalog.models.find((model) => model.id === catalog.recommended_model_id);
  const recommendedDownloaded = catalog.downloaded_ids.includes(catalog.recommended_model_id);
  const recommendedState: DownloadState | undefined =
    states[catalog.recommended_model_id] ??
    catalog.models.find((model) => model.id === catalog.recommended_model_id)?.download;

  const handleRecommended = () => {
    if (!recommended) return;
    if (recommendedDownloaded) {
      onSelectModel(recommended.id);
      onGoToSeparation();
      return;
    }
    void download(recommended.id);
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] lg:items-start">
        <HardwareCard
          hardware={catalog.hardware}
          cachedBytes={catalog.cached_bytes}
          onRefresh={refreshCatalog}
          isRefreshing={isRefreshing}
        />

        <div className="flex flex-col gap-6">
          {recommended && (
            <section className="panel relative overflow-hidden p-6">
              <div className="absolute -top-16 -right-10 size-44 rounded-full bg-accent/20 blur-3xl" />
              <p className="relative text-[11px] font-medium uppercase tracking-[0.2em] text-zinc-500">
                Recomendación para este equipo
              </p>
              <h2 className="relative mt-2 text-lg font-semibold tracking-tight text-white">
                {recommended.name}
              </h2>
              <p className="relative mt-2 text-[12px] leading-relaxed text-zinc-400">
                {catalog.recommendation_reason}
              </p>

              <div className="relative mt-4 flex flex-wrap gap-2 text-[11px]">
                <span className="rounded-lg border border-mint/30 bg-mint/10 px-2 py-1 text-mint">
                  {catalog.recommended_device === "cuda" ? "GPU · CUDA" : "CPU"}
                </span>
                <span className="rounded-lg border border-hairline/70 bg-white/3 px-2 py-1 text-zinc-300">
                  {formatBytes(recommended.size_bytes)}
                </span>
                <span className="rounded-lg border border-hairline/70 bg-white/3 px-2 py-1 text-zinc-300">
                  SDR {recommended.quality_sdr} dB
                </span>
              </div>

              <button
                type="button"
                onClick={handleRecommended}
                disabled={recommendedState?.status === "downloading"}
                className="relative mt-5 inline-flex items-center gap-2 rounded-xl bg-linear-to-r from-accent-strong to-accent px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-accent/25 transition hover:brightness-110 disabled:opacity-60"
              >
                <DownloadIcon className="size-4" />
                {recommendedDownloaded
                  ? "Usar este modelo"
                  : recommendedState?.status === "downloading"
                    ? `Descargando ${recommendedState.percent.toFixed(0)}%`
                    : "Descargar y usar"}
              </button>
            </section>
          )}

          <EnginePanel
            state={engine.state}
            health={engine.health}
            isRefreshing={engine.isRefreshing}
            onRefresh={engine.refresh}
          />
        </div>
      </div>

      <section>
        <header className="flex flex-wrap items-end justify-between gap-3 px-1">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Catálogo de separación (2 stems)
            </h2>
            <p className="text-[11px] text-zinc-500">
              Modelos libres: los pesos se descargan bajo demanda en
              <span className="ml-1 font-mono text-zinc-400">models/</span>
            </p>
          </div>
          <p className="text-[11px] text-zinc-500">
            {catalog.downloaded_ids.length} de {catalog.models.length} descargados
          </p>
        </header>

        {downloadError && (
          <p className="mt-3 flex items-center gap-2 rounded-xl border border-coral/30 bg-coral/5 px-3 py-2 text-[12px] text-coral">
            <AlertIcon className="size-4 shrink-0" />
            {downloadError}
          </p>
        )}

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {catalog.models.map((model) => (
            <ModelCard
              key={model.id}
              model={model}
              downloadState={states[model.id]}
              isRecommended={model.id === catalog.recommended_model_id}
              isSelected={model.id === selectedModelId}
              device={catalog.recommended_device}
              onSelect={() => onSelectModel(model.id)}
              onDownload={() => void download(model.id)}
            />
          ))}
        </div>
      </section>
    </div>
  );
}
