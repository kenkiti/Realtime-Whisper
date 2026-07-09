# Realtime Whisper

Windows 10/11 向けの、Python + Tkinter で動く軽量なローカル音声認識アプリです。

PC の再生音を WASAPI loopback で拾い、英語をリアルタイムに文字起こしします。必要なら日本語翻訳（Argos Translate）とオーバーレイ字幕も表示できます。

このリポジトリの方針は、**AMD GPU を含むローカル環境で、できるだけ外部サービスに頼らず動くこと**です。

## 特徴

- Tkinter の GUI で完結（バックグラウンド常駐や別コンソールを極力出さない）
- PC 再生音を WASAPI loopback で取得し、リアルタイム英語文字起こし
- バックエンドは `whisper.cpp` / `faster-whisper` を切り替え可能
- AMD GPU 向けに Vulkan ビルドの `whisper-cli.exe` を利用（`whisper-cli.exe` の黒いコンソールは非表示で実行）
- 日本語翻訳（`Argos Translate`、`en → ja`）。初期 OFF で、必要なときだけ有効化
- トップレベルの字幕オーバーレイ
- 設定保存（`config.json`）とログ保存（`logs/app.log`）

## 前提と方針

- **CUDA 前提のアプリではありません。**
- AMD GPU を使う場合は `whisper.cpp` の **Vulkan ビルド**の exe を使います（CPU 版 exe だけを前提にしません）。
- Portable 方式を優先し、system-wide の MinGW を前提にしない構成を目指しています。
- まずは安定動作を優先し、精度改善はそのあとで詰める方針です。

## セットアップ

### 1. Python 環境

PowerShell で次を実行します。

```powershell
.\setup.ps1
```

このスクリプトは以下を行います。

- Python 仮想環境 `.venv` の作成と有効化
- `pip` の更新
- `requirements.txt` のインストール

### 2. whisper.cpp（Vulkan / portable）

AMD GPU を使う場合は、portable な `whisper.cpp` Vulkan ビルドを使います。

想定する配置:

- `.\whisper.cpp\vulkan\bin\whisper-cli.exe`
- `.\whisper.cpp\models\ggml-*.bin`

`whisper-cli.exe` の近くに必要 DLL を置く想定です:

- `libc++.dll`
- `libunwind.dll`
- `libomp.dll`

ビルドは次で行います（system-wide の MinGW を汚さない運用を狙っています）。

```powershell
.\scripts\build_whisper_cpp_portable.ps1
```

## 起動

```powershell
.\run.ps1
```

起動後は Tkinter の画面が表示され、GUI からそのまま操作します。

ホットキー: `Ctrl+Enter` で開始、`Esc` で停止。

## 画面の項目

| 項目 | 説明 |
| --- | --- |
| `Whisper backend` | `whisper.cpp` または `faster-whisper` |
| `Input device` | WASAPI loopback の入力デバイス |
| `Whisper model` | `tiny.en` / `base.en` / `small.en` / `medium.en` など |
| `whisper.cpp exe` | `whisper-cli.exe` の場所（空欄で自動検出） |
| `whisper.cpp model` | `ggml-*.bin` のモデルファイル（空欄で model 名から自動） |
| `Device mode` | `auto` / `cuda` / `cpu` |
| `Compute type` | `auto` / `float16` / `int8_float16` / `int8` |
| `Chunk seconds` | 音声を切る長さ |
| `Overlap seconds` | 前の区間と重ねる秒数 |
| `Translation ON` | 日本語翻訳の ON/OFF |
| `Prepare Whisper` | Whisper モデルの準備 |
| `Prepare Argos en→ja` | 翻訳モデルの準備 |
| `Start` / `Stop` | 文字起こしの開始 / 停止 |

## 推奨設定

### AMD GPU を使う場合

- `Whisper backend`: `whisper.cpp`
- `whisper.cpp exe`: Vulkan ビルドの `whisper-cli.exe`
- `whisper.cpp model`: `ggml-medium.en.bin` など
- `Chunk seconds`: `4.0`
- `Overlap seconds`: `1.5`

### 精度を上げたい場合

- `small.en` より `medium.en` のほうが良いことが多い（ただし重くなる）
- 英語欄が崩れる場合は、まず翻訳を OFF にして確認する

## 翻訳機能について

翻訳は**実装済み**ですが、常時オン前提ではありません。利用には次の条件があります。

