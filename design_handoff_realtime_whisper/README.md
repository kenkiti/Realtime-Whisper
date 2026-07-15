# Handoff: Realtime Whisper — Modern UI Redesign

## Overview
Redesign of an existing Tkinter (Python) desktop app — "Realtime Whisper" — a realtime speech transcription/translation tool (whisper.cpp backend, EN→JA via Argos). Used while watching foreign-language Twitch streams: it transcribes and translates audio in real time, showing subtitles. The goal of this handoff is to rebuild this UI as a native desktop app in **Rust + Tauri**, replacing the current Tkinter frontend while keeping (or re-wiring) the existing Python/whisper.cpp backend logic as needed.

## About the Design Files
The file in this bundle (`Realtime Whisper - Modern.dc.html`) is a **design reference built in HTML/CSS** — a static, high-fidelity mockup of the intended look, layout, and states. It is NOT production code to embed or copy directly into the Tauri app. The task is to **recreate this design inside a Tauri app** (HTML/CSS/JS frontend via Tauri's webview, or a Rust-side UI approach if preferred) — using Tauri's standard project structure, and wiring the visual components up to real state (audio devices, whisper.cpp process control, translation engine, logs) instead of the placeholder/static content shown here.

## Fidelity
**High-fidelity (hifi).** Colors, spacing, typography, border radii, and component states shown are final — recreate pixel-close. Placeholder/sample content (device names, file paths, transcript text, log lines) should be replaced with live data from the app's real state.

## Screens / Views
This is a single-window app with one screen containing collapsible sections (no navigation/routing).

### Window Chrome
- Custom title bar, height 44px, background `oklch(0.14 0.012 260)` (near-black neutral), bottom border `1px solid oklch(0.26 0.012 260)`.
- Left: 20×20px rounded-square icon (bg `oklch(0.68 0.14 250)` blue accent, 🎙 placeholder glyph) + app name "Realtime Whisper", 13px/600 weight, color `oklch(0.9 0.005 260)`.
- Right: three 44×44px window-control buttons (minimize —, maximize ▢, close ✕). Close button turns red (`oklch(0.55 0.18 25)`) on hover; others turn `oklch(0.22 0.012 260)` on hover.
- In Tauri, implement with a custom titlebar (`decorations: false` in `tauri.conf.json`) and Tauri's window API (`appWindow.minimize()`, `toggleMaximize()`, `close()`).

### Toolbar (primary controls row)
- Padding 14px 20px, bottom border matching title bar.
- **Start/Stop button**: pill-ish rounded (8px radius), 9px/18px padding, white text 13px/600. Background is state-driven: running → red `oklch(0.55 0.16 25)`, stopped → blue `oklch(0.6 0.15 250)`. Includes an 8px status dot (lighter tint of same hue) before the label. Label text toggles "Start"/"Stop".
- Vertical divider (1px, `oklch(0.28 0.012 260)`).
- **翻訳 (Translation) toggle button**: outlined pill, border `oklch(0.32 0.012 260)`, background transparent when off / `oklch(0.3 0.1 250)` when on. Label shows "翻訳 ON" / "翻訳 OFF".
- **オーバーレイ字幕 (Topmost overlay) toggle button**: same visual pattern as translation toggle, independent state. Toggles a topmost/always-on-top subtitle overlay window.
- **詳細設定 (Advanced settings) toggle button**: sits directly next to the overlay toggle. Transparent bg, same border style, label "詳細設定" + ▼/▲ arrow indicating collapsed/expanded state.
- Right-aligned monospace caption: `chunk 4.0s · overlap 1.5s` (font: JetBrains Mono, 11.5px, color `oklch(0.55 0.01 260)`).

### Advanced settings panel (collapsible, hidden by default)
Revealed by the 詳細設定 button. Background `oklch(0.15 0.012 260)`, 2-column grid, 14/24px gaps, 16px/20px padding, 12px base font.
Fields (each: label in `oklch(0.55 0.01 260)` above a dark input-style box `oklch(0.13 0.012 260)` bg, `1px solid oklch(0.28 0.012 260)` border, text `oklch(0.85 0.005 260)`):
- 入力デバイス (Input device) — dropdown, e.g. "22: スピーカー (4- High Definition Audio) [Loopback]"
- モデル (Model) — dropdown, e.g. "medium.en"
- デバイスモード (Device mode) — dropdown, e.g. "auto"
- Whisper backend — dropdown, e.g. "whisper.cpp"
- Compute type — dropdown, e.g. "auto"
- whisper.cpp exe (full width, spans 2 columns) — path text field, monospace 11px, helper text "(blank = auto detect)"
- whisper.cpp model (full width) — path text field, monospace 11px, helper text "(blank = auto from model)"
- Chunk seconds — numeric field, e.g. "4.0"
- Overlap seconds — numeric field, e.g. "1.5"
- Action row (spans 2 columns): three outlined buttons — "Prepare Whisper", "Reload デバイス一覧", "Prepare Argos en→ja". 7px/14px padding, 6px radius, transparent bg, `oklch(0.32 0.012 260)` border, text `oklch(0.85 0.005 260)`, 11.5px font.

### Subtitle display (primary focal area)
- Container padding 22px/20px/16px on `oklch(0.17 0.012 260)` background (matches window bg).
- Inner card: pure black (`oklch(0 0 0)`) background, 12px radius, 28px/32px padding, min-height 230px, 1px border `oklch(0.24 0.01 260)`. Styled like Chrome's live-caption overlay — black background, white text.
- **English** row: uppercase label 11px/600, letter-spacing 0.6px, color `oklch(0.55 0.01 260)`; transcript text 21px, line-height 1.5, color `oklch(0.75 0.005 260)` (dimmer — secondary).
- 1px divider (`oklch(0.22 0 0)`) between English and Japanese blocks.
- **日本語 (Japanese)** row: same label style; translated text is the visual priority — 30px, line-height 1.5, font-weight 600, pure white. Both language rows are always visible simultaneously (stacked, not tabbed).

### Log panel (collapsible, collapsed by default)
- Toggle header bar: full width, `oklch(0.14 0.012 260)` bg, 10px/20px padding, small green status dot (`oklch(0.7 0.15 150)`) + "Log" label (12px, `oklch(0.65 0.01 260)`), ▼/▲ arrow at right indicating state.
- Expanded content: fixed 150px height, scrollable, `oklch(0.12 0.012 260)` bg, monospace 11px, line-height 1.7, text color `oklch(0.55 0.01 260)`. Content is timestamped `[INFO]` log lines (`YYYY-MM-DD HH:MM:SS,mmm [INFO] message`).

## Interactions & Behavior
- Start/Stop: toggles `running` state; changes button color/label/dot color. In the real app this starts/stops the whisper.cpp transcription subprocess and audio capture.
- 翻訳 toggle: toggles translation on/off (whether Argos EN→JA runs on transcribed text). When off, the 日本語 block presumably shows nothing or stays empty — decide with product owner if it should hide entirely or show a placeholder.
- オーバーレイ字幕 toggle: shows/hides a separate always-on-top subtitle overlay window (for overlaying captions on top of other apps, e.g. a fullscreen Twitch stream).
- 詳細設定: expands/collapses the advanced settings panel in place (no animation specified — a simple height/opacity transition, ~150-200ms ease, is reasonable).
- Log header: expands/collapses the log panel in place, same transition treatment.
- No page navigation/routing — all interactions are local state toggles within one window.
- Hover states: window control buttons darken/redden as described above; other buttons should get a subtle lightening on hover (not specified precisely — use +3-5% lightness in oklch as a rule of thumb).

## State Management
Minimal local UI state needed:
- `running: bool` — whisper capture/transcription active
- `translationOn: bool`
- `topmostOn: bool` (overlay visibility)
- `advancedOpen: bool`
- `logOpen: bool`
- Live data (backend-driven, not just UI state): current English transcript line, current Japanese translation line, log line list (append-only, likely ring-buffered), list of available audio input devices, selected device/model/mode, whisper.cpp exe/model paths, chunk/overlap seconds, compute type.

## Design Tokens
**Colors** (all in oklch; L C H):
- Window background: `oklch(0.17 0.012 260)`
- Title bar / darkest surface: `oklch(0.14 0.012 260)`
- Panel surface (advanced settings bg): `oklch(0.15 0.012 260)`
- Input/field bg: `oklch(0.13 0.012 260)`
- Borders (general): `oklch(0.26 0.012 260)` to `oklch(0.32 0.012 260)`
- Text primary: `oklch(0.95 0.005 260)` / `oklch(0.9 0.005 260)`
- Text secondary/dim: `oklch(0.55–0.65 0.01 260)`
- Accent blue (Start button, active toggles): `oklch(0.6–0.68 0.14–0.15 250)`
- Danger/stop red: `oklch(0.55–0.6 0.16–0.18 25)`
- Status green (log dot): `oklch(0.7 0.15 150)`
- Subtitle card: pure black `oklch(0 0 0)` / white text `oklch(1 0 0)`

**Typography**:
- UI font: Inter (400/500/600/700)
- Monospace (paths, log, chunk/overlap caption): JetBrains Mono (400/500)
- English subtitle: 21px/400
- Japanese subtitle: 30px/600 (primary focal size)
- Labels/captions: 11–13px

**Radii**: buttons/fields 6–8px, subtitle card 12px, outer window 14px.
**Shadow**: outer window `0 30px 60px -20px oklch(0 0 0 / 0.5)`.

## Assets
No image assets — the 🎙 mic glyph is a placeholder emoji for the app icon; replace with a proper app icon asset in the real build. All other visuals are CSS-drawn (no icons/SVGs beyond simple text glyphs for window controls and arrows).

## Files
- `Realtime Whisper - Modern.dc.html` — full design reference (single file, inline styles). Open directly in a browser to view. Contains working toggle interactions (advanced/log collapse, translation/topmost/start-stop state) implemented in vanilla component state — useful as a behavioral reference alongside the visual one.
