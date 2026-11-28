import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ModelCatalogResponse } from "../lib/api";

export function useCatalog() {
  const [catalog, setCatalog] = useState<ModelCatalogResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      const next = await api.getCatalog();
      setCatalog(next);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el catálogo");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { catalog, loading, error, reload };
}

export function useSongs(refreshToken = 0) {
  const [songs, setSongs] = useState<Awaited<ReturnType<typeof api.getSongs>>>([]);

  useEffect(() => {
    let cancelled = false;

    void api
      .getSongs()
      .then((list) => {
        if (!cancelled) setSongs(list);
      })
      .catch(() => {
        if (!cancelled) setSongs([]);
      });

    return () => {
      cancelled = true;
    };
  }, [refreshToken]);

  return songs;
}

export function useModelDownloads(onFinished?: () => void) {
  const [states, setStates] = useState<Record<string, Awaited<ReturnType<typeof api.startDownload>>>>({});
  const [error, setError] = useState<string | null>(null);
  const sources = useRef<Record<string, EventSource>>({});
  const finishedCallback = useRef(onFinished);
  finishedCallback.current = onFinished;

  const closeSource = useCallback((modelId: string) => {
    sources.current[modelId]?.close();
    delete sources.current[modelId];
  }, []);

  const download = useCallback(
    async (modelId: string) => {
      setError(null);

      try {
        const initial = await api.startDownload(modelId);
        setStates((prev) => ({ ...prev, [modelId]: initial }));

        if (initial.status === "done") {
          finishedCallback.current?.();
          return;
        }

        closeSource(modelId);
        const source = new EventSource(api.downloadEventsUrl(modelId));
        sources.current[modelId] = source;

        source.onmessage = (event) => {
          const next = JSON.parse(event.data) as Awaited<
            ReturnType<typeof api.startDownload>
          >;
          setStates((prev) => ({ ...prev, [modelId]: next }));

          if (next.status === "done") {
            closeSource(modelId);
            finishedCallback.current?.();
          } else if (next.status === "error") {
            closeSource(modelId);
            setError(next.error ?? "La descarga falló");
          }
        };

        source.onerror = () => {
          closeSource(modelId);
          setError("Se perdió la conexión durante la descarga");
        };
      } catch (err) {
        setError(err instanceof Error ? err.message : "No se pudo iniciar la descarga");
      }
    },
    [closeSource],
  );

  useEffect(
    () => () => {
      Object.values(sources.current).forEach((source) => source.close());
      sources.current = {};
    },
    [],
  );

  return { states, download, error };
}
