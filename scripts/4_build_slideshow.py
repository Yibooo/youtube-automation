#!/usr/bin/env python3
"""
STEP 4: スライドショー動画生成
各投稿テキスト + TTS音声 → スライドPNG → 短尺クリップ → 連結 → 最終MP4
"""
import json, subprocess, os
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR    = Path(__file__).parent.parent
SLIDES_DIR  = ROOT_DIR / "output" / "slides"
VIDEO_DIR   = ROOT_DIR / "output" / "video"
SCRIPT_PATH = ROOT_DIR / "output" / "current_script.json"
TIMING_PATH = ROOT_DIR / "output" / "timing_data.json"

W, H = 1920, 1080

FONT_PATHS = {
    "heavy": "/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc",
    "bold":  "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "med":   "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
}


def _load_fonts():
    try:
        return {
            "h80": ImageFont.truetype(FONT_PATHS["heavy"], 80),
            "b68": ImageFont.truetype(FONT_PATHS["bold"],  68),
            "b52": ImageFont.truetype(FONT_PATHS["bold"],  52),
            "m40": ImageFont.truetype(FONT_PATHS["med"],   40),
            "m32": ImageFont.truetype(FONT_PATHS["med"],   32),
        }
    except Exception:
        default = ImageFont.load_default()
        return {k: default for k in ["h80", "b68", "b52", "m40", "m32"]}


def _wrap(text: str, font, max_w: int, draw: ImageDraw.ImageDraw) -> list[str]:
    lines, cur = [], ""
    for ch in text:
        test = cur + ch
        if draw.textbbox((0, 0), test, font=font)[2] > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines or [text]


def _draw_bg(draw: ImageDraw.ImageDraw):
    """黄→オレンジのグラデーション背景"""
    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=(255, int(210 - 120*t), int(5*t)))


