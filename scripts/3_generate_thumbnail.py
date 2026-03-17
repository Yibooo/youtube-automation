#!/usr/bin/env python3
"""
STEP 3: サムネイル生成（2chお金スレ スタイル）
黄オレンジ背景 + 吹き出し4つ + ちびキャラ + 金額バナー
"""
import json
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR    = Path(__file__).parent.parent
OUTPUT_DIR  = ROOT_DIR / "output" / "images"
SCRIPT_PATH = ROOT_DIR / "output" / "current_script.json"

W, H = 1920, 1080

FONT_PATHS = {
    "heavy": "/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc",
    "bold":  "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "med":   "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
}


def _load_fonts():
    try:
        return {
            "h90":  ImageFont.truetype(FONT_PATHS["heavy"], 90),
            "h72":  ImageFont.truetype(FONT_PATHS["heavy"], 72),
            "b60":  ImageFont.truetype(FONT_PATHS["bold"],  60),
            "b48":  ImageFont.truetype(FONT_PATHS["bold"],  48),
            "m36":  ImageFont.truetype(FONT_PATHS["med"],   36),
        }
    except Exception:
        default = ImageFont.load_default()
        return {k: default for k in ["h90", "h72", "b60", "b48", "m36"]}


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


def _draw_bubble(draw, fonts, text: str, cx: int, cy: int, color: tuple, max_w: int = 340):
    """吹き出し（角丸四角形）＋テキストを描画"""
    lines  = _wrap(text, fonts["b48"], max_w, draw)
    lh     = 58
    bw     = max_w + 40
    bh     = len(lines) * lh + 36
    x0     = cx - bw // 2
    y0     = cy - bh // 2

    # 影
    draw.rounded_rectangle([x0+5, y0+5, x0+bw+5, y0+bh+5], radius=18, fill=(0, 0, 0, 80))
    # 本体
    draw.rounded_rectangle([x0, y0, x0+bw, y0+bh], radius=18, fill=color, outline=(255,255,255), width=5)

    for i, line in enumerate(lines):
        bb = draw.textbbox((0, 0), line, font=fonts["b48"])
        lw = bb[2] - bb[0]
        lx = cx - lw // 2
        ly = y0 + 18 + i * lh
        # 文字影
        draw.text((lx+2, ly+2), line, font=fonts["b48"], fill=(0, 0, 0, 120))
        draw.text((lx, ly),     line, font=fonts["b48"], fill=(255, 255, 255))


def _draw_chibi(draw):
    """バンク行員風のシンプルなちびキャラ"""
    cx, cy = W // 2, H // 2 + 40
    # 胴体（スーツ）
    draw.ellipse([cx-55, cy-70, cx+55, cy+90], fill=(30, 80, 160))
    # 顔
    draw.ellipse([cx-68, cy-170, cx+68, cy-30], fill=(255, 218, 155), outline=(180, 130, 80), width=3)
    # 目
    draw.ellipse([cx-32, cy-128, cx-12, cy-108], fill=(40, 40, 40))
    draw.ellipse([cx+12, cy-128, cx+32, cy-108], fill=(40, 40, 40))
    # 眉（困り顔）
    draw.line([cx-35, cy-140, cx-12, cy-134], fill=(80, 50, 30), width=4)
    draw.line([cx+12, cy-134, cx+35, cy-140], fill=(80, 50, 30), width=4)
    # 口
    draw.arc([cx-20, cy-82, cx+20, cy-60], start=0, end=180, fill=(160, 80, 80), width=4)
    # BANKバッジ
    draw.rounded_rectangle([cx-38, cy+0, cx+38, cy+44], radius=8, fill=(220, 30, 30), outline=(255,255,255), width=2)


def generate() -> str:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(SCRIPT_PATH, encoding="utf-8") as f:
        script = json.load(f)

    img  = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img, "RGBA")
    fonts = _load_fonts()

    # ── 背景グラデーション（黄→オレンジ） ──────────────────────────
    for y in range(H):
        t = y / H
        r = 255
        g = int(215 - 130 * t)
        b = int(0   +   8 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # ── 上部バナー（赤背景 + 金額タイトル） ─────────────────────────
    amount = script.get("amount", "●●万")
    draw.rectangle([(0, 0), (W, 150)], fill=(190, 20, 20))
    banner = f"資産{amount}達成したのに…"
    bb = draw.textbbox((0, 0), banner, font=fonts["h90"])
    draw.text(((W-(bb[2]-bb[0]))//2 + 3, (150-(bb[3]-bb[1]))//2 + 3), banner, font=fonts["h90"], fill=(0,0,0,80))
    draw.text(((W-(bb[2]-bb[0]))//2,     (150-(bb[3]-bb[1]))//2),     banner, font=fonts["h90"], fill=(255, 240, 180))

    # ── ちびキャラ ───────────────────────────────────────────────
    _draw_chibi(draw)

    # ── 吹き出し4つ（四隅） ──────────────────────────────────────
    bubble_colors = [
        (220, 50,  50),   # 赤
        (40,  110, 220),  # 青
        (240, 140, 20),   # オレンジ
        (50,  160, 60),   # 緑
    ]
    bubble_centers = [
        (260,  390),       # 左上
        (W-260, 390),      # 右上
        (260,  H-220),     # 左下
        (W-260, H-220),    # 右下
    ]
    key_quotes = (script.get("key_quotes") or [])[:4]
    # 不足分を埋める
    while len(key_quotes) < 4:
        key_quotes.append("●●が変わった")

    for text, (cx, cy), color in zip(key_quotes, bubble_centers, bubble_colors):
        _draw_bubble(draw, fonts, text, cx, cy, color)

    # ── 下部チャンネル名 ─────────────────────────────────────────
    ch_text = "【2chお金スレ】"
    bb = draw.textbbox((0, 0), ch_text, font=fonts["b60"])
    cw = bb[2] - bb[0]
    draw.text(((W-cw)//2 + 2, H-86+2), ch_text, font=fonts["b60"], fill=(0, 0, 0, 120))
    draw.text(((W-cw)//2,     H-86),   ch_text, font=fonts["b60"], fill=(50, 30, 10))

    ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUTPUT_DIR / f"2ch_thumbnail_{ts}.png"
    img.convert("RGB").save(str(out), "PNG")
    print(f"✅ サムネイル完了: {out.name} ({out.stat().st_size//1024}KB)")
    return str(out)


if __name__ == "__main__":
    generate()
