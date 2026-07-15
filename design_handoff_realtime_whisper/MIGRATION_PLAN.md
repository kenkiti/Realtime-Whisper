# Migration Plan: Tkinter → Tauri (Realtime Whisper)

現在の Tkinter フロントエンドを **Rust + Tauri** のモダン UI に置き換えるための実装計画。
デザイン仕様は同ディレクトリの [`README.md`](./README.md) と `Realtime Whisper - Modern.dc.html` を参照。

- 対象: `realtime_whisper/ui.py`（Tkinter）を Tauri の Web フロントに置換
- 方針: Python バックエンド（audio / whisper.cpp / Argos 翻訳）は**流用**し、UI 層のみ差し替える
- 進行ルール: 各フェーズ完了ごとに動作確認してから次へ進む

---

## 0. 現状の環境判定（2026-07-15 時点 / 環境構築完了）

| 要素 | 状態 | 備考 |
| --- | --- | --- |
| WebView2 ランタイム | ✅ あり | 150.x。Tauri のレンダリング基盤（Win10 に必須） |
| MSVC C++ ビルドツール | ✅ あり | `cl.exe` 14.51（VS Build Tools 18/2026）。Rust MSVC toolchain のリンカ |
| Node.js / npm | ✅ あり | v24.16 / 11.13。フロントのビルド・scaffold 用 |
| Python | ✅ あり | 3.14.5 ＋ 既存 `.venv`（バックエンド流用） |
| **Rust / cargo / rustup** | ✅ **導入済** | rustup 1.29 / rustc 1.97.0 stable-x86_64-pc-windows-msvc |
| **Tauri CLI** | ✅ **導入済** | tauri-cli 2.11.4（npm global `@tauri-apps/cli`） |

→ **ビルド前提はすべて整備済み。次は §1-3 の雛形作成から。**

---

## 1. 環境構築手順

### 1-1. Rust toolchain（MSVC ABI）

```powershell
winget install --id Rustlang.Rustup -e
# 新しいシェルで既定 MSVC ツールチェーンを確認
rustup default stable-x86_64-pc-windows-msvc
rustc --version; cargo --version
```

### 1-2. Tauri CLI（v2 系）

```powershell
npm install -g @tauri-apps/cli@latest
# または: cargo install tauri-cli --version "^2"
cargo tauri --version
```

### 1-3. プロジェクト雛形 ✅ 作成済

既存リポジトリ内に `app-tauri/` として分離配置済み（Vanilla + TypeScript、identifier `com.realtimewhisper.app`）。

```powershell
npm create tauri-app@latest app-tauri -- --template vanilla-ts --manager npm --identifier com.realtimewhisper.app --yes
cd app-tauri; npm install
```

構成: `src/`（フロント: `main.ts` / `styles.css` / `index.html`）、`src-tauri/`（Rust: `Cargo.toml` / `tauri.conf.json` / `src/` / `capabilities/` / `icons/`）。

### 1-4. 動作確認 ✅ 検証済

`cargo check`（src-tauri）で Rust + MSVC リンカ + Tauri 2.x + WebView2 まで通しでコンパイル成功（tauri-cli 2.11.4）。
GUI 起動確認は `cargo tauri dev` で実施可能（ブロッキングのため対話的に実行）。

---

## 2. アーキテクチャ決定事項：Tauri(Rust) ↔ Python 結合方式

既存バックエンドは `pyaudiowpatch`(WASAPI loopback) / whisper.cpp / `argostranslate` に強く依存し、Rust への全面移植は非現実的。以下から選択する。

- **推奨: Python サイドカー方式** — Tauri が Python を子プロセスとして起動し、JSON Lines（stdin/stdout）か localhost WebSocket で通信。既存 `realtime_whisper/` のロジック（`audio`/`backends`/`translate`/`textproc`）をほぼそのまま流用し、`ui.py` のみ置換。
- 代替: Python を FastAPI 等の HTTP/WS サーバ化して Tauri から叩く（構成は明快だが常駐サーバが増える）。
- 非推奨: `cpal` ＋ `whisper-rs` で Rust 全面移植（Argos 相当が失われ工数大）。

> **決定（2026-07-15）: Python サイドカー方式を採用。**
> Tauri が既存 Python バックエンドを子プロセスとして起動し、JSON Lines（stdout=イベント / stdin=コマンド）で通信する。
> 既存 `realtime_whisper/`（`audio`/`backends`/`translate`/`textproc`/`config`）は流用し、`ui.py`(Tkinter) を Web フロント＋薄い橋渡しプロセスに置換する。

---

## 3. 段階的な移行手順（結合方式決定後に着手）