- 画面の `Translation ON` を有効にする
- 初回は `Prepare Argos en→ja` でモデル準備（オンラインでのダウンロード）が走る
- `argostranslate` と英日パッケージが必要
- 準備に失敗した場合、翻訳は自動で OFF になる

`translation_enabled` が ON のまま起動した場合は、Argos モデルを起動時にバックグラウンドで事前準備するため、最初の 1 行で待たされにくくなっています。

## 処理の流れ

1. WASAPI loopback で音声を取得する
2. 音声を 16kHz mono に整形する
3. `whisper.cpp`（または `faster-whisper`）に投げる
4. 結果をクリーニング・重複抑制し、英語欄とログ欄に反映する
5. 翻訳 ON の場合は Argos で日本語化する

## ファイル構成

- `app.py` — 起動用エントリポイント（`realtime_whisper.ui.main` を呼ぶだけ）。`run.ps1` / `launch_gui.bat` がこれを起動する
- `realtime_whisper/` — アプリ本体を役割ごとに分割したパッケージ
  - `config.py` — パス・選択肢・`AppConfig`（設定の読み書き）
  - `textproc.py` — 文字起こしのクリーニング／マージ（純粋関数・単体テスト済み）
  - `audio.py` — WASAPI loopback 取得・リサンプリング・デバイス列挙
  - `backends.py` — `whisper.cpp` CLI ラッパと `faster-whisper` のロード
  - `translate.py` — Argos en→ja ラッパ（`ArgosTranslator`）
  - `overlay.py` — 字幕オーバーレイウィンドウ
  - `ui.py` — Tkinter アプリ本体（`RealtimeWhisperApp`）
- `run.ps1` / `launch_gui.bat` — 起動用
- `setup.ps1` — Python 依存のセットアップ用
- `scripts/build_whisper_cpp_portable.ps1` — portable な whisper.cpp Vulkan ビルド
- `config.json` — 実行時の設定保存先（無ければデフォルト値で起動）
- `logs/app.log` — 実行ログ
- `whisper.cpp/` — `whisper.cpp` の配置先
- `.state/` — Argos のローカル状態保存先

## 設定ファイル（config.json）

次の内容が保存されます。無ければデフォルト値で起動します。

`selected_device_index` / `whisper_backend` / `model_name` /
`whisper_cpp_executable` / `whisper_cpp_model_path` /
`device_mode` / `compute_type` / `chunk_seconds` / `overlap_seconds` /
`translation_enabled` / `overlay_enabled` / `overlay_position` / `overlay_size`

## ログ

- `logs/app.log` に保存し、GUI の `Log` 欄にも出力
- 起動時に Python バージョン・OS・モデル設定・デバイス選択を記録
- `whisper.cpp` の実行コマンドもログに残す

## 最近の改善

- **長い発話が chunk の切れ目で途切れる問題** … 連続する文字起こし結果を、重なり（overlap）トークンで自動的に繋ぎ直す（`integrate_transcript` / `_merge_on_overlap`）
- **括弧付き hallucination が文脈を崩す問題** … 末尾だけでなく行中の `[...]` `(...)` `*...*` ♪ などの非発話マーカーを全除去。`[BLANK_AUDIO]` `[Music]` `(applause)` などにも対応（`clean_transcript_text`）
- **翻訳の初回準備** … `translation_enabled` が ON なら起動時にバックグラウンドで事前準備
- **リファクタリング** … 単一ファイルの `app.py` を `realtime_whisper/` パッケージへ分割

## 既知の注意点

- chunk 繋ぎ直しは純粋関数レベルの単体テストは通過済み。実音声での最終確認は残っている
- 長い発話は chunk の区切りで切れることがある
- `whisper.cpp` のモデルと exe の組み合わせが合わないと起動に失敗する
- `whisper-cli.exe` が見つからないときは `whisper.cpp exe` を明示指定する
- `ggml-*.bin` が見つからないときは `whisper.cpp model` を明示指定する
- 翻訳準備に失敗すると翻訳は自動 OFF になる

## 開発メモ

whisper.cpp の実行確認:

```powershell
.\whisper.cpp\vulkan\bin\whisper-cli.exe --help
```

文法チェック:

```powershell
.\.venv\Scripts\python.exe -m py_compile app.py realtime_whisper\*.py
```
