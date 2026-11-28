import { useCallback, useEffect, useRef, useState } from "react";
import { fetchHealth, type HealthCheck } from "../lib/backend";

const POLL_INTERVAL_MS = 5000;

/**
 * Consulta el estado del backend al montar y luego cada 5 segundos.
 * `refresh()` permite forzar una comprobación manual.
 */
export function useBackendHealth() {
  const [health, setHealth] = useState<HealthCheck | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(true);
  const inFlight = useRef(false);

  const refresh = useCallback(async () => {
    if (inFlight.current) return;

    inFlight.current = true;
    setIsRefreshing(true);

    try {
      setHealth(await fetchHealth());
    } finally {
      inFlight.current = false;
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const intervalId = window.setInterval(() => void refresh(), POLL_INTERVAL_MS);

    return () => window.clearInterval(intervalId);
  }, [refresh]);

  return {
    state: health?.state ?? "checking",
    health,
    isRefreshing,
    refresh,
  };
}
