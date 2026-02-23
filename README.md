# YouTube 自然音 自動運用システム

YouTubeの「寝落ち・作業用」自然音動画を、API費用・広告費ゼロでフルオートメーション生成・投稿するシステム。

## 特徴

- **著作権リスクゼロ** — FFmpeg lavfiフィルターのみで音声を完全生成（外部素材不使用）
- **高品質音源** — 4層ノイズミックス + 5バンドEQ + Haasステレオ + YouTube標準 -14 LUFS
- **Mission Control連携** — タスク進捗をリアルタイムでダッシュボードに同期
- **ランニングコスト0円** — 全工程で有料API課金なし（YouTube Data API v3 無料枠内）

## 対応テーマ

| ID | テーマ | 特徴 |
|---|---|---|
| `rain` | 雨音 | 4層ノイズ + 雨量の揺らぎ + 残響 |
| `forest` | 森の音 | ピンクノイズ + 風の揺らぎ + 広い空間感 |
| `fire` | 焚き火 | 炎の揺らぎ変調 + パチパチ感 |
| `ocean` | 波の音 | 周期的な波の寄せ返し + 深い低域 |
| `stream` | せせらぎ | 流れの変化 + 明るい高域 |

## セットアップ

```bash
# 1. 仮想環境を作成・有効化
python3 -m venv venv
source venv/bin/activate

# 2. 依存パッケージをインストール
pip install requests google-api-python-client google-auth-oauthlib pillow

# 3. YouTube API認証情報を配置（Google Cloud Consoleからダウンロード）
cp ~/Downloads/client_secret_*.json credentials.json

# 4. Mission Control URLを設定
# config.json の mission_control.convex_url を編集
```

## 使い方

### 全自動パイプライン（推奨）

```bash
# 雨音 30分動画を生成してYouTubeに投稿
./run_pipeline.sh rain 30

# 波の音 60分
./run_pipeline.sh ocean 60
```

### ステップ別実行（音源確認フロー）

```bash
# Step 1: 音源生成（まずここで試聴確認）
venv/bin/python scripts/1_generate_nature_sound.py rain 30
# → output/audio/ に .wav が生成される → QuickTimeで再生して確認

# Step 2: サムネイル生成
venv/bin/python scripts/2_generate_thumbnail.py rain 30

# Step 3: 動画生成（MP4）
venv/bin/python scripts/3_build_video.py rain

# Step 4: YouTube投稿（確認OKのときだけ実行）
venv/bin/python scripts/4_upload_youtube.py rain
```

## 音質設計

```
Layer1: anoisesrc brown  （低域ベース）
Layer2: anoisesrc pink   （中域・密度感）
Layer3: anoisesrc white  （高域・細かいテクスチャ）
Layer4: aevalsrc sin変調  （揺らぎ・動き）
  ↓ amix（4層ミックス）
aecho（空間残響）
  ↓
5バンドEQ（睡眠向け周波数調整）
  ↓
dynaudnorm（自然なダイナミクス）
  ↓
loudnorm -14 LUFS（YouTube標準）
  ↓
haas（ステレオ空間拡張）
```

## ファイル構成

```
youtube-automation/
├── config.json                   # チャンネル設定・テーマ定義
├── run_pipeline.sh               # 全工程一括実行
├── scripts/
│   ├── 1_generate_nature_sound.py  # 音源生成（FFmpeg lavfi）
│   ├── 2_generate_thumbnail.py     # サムネイル生成（Pillow）
│   ├── 3_build_video.py            # 動画結合（FFmpeg）
│   ├── 4_upload_youtube.py         # YouTube投稿（Data API v3）
│   └── mission_control_sync.py     # Mission Control連携（Convex）
├── output/
│   ├── audio/    # 生成した .wav ファイル
│   ├── images/   # 生成したサムネイル .png
│   └── video/    # 最終 .mp4 ファイル
└── assets/
    └── bgm/      # 将来のBGM素材置き場
```

## YouTube API クォータ

| 操作 | 消費量 |
|---|---|
| 動画アップロード | 1,600 units |
| 1日の無料上限 | 10,000 units |
| 1日の最大投稿数 | **6本** |

> 💡 音源を先に試聴確認してからアップロードすることでクォータの無駄遣いを防げます

## Mission Control 連携

[Mission Control](https://mission-control-xi-sepia.vercel.app/) と Convex API で双方向連携。
動画生成・投稿の進捗がリアルタイムでタスクボードに反映されます。

## ライセンス

生成される音声・動画は全てFFmpeg lavfiフィルターによる完全オリジナル生成のため、著作権はチャンネル運営者に帰属します。
