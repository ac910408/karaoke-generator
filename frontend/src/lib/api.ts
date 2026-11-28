/** Cliente del backend local: catálogo de modelos, descargas y Etapa 1. */

export const BACKEND_URL = (
  import.meta.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export interface HealthPayload {
  status: string;
  service: string;
  version: string;
  python_version: string;
  python_executable: string;
  platform: string;
  uptime_seconds: number;
  timestamp: string;
}

export interface GpuInfo {
  available: boolean;
  name: string | null;
  vram_total_gb: number | null;
  vram_free_gb: number | null;
  driver_version: string | null;
  cuda_version: string | null;
  source: string | null;
}

export interface HardwareReport {
  os: string;
  python_version: string;
  python_executable: string;
  cpu_model: string;
  cpu_physical_cores: number;
  cpu_logical_cores: number;
  ram_total_gb: number;
  ram_available_gb: number;
  gpu: GpuInfo;
  cuda_available: boolean;
  onnx_cuda_available: boolean;
  ffmpeg_available: boolean;
}

export interface ModelFile {
  filename: string;
  size_bytes: number;
  size_mb: number;
}

export type ModelTier = "max_quality" | "balanced" | "fast" | "versatile";
export type DownloadStatus = "idle" | "downloading" | "done" | "error";

export interface DownloadState {
  model_id: string;
  status: DownloadStatus;
  downloaded_bytes: number;
  total_bytes: number;
  percent: number;
  speed_bps: number;
  current_file: string | null;
  error: string | null;
  updated_at: string;
  version: number;
}

export interface ModelEntry {
  id: string;
  name: string;
  family: string;
  tier: ModelTier;
  tier_label: string;
  description: string;
  quality_sdr: number;
  quality_note: string;
  min_vram_gb: number;
  runs_on_cpu: boolean;
  license: string;
  stems: string[];
  primary_file: string;
  config_file: string | null;
  speed_gpu: number;
  speed_cpu: number;
  files: ModelFile[];
  size_bytes: number;
  size_mb: number;
  downloaded: boolean;
  download: DownloadState;
}

export interface ModelCatalogResponse {
  hardware: HardwareReport;
  recommended_model_id: string;
  recommended_device: string;
  recommendation_reason: string;
  downloaded_ids: string[];
  cached_bytes: number;
  models: ModelEntry[];
}

export interface AudioMetadata {
  title: string;
  artist: string;
  album: string | null;
  duration_seconds: number;
  sample_rate: number;
  channels: number;
  frames: number;
  file_name: string;
}

export type JobStatus = "queued" | "running" | "done" | "error";

export interface SeparationJob {
  id: string;
  status: JobStatus;
  phase: string;
  message: string;
  progress: number;
  model_id: string;
  model_name: string;
  input_file: string;
  metadata: AudioMetadata | null;
  song_id: string | null;
  song_dir: string | null;
  outputs: Record<string, string>;
  error: string | null;
  eta_seconds: number | null;
  elapsed_seconds: number;
  started_at: string | null;
  finished_at: string | null;
  version: number;
}

export interface SongSummary {
  id: string;
  title: string;
  artist: string;
  album: string | null;
  duration_seconds: number | null;
  sample_rate: number | null;
  model_name: string | null;
  created_at: string | null;
  song_dir: string;
  instrumental_url: string;
  vocals_url: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BACKEND_URL}${path}`, {
    ...init,
    headers: { Accept: "application/json", ...(init?.headers ?? {}) },
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      /* respuesta sin JSON */
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export function absoluteUrl(path: string): string {
  return path.startsWith("http") ? path : `${BACKEND_URL}${path}`;
}

export const api = {
  getHealth: () => request<HealthPayload>("/health"),
  getCatalog: () => request<ModelCatalogResponse>("/models"),
  startDownload: (modelId: string) =>
    request<DownloadState>(`/models/${modelId}/download`, { method: "POST" }),
  downloadEventsUrl: (modelId: string) =>
    `${BACKEND_URL}/models/${modelId}/download/events`,
  startSeparation: (inputPath: string, modelId: string) =>
    request<SeparationJob>("/separation/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ input_path: inputPath, model_id: modelId }),
    }),
  jobEventsUrl: (jobId: string) => `${BACKEND_URL}/separation/jobs/${jobId}/events`,
  getSongs: () => request<SongSummary[]>("/songs"),
};
