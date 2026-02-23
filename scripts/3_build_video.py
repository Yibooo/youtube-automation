#!/usr/bin/env python3
"""
STEP 3: 動画生成
静止画 + 音声 → YouTube用MP4 (1920x1080, H.264, AAC)
"""
import subprocess, sys, os
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).parent.parent
OUTPUT_DIR = ROOT_DIR / "output" / "video"

def latest(directory: Path, ext: str) -> str:
    files = list(directory.glob(f"*{ext}"))
    if not files:
        raise FileNotFoundError(f"{directory} に {ext} ファイルなし")
    return str(sorted(files, key=os.path.getmtime)[-1])

def build(image_path: str, audio_path: str, theme_id: str, minutes: int = 30) -> str:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUTPUT_DIR / f"{theme_id}_{minutes}min_{ts}.mp4"
    print(f"🎬 動画生成中... ({minutes}分, 1920x1080)")
    cmd = [
        "ffmpeg",
        "-loop","1","-i",image_path,
        "-i",audio_path,
        "-c:v","libx264","-pix_fmt","yuv420p",
        "-vf","scale=1920:1080:flags=lanczos",
        "-r","1","-crf","28","-preset","medium",
        "-c:a","aac","-b:a","192k",
        "-shortest","-movflags","+faststart",
        str(out),"-y","-v","quiet","-stats"
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"❌ FFmpegエラー: {r.stderr}"); sys.exit(1)
    print(f"✅ 動画完了: {out.name} ({out.stat().st_size//1024//1024}MB)")
    return str(out)

if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "rain"
    if len(sys.argv) >= 4:
        img, aud = sys.argv[2], sys.argv[3]
    else:
        print("🔍 最新ファイルを自動検出...")
        img = latest(ROOT_DIR/"output"/"images", ".png")
        aud = latest(ROOT_DIR/"output"/"audio",  ".wav")
        print(f"   画像: {Path(img).name}\n   音声: {Path(aud).name}")
    mins = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    print(build(img, aud, theme, mins))
