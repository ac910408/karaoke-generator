import { useCallback, useEffect, useRef, useState } from "react";
import { api, type SeparationJob } from "../lib/api";

export function useSeparationJob() {
  const [job, setJob] = useState<SeparationJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const sourceRef = useRef<EventSource | null>(null);

  const closeStream = useCallback(() => {
    sourceRef.current?.close();
    sourceRef.current = null;
  }, []);

  const start = useCallback(
    async (inputPath: string, modelId: string) => {
      closeStream();
      setIsStarting(true);
      setError(null);
      setJob(null);

      try {
        const created = await api.startSeparation(inputPath, modelId);
        setJob(created);

        const source = new EventSource(api.jobEventsUrl(created.id));
        sourceRef.current = source;

        source.onmessage = (event) => {
          const next = JSON.parse(event.data) as SeparationJob;
          setJob(next);

          if (next.status === "done" || next.status === "error") {
            closeStream();
            if (next.status === "error") {
              setError(next.error ?? "La separación falló");
            }
          }
        };

        source.onerror = () => {
          closeStream();
        };
      } catch (err) {
        setError(err instanceof Error ? err.message : "No se pudo iniciar la separación");
      } finally {
        setIsStarting(false);
      }
    },
    [closeStream],
  );

  const reset = useCallback(() => {
    closeStream();
    setJob(null);
    setError(null);
  }, [closeStream]);

  useEffect(() => () => closeStream(), [closeStream]);

  return { job, error, isStarting, start, reset };
}
