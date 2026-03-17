#!/bin/bash
# ============================================================
# 2chお金スレ読み上げ 全自動パイプライン
# 使い方: ./run_pipeline.sh
# ============================================================
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
PY="$DIR/venv/bin/python"
S="$DIR/scripts"
LOG_DIR="$DIR/logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/pipeline_$(date +%Y%m%d_%H%M%S).log"

exec > >(tee -a "$LOG") 2>&1

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   2chお金スレ 自動パイプライン           ║"
echo "║   開始: $(date '+%Y/%m/%d %H:%M:%S')          ║"
echo "╚══════════════════════════════════════════╝"
echo ""

START=$(date +%s)

echo "📜 STEP 1/5: スクリプト選択"
"$PY" "$S/1_select_script.py"

echo ""
echo "🎙️  STEP 2/5: TTS生成 (VOICEVOX)"
"$PY" "$S/2_generate_tts.py"

echo ""
echo "🖼️  STEP 3/5: サムネイル生成"
"$PY" "$S/3_generate_thumbnail.py"

echo ""
echo "🎬 STEP 4/5: スライドショー動画生成"
"$PY" "$S/4_build_slideshow.py"

echo ""
echo "📤 STEP 5/5: YouTube投稿 (public)"
"$PY" "$S/5_upload_youtube.py"

END=$(date +%s)
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  ✅ 完了!  所要: $(( (END-START)/60 ))分$(( (END-START)%60 ))秒"
echo "╚══════════════════════════════════════════╝"
