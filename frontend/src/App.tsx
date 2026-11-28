import { useCallback, useEffect, useState } from "react";
import { ConnectionBadge } from "./components/ConnectionBadge";
import { MicIcon } from "./components/icons";
import { useBackendHealth } from "./hooks/useBackendHealth";
import { useCatalog } from "./hooks/useCatalog";
import { ModelsView } from "./views/ModelsView";
import { SeparationView } from "./views/SeparationView";

type View = "separation" | "models";

const TABS: { id: View; label: string }[] = [
  { id: "separation", label: "Separación" },
  { id: "models", label: "Modelos" },
];

const STORAGE_KEY = "karaoke-generator.selected-model";

function readStoredModel(): string | null {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function App() {
  const [view, setView] = useState<View>("separation");
  const { catalog, loading, error, reload } = useCatalog();
  const engine = useBackendHealth();

  const [selectedModelId, setSelectedModelId] = useState<string | null>(readStoredModel);

  useEffect(() => {
    try {
      if (selectedModelId) {
        window.localStorage.setItem(STORAGE_KEY, selectedModelId);
      }
    } catch {
      /* almacenamiento no disponible */
    }
  }, [selectedModelId]);

  const handleSelectModel = useCallback((modelId: string) => {
    setSelectedModelId(modelId);
  }, []);

  const downloadedIds = catalog?.downloaded_ids ?? [];
  const activeModelId =
    selectedModelId && downloadedIds.includes(selectedModelId)
      ? selectedModelId
      : catalog && downloadedIds.includes(catalog.recommended_model_id)
        ? catalog.recommended_model_id
        : (downloadedIds[0] ?? null);

  return (
    <div className="mx-auto flex min-h-full w-full max-w-6xl flex-col gap-6 px-5 py-6 sm:px-8 sm:py-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="grid size-11 place-items-center rounded-2xl bg-linear-to-br from-accent to-accent-strong text-white shadow-lg shadow-accent/30">
            <MicIcon className="size-5" />
          </span>
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-white">
              Karaoke Generator
            </h1>
            <p className="text-[11px] text-zinc-500">
              Separación de voz e instrumental · Etapa 1
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <nav
            className="flex rounded-xl border border-hairline/70 bg-white/3 p-1"
            aria-label="Vistas"
          >
            {TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setView(tab.id)}
                aria-current={view === tab.id ? "page" : undefined}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                  view === tab.id
                    ? "bg-accent/15 text-white shadow-inner shadow-accent/10"
                    : "text-zinc-400 hover:text-white"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>

          <ConnectionBadge state={engine.state} latencyMs={engine.health?.latencyMs ?? null} />
        </div>
      </header>

      <main className="flex-1">
        <div className={view === "separation" ? "block" : "hidden"}>
          <SeparationView
            catalog={catalog}
            activeModelId={activeModelId}
            onSelectModel={handleSelectModel}
            onOpenModels={() => setView("models")}
          />
        </div>

        <div className={view === "models" ? "block" : "hidden"}>
          <ModelsView
            catalog={catalog}
            isLoading={loading}
            loadError={error}
            onReload={reload}
            selectedModelId={activeModelId}
            onSelectModel={handleSelectModel}
            onGoToSeparation={() => setView("separation")}
            engine={engine}
          />
        </div>
      </main>

      <footer className="pt-1 text-center text-[11px] text-zinc-600">
        Karaoke Generator v0.1.0 · Hito 1: gestión de modelos y separación en 2 stems
      </footer>
    </div>
  );
}

export default App;
