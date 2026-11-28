/**
 * Estado del motor local (Hito 0). El resto de la API vive en `lib/api.ts`.
 */

import { BACKEND_URL, type HealthPayload } from "./api";

export { BACKEND_URL };
export type { HealthPayload };

export type BackendState = "checking" | "online" | "offline";

export interface HealthCheck {
  state: BackendState;
  latencyMs: number | null;
  data: HealthPayload | null;
  error: string | null;
  checkedAt: Date;
}

const REQUEST_TIMEOUT_MS = 3000;

export async function fetchHealth(): Promise<HealthCheck> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const startedAt = performance.now();

  try {
    const response = await fetch(`${BACKEND_URL}/health`, {
      signal: controller.signal,
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    const latencyMs = Math.round(performance.now() - startedAt);

    if (!response.ok) {
      return {
        state: "offline",
        latencyMs,
        data: null,
        error: `El backend respondió con HTTP ${response.status}`,
        checkedAt: new Date(),
      };
    }

    const data = (await response.json()) as HealthPayload;

    return {
      state: data.status === "ok" ? "online" : "offline",
      latencyMs,
      data,
      error: null,
      checkedAt: new Date(),
    };
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === "AbortError";

    return {
      state: "offline",
      latencyMs: null,
      data: null,
      error: timedOut
        ? "El backend no respondió a tiempo"
        : "No se pudo conectar con el backend local",
      checkedAt: new Date(),
    };
  } finally {
    window.clearTimeout(timer);
  }
}
