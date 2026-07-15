# Realtime Whisper — Tauri frontend

Rust + Tauri (WebView2) rebuild of the Realtime Whisper UI, replacing the original
Tkinter frontend. The Python pipeline (audio capture, whisper.cpp, Argos EN→JA) is
reused unchanged and driven as a **sidecar** over a JSON-Lines protocol.

See `../design_handoff_realtime_whisper/MIGRATION_PLAN.md` for the full migration
notes and `../design_handoff_realtime_whisper/README.md` for the visual spec.

## Architecture

```
┌────────────── Tauri app (app-tauri.exe) ──────────────┐
│  main window (index.html / src/main.ts)  ── UI        │
│  overlay window (overlay.html / overlay.ts) ── subs   │
│  Rust (src-tauri/src/lib.rs)                          │
│    · spawns the Python bridge as a child process      │
│    · stdout JSON  → emits "backend-event" to webviews │
│    · "send_backend_command" → child stdin             │
└───────────────────────┬───────────────────────────────┘
                        │ JSON Lines (stdin/stdout)
             ┌──────────▼───────────┐
             │ realtime_whisper.bridge (../.venv) │
             │  audio · whisper.cpp · Argos · textproc │
             └────────────────────────────────────┘
```

- `src/backend.ts` is the single seam the UI talks to. Under Tauri it uses
  `SidecarBackend` (real pipeline); in a plain browser (`vite dev`) it falls back
  to `MockBackend` so the UI still renders.
- The bridge owns the canonical transcript: overlap merging, the 50-line on-screen
  cap, EN↔JA index alignment, and spilling overflow to
  `../logs/transcript-YYYY-MM-DD.log`.

## Run

**Native (recommended)** — from the repo root:

```powershell
..\run-tauri.ps1
```

Builds the release binary on first run, then launches the window(s) and the
Python backend. No dev server, no console window.

**Development** (hot reload):

```powershell
npm install          # first time
npm run tauri dev
```

**Build the release binary only:**

```powershell
npm run tauri build -- --no-bundle
# → src-tauri/target/release/app-tauri.exe
```

## Requirements

- Rust (MSVC toolchain), Node.js, WebView2 runtime.
- The repo's Python `.venv` (`..\setup.ps1`) plus the whisper.cpp Vulkan build and
  `ggml-*.bin` model under `..\whisper.cpp\` (same as the Tkinter app).

## Backend location override

The app finds the repo by walking up from its working directory. To run the exe
from elsewhere, set:

- `REALTIME_WHISPER_ROOT` — repo root (contains `realtime_whisper/bridge.py`)
- `REALTIME_WHISPER_PYTHON` — path to the venv `python.exe`

`run-tauri.ps1` sets both automatically.
