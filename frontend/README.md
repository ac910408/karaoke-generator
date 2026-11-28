# Frontend — Karaoke Generator

Shell de escritorio: **Tauri v2 + React 19 + TypeScript + Tailwind CSS v4**.

## Comandos

Desde `frontend/`:

| Comando | Descripción |
| :--- | :--- |
| `pnpm dev` | Solo la interfaz web en <http://localhost:1420> |
| `pnpm tauri dev` | App de escritorio en modo desarrollo (Vite + Rust) |
| `pnpm typecheck` | Verificación de tipos |
| `pnpm build` | Build de la interfaz |
| `pnpm tauri build` | Empaquetado de la app |

## Organización

- `src/App.tsx` — pantalla principal (reproductor oscuro + panel del motor local).
- `src/components/` — tarjetas y badges reutilizables.
- `src/hooks/useBackendHealth.ts` — sondeo de `GET /health` cada 5 s.
- `src/lib/backend.ts` — cliente HTTP del backend local (`VITE_BACKEND_URL`).
- `src-tauri/` — configuración de Tauri, permisos (`capabilities/`) y plugins
  (`opener`, `dialog` para futuras selecciones de archivos).

El backend debe estar corriendo en `http://127.0.0.1:8000`; ver el [README raíz](../README.md).
