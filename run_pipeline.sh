#!/bin/bash
# ============================================================
# YouTube 自然音動画 全自動パイプライン
# 使い方: ./run_pipeline.sh <theme_id> [minutes]
# 例:     ./run_pipeline.sh rain 30
# テーマ: rain / forest / fire / ocean / stream
# ============================================================
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
PY="$DIR/venv/bin/python"
S="$DIR/scripts"
LOG_DIR="$DIR/logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/pipeline_$(date +%Y%m%d_%H%M%S).log"

THEME="${1:-rain}"
MINS="${2:-30}"

exec > >(tee -a "$LOG") 2>&1

echo ""
echo "╔══════════════════════════════════════╗"
echo "║  YouTube 自然音 自動パイプライン     ║"
echo "╠══════════════════════════════════════╣"
echo "║  テーマ : $THEME"
echo "║  尺     : ${MINS}分"
echo "║  開始   : $(date '+%Y/%m/%d %H:%M:%S')"
echo "╚══════════════════════════════════════╝"
echo ""

START=$(date +%s)

echo "🎵 STEP 1/4: 自然音生成"
"$PY" "$S/1_generate_nature_sound.py" "$THEME" "$MINS"

echo ""
echo "🖼️  STEP 2/4: サムネイル生成"
"$PY" "$S/2_generate_thumbnail.py" "$THEME" "$MINS"

echo ""
echo "🎬 STEP 3/4: 動画生成"
"$PY" "$S/3_build_video.py" "$THEME"

echo ""
echo "📤 STEP 4/4: YouTube投稿"
"$PY" "$S/4_upload_youtube.py" "$THEME" "" "$MINS"

END=$(date +%s)
echo ""
echo "╔══════════════════════════════════════╗"
echo "║  ✅ 完了!  所要: $(( (END-START)/60 ))分$(( (END-START)%60 ))秒"
echo "╚══════════════════════════════════════╝"
