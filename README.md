# Realtime Whisper

**英語圏の Twitch 配信を、リアルタイムに字幕化して見るための Windows アプリです。**
配信の音声を WASAPI loopback で拾い、英語に文字起こしして日本語訳を添え、配信画面の上に字幕として重ねます。Twitch 向けに作っていますが、入力は PC の再生音そのものなので、YouTube や動画・会議など「スピーカーから出ている英語音声」なら何にでも使えます。

すべて**あなたの PC の中だけで動きます**。文字起こしは `whisper.cpp`、翻訳は `Argos Translate`。音声もテキストも外部に送信しません（翻訳モデルの初回ダウンロードだけオンライン）。**AMD GPU でも動くこと**を前提に、CUDA ではなく Vulkan ビルドを使っています。

![Realtime Whisper](Screenshot.png)

---

## できること

- **英語のリアルタイム文字起こし** — マイクではなく、PC の再生音（loopback）が入力。配信を流すだけで字幕になります
- **日本語への自動翻訳** — Argos Translate（en→ja）をローカル実行、オフライン
- **常時最前面のオーバーレイ字幕** — フルスクリーン配信の上に重ねられます
- **履歴が残る** — 画面には最新 50 行、あふれた分は `logs/transcript-YYYY-MM-DD.log` へ
- **UI が 2 種類** — モダンな Tauri 版と、軽量な Tkinter 版

## 必要なもの

| | 用途 |
| --- | --- |
| Windows 10 / 11 | WASAPI loopback を使うため |
| Python 3 | バックエンド（音声・whisper・翻訳） |
| `whisper.cpp` の Vulkan ビルド + `ggml-*.bin` モデル | 文字起こし本体。AMD GPU で動かすために Vulkan を使います |
| Rust (MSVC) / Node.js / WebView2 | **Tauri 版 UI を使う場合のみ**。Tkinter 版だけなら不要 |

> GPU は必須ではありません（CPU でも動きます）が、実用的な速度には GPU 推奨です。

## セットアップ

### 1. Python 環境をつくる

```powershell
.\setup.ps1
```

`.venv` を作成し、`requirements.txt`（pyaudiowpatch / faster-whisper / numpy / argostranslate）を入れます。

### 2. whisper.cpp を用意する

次の 2 つを配置してください。**これがないと文字起こしは動きません。**

```
.\whisper.cpp\vulkan\bin\whisper-cli.exe   ← 実行ファイル（同じ場所に libc++.dll / libunwind.dll / libomp.dll）
.\whisper.cpp\models\ggml-medium.en.bin    ← モデル（tiny.en 〜 medium.en など好きなもの）
```

