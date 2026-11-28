import { BACKEND_URL, type BackendState, type HealthCheck } from "../lib/backend";
import { RefreshIcon, ServerIcon } from "./icons";

interface EnginePanelProps {
  state: BackendState;
  health: HealthCheck | null;
  isRefreshing: boolean;
  onRefresh: () => void;
}

const HEADLINE: Record<BackendState, string> = {
  checking: "Comprobando el motor local…",
  online: "Motor local conectado",
  offline: "Motor local desconectado",
};

const TONE: Record<BackendState, string> = {
  checking: "border-amber/30 bg-amber/7 text-amber",
  online: "border-mint/30 bg-mint/7 text-mint",
  offline: "border-coral/30 bg-coral/7 text-coral",
};

function formatUptime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);

  if (hours > 0) return `${hours} h ${minutes} min`;
  if (minutes > 0) return `${minutes} min ${total % 60} s`;
  return `${total} s`;
}

function formatClock(date: Date): string {
  return date.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function Row({
  label,
  value,
  mono = false,
  title,
}: {
  label: string;
  value: string;
  mono?: boolean;
  title?: string;
}) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <dt className="shrink-0 text-[12px] text-zinc-500">{label}</dt>
      <dd
        className={`min-w-0 truncate text-right text-[12px] text-zinc-300 ${
          mono ? "font-mono text-[11px]" : ""
        }`}
        title={title ?? value}
      >
        {value}
      </dd>
    </div>
  );
}

export function EnginePanel({ state, health, isRefreshing, onRefresh }: EnginePanelProps) {
  const data = health?.data ?? null;

  return (
    <section className="panel p-6">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="grid size-8 place-items-center rounded-xl border border-hairline/70 bg-white/4 text-zinc-400">
            <ServerIcon className="size-4" />
          </span>
          <div>
            <h2 className="text-sm font-semibold text-white">Motor local</h2>
            <p className="text-[11px] text-zinc-500">FastAPI · Python</p>
          </div>
        </div>

        <button
          type="button"
          className="ghost-button px-2.5 py-2"
          onClick={onRefresh}
          aria-label="Volver a comprobar la conexión"
          title="Volver a comprobar"
        >
          <RefreshIcon className={`size-4 ${isRefreshing ? "animate-spin" : ""}`} />
        </button>
      </header>

      <div
        className={`mt-4 flex items-center gap-2.5 rounded-2xl border px-4 py-2.5 text-[13px] font-medium ${TONE[state]}`}
        role="status"
        aria-live="polite"
      >
        <span className="relative flex size-2 shrink-0">
          <span className="relative inline-flex size-2 rounded-full bg-current" />
        </span>
        {HEADLINE[state]}
      </div>

      <dl className="mt-4 space-y-2.5">
        <Row label="Endpoint" value={BACKEND_URL} mono />
        <Row label="Versión API" value={data?.version ?? "—"} />
        <Row
          label="Python"
          value={data?.python_version ?? "—"}
          title={data?.python_executable ?? undefined}
        />
        <Row
          label="Plataforma"
          value={data?.platform ?? "—"}
          title={data?.platform ?? undefined}
        />
        <Row label="Latencia" value={health?.latencyMs != null ? `${health.latencyMs} ms` : "—"} />
        <Row
          label="Uptime"
          value={data ? formatUptime(data.uptime_seconds) : "—"}
        />
        <Row
          label="Última comprobación"
          value={health ? formatClock(health.checkedAt) : "—"}
        />
      </dl>

      {state === "offline" && (
        <div className="mt-5 rounded-xl border border-coral/25 bg-coral/6 p-3">
          <p className="text-[12px] font-medium text-coral">Inicia el backend en otra terminal:</p>
          <code className="mt-2 block overflow-x-auto rounded-lg bg-black/50 px-3 py-2 font-mono text-[11px] leading-relaxed text-zinc-300">
            cd backend
            <br />
            .venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
          </code>
          {health?.error && (
            <p className="mt-2 text-[11px] text-coral/80">{health.error}</p>
          )}
        </div>
      )}
    </section>
  );
}
