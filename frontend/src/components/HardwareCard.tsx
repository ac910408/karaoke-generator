import type { ReactNode } from "react";
import type { HardwareReport } from "../lib/api";
import { CpuIcon, GpuIcon, HardDriveIcon, RamIcon, RefreshIcon } from "./icons";

interface HardwareCardProps {
  hardware: HardwareReport;
  cachedBytes: number;
  onRefresh: () => void;
  isRefreshing: boolean;
}

function Row({
  icon,
  label,
  value,
  detail,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  detail?: string;
}) {
  return (
    <div className="flex items-start gap-3">
      <span className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-lg border border-hairline/70 bg-white/4 text-zinc-400">
        {icon}
      </span>
      <div className="min-w-0">
        <p className="text-[11px] uppercase tracking-[0.16em] text-zinc-500">{label}</p>
        <p className="truncate text-[13px] text-zinc-200" title={value}>
          {value}
        </p>
        {detail && (
          <p className="truncate text-[11px] text-zinc-500" title={detail}>
            {detail}
          </p>
        )}
      </div>
    </div>
  );
}

export function HardwareCard({ hardware, cachedBytes, onRefresh, isRefreshing }: HardwareCardProps) {
  const gpu = hardware.gpu;
  const cachedGb = cachedBytes / 1024 ** 3;

  return (
    <section className="panel p-6">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-white">Hardware detectado</h2>
          <p className="text-[11px] text-zinc-500">
            Los modelos se recomiendan según la VRAM, la RAM y los núcleos
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          className="ghost-button px-2.5 py-2"
          aria-label="Volver a detectar el hardware"
          title="Volver a detectar"
        >
          <RefreshIcon className={`size-4 ${isRefreshing ? "animate-spin" : ""}`} />
        </button>
      </header>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <Row
          icon={<GpuIcon className="size-3.5" />}
          label="GPU"
          value={gpu.available ? (gpu.name ?? "GPU NVIDIA") : "Sin GPU NVIDIA"}
          detail={
            gpu.available && gpu.vram_total_gb
              ? `${gpu.vram_total_gb.toFixed(1)} GB VRAM${
                  gpu.vram_free_gb != null ? ` · ${gpu.vram_free_gb.toFixed(1)} GB libres` : ""
                }`
              : "Se usará la CPU"
          }
        />
        <Row
          icon={<CpuIcon className="size-3.5" />}
          label="CPU"
          value={`${hardware.cpu_physical_cores} núcleos · ${hardware.cpu_logical_cores} hilos`}
          detail={hardware.cpu_model}
        />
        <Row
          icon={<RamIcon className="size-3.5" />}
          label="Memoria RAM"
          value={`${hardware.ram_total_gb.toFixed(1)} GB`}
          detail={`${hardware.ram_available_gb.toFixed(1)} GB disponibles`}
        />
        <Row
          icon={<HardDriveIcon className="size-3.5" />}
          label="Aceleración"
          value={
            hardware.cuda_available
              ? `CUDA ${gpu.cuda_version ?? ""} (PyTorch + ONNX)`.replace("  ", " ").trim()
              : hardware.onnx_cuda_available
                ? "CUDA solo en ONNX Runtime"
                : "Solo CPU"
          }
          detail={hardware.ffmpeg_available ? "FFmpeg listo" : "FFmpeg no disponible"}
        />
      </div>

      <p className="mt-4 border-t border-hairline/60 pt-3 text-[11px] text-zinc-500">
        Modelos en caché: {cachedGb > 0 ? `${cachedGb.toFixed(2)} GB` : "ninguno todavía"}
      </p>
    </section>
  );
}