- **実行ファイル**: [whisper.cpp](https://github.com/ggml-org/whisper.cpp) の Vulkan ビルドを使います。自前でビルドする場合は `.\scripts\build_whisper_cpp_portable.ps1` があります（システムを汚さないよう、`tools\` 配下に置いた portable な CMake / Ninja / LLVM-MinGW / Vulkan SDK を使う前提のスクリプトです）。
- **モデル**: [Hugging Face の ggml モデル](https://huggingface.co/ggerganov/whisper.cpp) から `ggml-*.bin` を取得します。まずは `small.en`、精度が欲しければ `medium.en` あたりが目安です。

### 3. Rust / Node（Tauri 版 UI を使う場合のみ）

`rustup`（MSVC toolchain）と Node.js を入れておきます。npm や cargo の依存取得は起動スクリプトが自動で行います。

## 起動する

### Modern UI（Rust + Tauri）— 推奨

```powershell
.\run-tauri.ps1
```

初回だけリリースビルドが走ります（数分）。以降は即起動。メインウィンドウとオーバーレイが開き、Python バックエンドは自動で立ち上がります。

- ホットキー: `Ctrl+Enter` で開始 / `Esc` で停止
- メインウィンドウを閉じると、オーバーレイもバックエンドもまとめて終了します

### Classic UI（Python + Tkinter）

```powershell
.\run.ps1
```

依存が Python だけで済む軽量版です（`launch_gui.bat` でも起動できます）。

## 使い方

1. アプリを起動し、**詳細設定**で入力デバイス（配信の音が出ているスピーカーの loopback）と、whisper.cpp の exe・モデルのパスを指定します
2. 配信を再生した状態で **Start** を押すと文字起こしが始まります
3. 必要に応じて**翻訳 ON**（日本語訳を併記）と**オーバーレイ字幕 ON**（最前面の字幕窓）を切り替えます

| 画面の項目 | 説明 |
| --- | --- |
| Start / Stop | 文字起こしの開始 / 停止 |
| 翻訳 ON/OFF | 日本語訳（Argos en→ja）の切替 |
| オーバーレイ字幕 ON/OFF | 最前面の字幕ウィンドウの表示 / 非表示 |
| 詳細設定 | 入力デバイス / モデル / whisper.cpp の exe・モデルパス / chunk・overlap 秒 |

設定は `config.json` に保存されます（初期値は `config.example.json` 参照）。

## しくみ

```
配信の音（PC の再生音）──WASAPI loopback──▶ 16kHz mono に整形
   ──▶ whisper.cpp（または faster-whisper）で英語文字起こし
   ──▶ クリーニング・重複抑制・overlap マージ
   ──▶ 翻訳 ON なら Argos で日本語化 ──▶ 画面／オーバーレイ／ログ
```

音声は `chunk_seconds`（既定 4 秒）ごとに切って処理し、`overlap_seconds`（既定 1.5 秒）だけ重ねて繋ぐことで、切れ目で発話が途切れにくくしています。

Tauri 版は、この Python パイプラインを**サイドカー**として起動し、JSON Lines（stdin/stdout）でやり取りします。UI が変わってもバックエンドは共通です。

```
Tauri app (Rust + WebView2)  ──JSON Lines──▶  realtime_whisper.bridge (Python)
   メインウィンドウ / オーバーレイ                音声・whisper.cpp・Argos・整形
```

詳細は [`app-tauri/README.md`](app-tauri/README.md) と [`design_handoff_realtime_whisper/MIGRATION_PLAN.md`](design_handoff_realtime_whisper/MIGRATION_PLAN.md) にあります。

## ファイル構成

```
realtime_whisper/       共通バックエンド
  config.py             設定・パス
  audio.py              WASAPI loopback キャプチャ
  backends.py           whisper.cpp / faster-whisper
  translate.py          Argos Translate (en→ja)
  textproc.py           クリーニング・overlap マージ
  bridge.py             Tauri 版向けヘッドレス JSON-Lines ブリッジ
  ui.py / overlay.py    Tkinter 版 UI
app-tauri/              Modern UI（Rust + Tauri）
scripts/                whisper.cpp の portable Vulkan ビルド
design_handoff_realtime_whisper/   UI デザイン仕様・移行メモ
app.py, run.ps1, launch_gui.bat    Tkinter 版の起動
run-tauri.ps1                      Tauri 版の起動
setup.ps1                          Python 依存のセットアップ
```

実行時に作られるもの: `config.json`（設定）/ `logs/`（アプリログ・字幕ログ）/ `whisper.cpp/`（exe・モデル置き場）/ `.state/argos/`（翻訳モデル）

## うまく動かないとき

| 症状 | 対処 |
| --- | --- |
| 起動直後に文字起こしが失敗する | whisper.cpp の exe とモデルの組み合わせが合っていない可能性。詳細設定で `whisper.cpp exe` / `whisper.cpp model` を明示指定してください |
| 何も聞き取ってくれない | 入力デバイスが、配信の音が出ているスピーカーの **loopback** になっているか確認 |
| 翻訳が勝手に OFF になる | 翻訳モデルの準備に失敗しています。初回はモデル DL のためオンラインが必要です |
| 長い発話が途中で切れる | `overlap_seconds` を長めにすると軽減します |

## ライセンス

このリポジトリのコードは [MIT License](LICENSE) です。

本体とは別に、[whisper.cpp](https://github.com/ggml-org/whisper.cpp)、[Argos Translate](https://github.com/argosopentech/argos-translate)、[faster-whisper](https://github.com/SYSTRAN/faster-whisper)、[Tauri](https://tauri.app/) をそれぞれのライセンスのもとで利用しています。