def draw_title_slide(script: dict, fonts) -> str:
    """オープニングスライド（タイトルカード）"""
    img  = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    _draw_bg(draw)

    # 赤バナー
    draw.rectangle([(0, 0), (W, 130)], fill=(180, 20, 20))
    ch_text = "2chお金スレ"
    bb = draw.textbbox((0, 0), ch_text, font=fonts["h80"])
    draw.text(((W-(bb[2]-bb[0]))//2, (130-(bb[3]-bb[1]))//2), ch_text, font=fonts["h80"], fill=(255, 240, 180))

    # タイトル（折り返し）
    title = script["title"].replace("【2chお金スレ】", "").strip()
    lines = _wrap(title, fonts["b68"], W - 160, draw)
    total_h = len(lines) * 90
    start_y = (H - total_h) // 2 + 20
    for i, line in enumerate(lines):
        bb = draw.textbbox((0, 0), line, font=fonts["b68"])
        lx = (W - (bb[2]-bb[0])) // 2
        draw.text((lx+3, start_y + i*90 + 3), line, font=fonts["b68"], fill=(0, 0, 0, 100))
        draw.text((lx,   start_y + i*90),     line, font=fonts["b68"], fill=(20, 10, 0))

    # 下部タグ
    tag = "▼ スレの内容はこちら ▼"
    bb  = draw.textbbox((0, 0), tag, font=fonts["m40"])
    draw.text(((W-(bb[2]-bb[0]))//2, H-90), tag, font=fonts["m40"], fill=(100, 50, 0))

    out = SLIDES_DIR / "slide_000_title.png"
    img.save(str(out))
    return str(out)


def draw_post_slide(post: dict, script: dict, slide_num: int, total: int, fonts) -> str:
    """投稿スライド（1投稿 = 1スライド）"""
    img  = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img, "RGBA")
    _draw_bg(draw)

    # 上部タイトルバー
    draw.rectangle([(0, 0), (W, 90)], fill=(170, 15, 15))
    short = (script["title"][:38] + "…") if len(script["title"]) > 38 else script["title"]
    bb = draw.textbbox((0, 0), short, font=fonts["m32"])
    draw.text(((W-(bb[2]-bb[0]))//2, (90-(bb[3]-bb[1]))//2), short, font=fonts["m32"], fill=(255, 220, 180))

    # 投稿番号 + 役割
    role     = post.get("role", "名無し")
    num_text = f">>{post['id']}"
    num_col  = (210, 40, 40) if role == "イッチ" else (80, 80, 150)
    draw.text((90, 110), num_text, font=fonts["b52"], fill=num_col)
    bb = draw.textbbox((0, 0), num_text, font=fonts["b52"])
    role_label = f"【{role}】"
    draw.text((90 + (bb[2]-bb[0]) + 16, 118), role_label, font=fonts["m40"], fill=(80, 60, 30))

    # 本文テキストボックス（白い角丸矩形）
    bm   = 80                           # box margin
    bt   = 180                          # box top
    bb_b = H - 100                      # box bottom
    draw.rounded_rectangle([bm, bt, W-bm, bb_b], radius=32, fill=(255, 255, 255, 230))

    # 本文（折り返し）
    text    = post["text"]
    max_tw  = W - bm*2 - 80
    lines   = _wrap(text, fonts["b68"], max_tw, draw)
    line_h  = 88
    total_h = len(lines) * line_h
    start_y = bt + ((bb_b - bt) - total_h) // 2

    for i, line in enumerate(lines):
        bb2 = draw.textbbox((0, 0), line, font=fonts["b68"])
        lx  = (W - (bb2[2]-bb2[0])) // 2
        ly  = start_y + i * line_h
        draw.text((lx+2, ly+2), line, font=fonts["b68"], fill=(180, 180, 180, 180))
        draw.text((lx,   ly),   line, font=fonts["b68"], fill=(18, 18, 18))

    # 進行バー
    bar_h = H - 48
    draw.rectangle([(0, bar_h), (W, H)], fill=(160, 90, 10))
    bar_w = int(W * slide_num / total)
    draw.rectangle([(0, bar_h), (bar_w, H)], fill=(255, 240, 60))

    out = SLIDES_DIR / f"slide_{post['id']:03d}.png"
    img.convert("RGB").save(str(out))
    return str(out)


def draw_end_slide(script: dict, fonts) -> str:
    """エンディングスライド"""
    img  = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    _draw_bg(draw)

    draw.rectangle([(0, 0), (W, 130)], fill=(180, 20, 20))
    ch = "2chお金スレ"
    bb = draw.textbbox((0, 0), ch, font=fonts["h80"])
    draw.text(((W-(bb[2]-bb[0]))//2, (130-(bb[3]-bb[1]))//2), ch, font=fonts["h80"], fill=(255, 240, 180))

    msgs = ["チャンネル登録よろしくお願いします！", "高評価ボタンも押してくれると励みになります", "次の動画もお楽しみに 🙏"]
    for i, msg in enumerate(msgs):
        bb = draw.textbbox((0, 0), msg, font=fonts["b52"])
        lx = (W-(bb[2]-bb[0])) // 2
        draw.text((lx, 380 + i*110), msg, font=fonts["b52"], fill=(20, 10, 0))

    out = SLIDES_DIR / "slide_999_end.png"
    img.save(str(out))
    return str(out)


def _img_audio_to_clip(img_path: str, wav_path: str, clip_path: str, duration: float):
    """静止画 + 音声 → MP4クリップ"""
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", img_path,
        "-i",  wav_path,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-vf",  "scale=1920:1080:flags=lanczos",
        "-r",   "25",
        "-crf", "23", "-preset", "fast",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        clip_path, "-v", "quiet",
    ]
    subprocess.run(cmd, check=True)


def _img_only_clip(img_path: str, clip_path: str, duration: float):
    """静止画のみ（無音）→ MP4クリップ"""
    silent = str(Path(clip_path).with_suffix(".silent.wav"))
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"anullsrc=r=44100:cl=stereo:d={duration}",
        silent, "-v", "quiet"
    ], check=True)
    _img_audio_to_clip(img_path, silent, clip_path, duration)
    os.remove(silent)


def build() -> str:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)

    # 古いスライド・クリップを削除
    for old in SLIDES_DIR.glob("*.png"):
        old.unlink()
    for old in SLIDES_DIR.glob("*.mp4"):
        old.unlink()

    with open(SCRIPT_PATH, encoding="utf-8") as f:
        script = json.load(f)
    with open(TIMING_PATH, encoding="utf-8") as f:
        timing = json.load(f)

    fonts = _load_fonts()
    total = len(timing) + 2   # タイトル + 本文 + エンド
    clips = []

    print(f"🎬 スライドショー生成中... ({len(timing)}投稿)")

    # ── タイトルスライド（4秒） ────────────────────────────
    title_img  = draw_title_slide(script, fonts)
    title_clip = str(SLIDES_DIR / "clip_000_title.mp4")
    _img_only_clip(title_img, title_clip, 4.0)
    clips.append(title_clip)
    print("   ✅ タイトルスライド")

    # ── 本文スライド ──────────────────────────────────────
    for i, t in enumerate(timing):
        post = next(p for p in script["posts"] if p["id"] == t["id"])
        slide_img  = draw_post_slide(post, script, i+1, total, fonts)
        clip_path  = str(SLIDES_DIR / f"clip_{t['id']:03d}.mp4")
        _img_audio_to_clip(slide_img, t["wav"], clip_path, t["duration"])
        clips.append(clip_path)
        print(f"   ✅ clip_{t['id']:03d}.mp4  ({t['duration']:.1f}s)")

    # ── エンディングスライド（4秒） ───────────────────────
    end_img  = draw_end_slide(script, fonts)
    end_clip = str(SLIDES_DIR / "clip_999_end.mp4")
    _img_only_clip(end_img, end_clip, 4.0)
    clips.append(end_clip)
    print("   ✅ エンディングスライド")

    # ── 全クリップを連結 ──────────────────────────────────
    concat_file = SLIDES_DIR / "concat.txt"
    with open(concat_file, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")

    ts    = datetime.now().strftime("%Y%m%d_%H%M%S")
    final = VIDEO_DIR / f"2ch_money_{ts}.mp4"
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(final), "-v", "quiet", "-stats"
    ], check=True)

    size_mb = final.stat().st_size // 1024 // 1024
    print(f"✅ 動画完了: {final.name} ({size_mb}MB)")
    return str(final)


if __name__ == "__main__":
    build()
