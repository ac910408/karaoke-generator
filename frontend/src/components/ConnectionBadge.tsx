import type { BackendState } from "../lib/backend";

const LABEL: Record<BackendState, string> = {
  checking: "Comprobando",
  online: "Conectado",
  offline: "Desconectado",
};

const TONE: Record<BackendState, { wrap: string; dot: string }> = {
  checking: {
    wrap: "border-amber/30 bg-amber/10 text-amber",
    dot: "bg-amber",
  },
  online: {
    wrap: "border-mint/30 bg-mint/10 text-mint",
    dot: "bg-mint",
  },
  offline: {
    wrap: "border-coral/30 bg-coral/10 text-coral",
    dot: "bg-coral",
  },
};

interface ConnectionBadgeProps {
  state: BackendState;
  latencyMs?: number | null;
}

export function ConnectionBadge({ state, latencyMs }: ConnectionBadgeProps) {
  const tone = TONE[state];

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors ${tone.wrap}`}
      role="status"
      aria-live="polite"
    >
      <span className="relative flex size-2">
        {state === "online" && (
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-mint opacity-60" />
        )}
        {state === "checking" && (
          <span className="absolute inline-flex size-full animate-pulse rounded-full bg-amber opacity-60" />
        )}
        <span className={`relative inline-flex size-2 rounded-full ${tone.dot}`} />
      </span>
      {LABEL[state]}
      {state === "online" && latencyMs != null && (
        <span className="font-normal opacity-70">{latencyMs} ms</span>
      )}
    </span>
  );
}
