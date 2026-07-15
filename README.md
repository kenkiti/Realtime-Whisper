# Realtime Whisper

Windows 向けの、**ローカル完結型**リアルタイム音声認識＆翻訳アプリです。PC の再生音（配信・動画など）を WASAPI loopback で拾い、英語をリアルタイムに文字起こしし、必要なら日本語へ翻訳して字幕表示します。

方針は **外部サービスに頼らず、AMD GPU を含むローカル環境で動くこと**。文字起こしは `whisper.cpp`、翻訳は `Argos Translate`、いずれもあなたの PC 内で実行され、音声やテキストを外部に送信しません（翻訳モデルの初回ダウンロードのみオンライン）。

![Realtime Whisper](Screenshot.png)

## 特徴

- **リアルタイム英語文字起こし** — PC 再生音を WASAPI loopback で取得
- **日本語翻訳（Argos Translate, en→ja）** — ローカル実行・オフライン
- **字幕の履歴表示** — 最新行を下に積み上げ、最大 50 行を保持、あふれた行は日付付きログ（`logs/transcript-YYYY-MM-DD.log`）へ保存
- **常時最前面のオーバーレイ字幕** — フルスクリーン配信などの上に重ねて表示
- **2 つのフロントエンド** — モダンな UI（Rust + Tauri）と、従来の軽量 UI（Python + Tkinter）
- **バックエンド切替** — `whisper.cpp` / `faster-whisper`。AMD GPU 向けに Vulkan ビルドの `whisper-cli.exe` を利用（黒コンソールは非表示で実行）
- 設定保存（`config.json`）とログ（`logs/`）

## 2 つのフロントエンド

音声取得・whisper・翻訳のバックエンドは共通で、UI が 2 種類あります。

| UI | 技術 | 起動 | 備考 |
| --- | --- | --- | --- |
| **Modern（推奨）** | Rust + Tauri (WebView2) | `.\run-tauri.ps1` | 上のスクリーンショットの画面。オーバーレイ字幕・履歴表示 |
| Classic | Python + Tkinter | `.\run.ps1` | 依存が軽い従来版 |

Modern 版は Python バックエンドを**サイドカー**として起動し、JSON Lines で通信します（設計メモ: [`design_handoff_realtime_whisper/MIGRATION_PLAN.md`](design_handoff_realtime_whisper/MIGRATION_PLAN.md)）。

## 動作環境 / 前提

- Windows 10 / 11
- Python 仮想環境 `.venv`（`.\setup.ps1` で作成）
- `whisper.cpp` の Vulkan ビルド exe とモデル（AMD GPU 想定）
  - `.\whisper.cpp\vulkan\bin\whisper-cli.exe`
  - `.\whisper.cpp\models\ggml-*.bin`
- Modern（Tauri）版はさらに **Rust（MSVC toolchain）・Node.js・WebView2 ランタイム**

> **CUDA 前提のアプリではありません。** AMD GPU では `whisper.cpp` の Vulkan ビルドを使います。

## セットアップ

### 1. Python 環境

```powershell
.\setup.ps1
```

`.venv` の作成・`pip` 更新・`requirements.txt` のインストールを行います。

### 2. whisper.cpp（Vulkan / portable）

portable な Vulkan ビルドを次の場所に配置します。

- `.\whisper.cpp\vulkan\bin\whisper-cli.exe`（近くに必要 DLL: `libc++.dll` / `libunwind.dll` / `libomp.dll`）
- `.\whisper.cpp\models\ggml-*.bin`

ビルドスクリプト（system-wide の MinGW を汚さない運用）:

```powershell
.\scripts\build_whisper_cpp_portable.ps1
```

### 3. （Modern 版のみ）Rust / Node

`rustup`（MSVC toolchain）と Node.js を導入します。依存の取得はスクリプトが自動で行います。

## 起動

### Modern（Tauri）

```powershell
.\run-tauri.ps1
```

初回のみリリースビルド、以降は即起動します。メインウィンドウ（と有効時はオーバーレイ）が立ち上がり、Python バックエンドは自動起動します。

- ホットキー: `Ctrl+Enter` で開始 / `Esc` で停止
- **メインウィンドウを閉じると、オーバーレイ・バックエンドも含めて完全終了**します

### Classic（Tkinter）

```powershell
.\run.ps1
```

## 使い方（画面）

| 項目 | 説明 |
| --- | --- |
| **Start / Stop** | 文字起こしの開始 / 停止 |
| **翻訳 ON/OFF** | 日本語訳（Argos en→ja）の切替 |
| **オーバーレイ字幕 ON/OFF** | 最前面の字幕ウィンドウの表示 / 非表示 |
| **詳細設定** | 入力デバイス / モデル / whisper.cpp の exe・モデルパス / chunk・overlap 秒 など |

## 処理の流れ

1. WASAPI loopback で音声を取得
2. 16kHz mono に整形
3. `whisper.cpp`（または `faster-whisper`）で英語文字起こし
4. クリーニング・重複抑制・overlap マージ（chunk の切れ目で発話が途切れないよう連結）
5. 翻訳 ON なら Argos で日本語化

すべてローカル実行です。翻訳モデルの初回ダウンロードのみオンライン通信が発生します。

## ローカル完結について

- **文字起こし**: `whisper.cpp`（ローカル、AMD GPU / Vulkan 対応）
- **翻訳**: `Argos Translate`（ローカル、初回のみモデル DL。以降は `.state/argos/` に保存されオフライン）
- 音声データ・翻訳テキストを外部へ送信しません

## ファイル構成

- `realtime_whisper/` — 共通バックエンド（役割ごとに分割）
  - `config.py` / `audio.py` / `backends.py` / `translate.py` / `textproc.py`
  - `bridge.py` — Tauri 版のためのヘッドレス JSON-Lines ブリッジ
  - `ui.py` / `overlay.py` — Tkinter 版 UI
- `app-tauri/` — Modern 版（Rust + Tauri）フロントエンド（詳細は [`app-tauri/README.md`](app-tauri/README.md)）
- `app.py` / `run.ps1` / `launch_gui.bat` — Tkinter 版の起動
- `run-tauri.ps1` — Tauri 版の起動
- `setup.ps1` — Python 依存のセットアップ
- `scripts/build_whisper_cpp_portable.ps1` — whisper.cpp Vulkan ビルド
- `design_handoff_realtime_whisper/` — UI デザイン仕様と移行メモ
- `config.json` — 設定保存先 / `logs/` — 実行ログ / `whisper.cpp/` — whisper.cpp 配置先 / `.state/` — Argos ローカル状態

## 既知の注意点

- `whisper.cpp` の exe とモデルの組み合わせが合わないと起動に失敗します（`whisper.cpp exe` / `whisper.cpp model` を明示指定で回避）
- 翻訳準備に失敗すると翻訳は自動 OFF になります
- 長い発話は chunk の区切りで途切れることがあります（overlap マージで軽減）