1. **バックエンドのヘッドレス化** ✅ **完了** — `realtime_whisper/bridge.py` を新設。Tkinter 非依存で `audio`/`backends`/`translate`/`textproc`/`config` を流用し、**stdin=コマンド / stdout=イベント（JSON Lines）**で通信。トランスクリプトのマージ（`integrate_transcript`）・50行キャップ・溢れ分の `logs/transcript-YYYY-MM-DD.log` 追記もここが担う。単体起動で `ready`/`devices`/`settings`/`transcript`/`log`/`running` を正しく出力することを確認済み。
2. **通信レイヤ** ✅ **完了** — Rust（`lib.rs`）が bridge を子プロセスとして起動し、stdout の各 JSON 行を `backend-event` として webview へ中継。`send_backend_command` でコマンドを stdin へ送る。親 PID watchdog（bridge 側）で dev のハードキル時も孤児化しないことを確認（Argos の multiprocessing ワーカーもハードキルで道連れに落ちる＝リークなし）。
3. **UI 再現** ✅ **完了** — デザイン仕様どおりに実装済み（`app-tauri/`）:
   - カスタムタイトルバー（`decorations: false`）＋ window control（minimize / toggleMaximize / close を Tauri window API に接続、capabilities 付与済み）
   - ツールバー（Start/Stop・翻訳・オーバーレイ・詳細設定トグル。ローカル状態で動作）
   - 詳細設定パネル（デバイス / モデル / パス等を実フォーム要素で実装、折りたたみ）
   - 字幕表示エリア（英語＝副 / 日本語＝主）
   - ログパネル（折りたたみ、タイムスタンプ付き行）
   - `src/backend.ts` に **Backend 抽象境界**を用意。現状は `MockBackend`（デザインのサンプルデータをシード）。§3-2 完了時に `SidecarBackend` へ差し替えれば UI 層は無改修。
   - `npm run build`（tsc 型チェック＋vite build）グリーン。
4. **配線** ✅ **完了** — `backend.ts` に `SidecarBackend` を実装し、Tauri 環境では自動で `MockBackend` から切替（`isTauri()` 判定）。`backend-event` を購読して `AppState`（英語/日本語履歴・ログ・デバイス・設定）へ反映、UI 操作は `send_backend_command` 経由でコマンド送出。起動直後は `get_state` をリトライ送信して初期スナップショットを取得。snake_case(config.json) ↔ camelCase(UI) を相互変換。
5. **オーバーレイ字幕** ✅ **完了** — Tauri の第2ウィンドウ（label `overlay`、`overlay.html`/`src/overlay.ts`）として実装。frameless・透過・`alwaysOnTop`・`skipTaskbar`。`backend-event` の `transcript` を購読して最新の英語（小）＋日本語（大）行を表示、`data-tauri-drag-region` でドラッグ移動可。`オーバーレイ字幕` トグルで表示/非表示（`main.ts` が `overlayEnabled` の遷移を検知して show/hide）。位置・サイズは移動/リサイズ時に `config.json`（`overlay_position`/`overlay_size`）へ保存し、表示時に復元。Vite はマルチページ入力（index.html + overlay.html）に設定。
6. **設定の永続化** ✅ **完了** — bridge が `update_settings` 受信時に既存 `config.json` へ保存（`AppConfig`/`save_config` 流用）。UI の設定変更が即 config.json に反映される。
7. **仕上げ / 配布** ✅ **完了** — リリースビルド＋ワンクリック起動スクリプトを整備。
   - **方針**: Python(.venv) ＋ whisper.cpp バイナリ＋モデル（数 GB）はリポジトリ内前提のため、単一インストーラへの完全同梱は非現実的。**「リポジトリからネイティブ高速起動」**を配布形態とする（dev サーバー・vite 不要、黒コンソールなし）。
   - **リリースビルド**: `cd app-tauri; npm run tauri build -- --no-bundle` で `app-tauri/src-tauri/target/release/app-tauri.exe` を生成（フロントは dist にバンドル済み。NSIS/WiX 不要）。
   - **起動スクリプト**: リポジトリ直下 `run-tauri.ps1`。release exe が無ければ自動ビルド → `REALTIME_WHISPER_ROOT` / `REALTIME_WHISPER_PYTHON` を明示設定して exe を起動（どの CWD からでも .venv バックエンドを解決）。
   - 既存 Tkinter 版の `run.ps1` は残置（併存）。

> **現状**: 実配線フェーズ（§3-1〜§3-7）完了。アプリ起動 → Rust が Python bridge を spawn → 実デバイス・文字起こし・EN→JA 翻訳・オーバーレイ字幕・設定永続化まで動作。`run-tauri.ps1` でネイティブ起動可能。
> **今後の発展余地**: 完全ポータブル配布（埋め込み Python + モデル同梱の installer）、アイコン差し替え、フォント同梱（オフライン化）。

---

## 4. 未解決 / 要検討

- 結合方式の最終決定（§2）
- 翻訳 OFF 時の日本語ブロックの扱い（非表示 or プレースホルダ）— デザイン README でもプロダクトオーナー確認事項とされている
- アプリアイコン（現状 🎙 絵文字プレースホルダ）の差し替え
- 既存 Tkinter 版を残すか、置換するか（並行運用期間の有無）
