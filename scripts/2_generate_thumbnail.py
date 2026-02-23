#!/usr/bin/env python3
"""
STEP 2: サムネイル生成（1920x1080 グラデーション）
Pillowで著作権フリーのサムネを生成
"""
import sys, random
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).parent.parent
OUTPUT_DIR = ROOT_DIR / "output" / "images"

THEMES = {
    "rain":   {"top":(30,50,80),  "bot":(10,20,40),  "title":(180,210,255),"sub":(120,160,220),"emoji":"🌧️","name":"雨音"},
    "forest": {"top":(20,50,30),  "bot":(5,20,10),   "title":(180,255,180),"sub":(120,200,120),"emoji":"🌲","name":"森の音"},
    "fire":   {"top":(60,20,5),   "bot":(20,5,0),    "title":(255,200,100),"sub":(255,150,50), "emoji":"🔥","name":"焚き火"},
    "ocean":  {"top":(10,40,80),  "bot":(5,15,40),   "title":(150,220,255),"sub":(100,180,230),"emoji":"🌊","name":"波の音"},
    "stream": {"top":(20,45,55),  "bot":(8,18,25),   "title":(170,240,255),"sub":(120,200,230),"emoji":"💧","name":"せせらぎ"},
}

def generate(theme_id: str, minutes: int = 30) -> str:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    t = THEMES.get(theme_id, THEMES["rain"])
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)

    # グラデーション
    for y in range(H):
        r = int(t["top"][0] + (t["bot"][0]-t["top"][0])*y/H)
        g = int(t["top"][1] + (t["bot"][1]-t["top"][1])*y/H)
        b = int(t["top"][2] + (t["bot"][2]-t["top"][2])*y/H)
        draw.line([(0,y),(W,y)], fill=(r,g,b))

    # ノイズテクスチャ
    for _ in range(4000):
        x,y = random.randint(0,W-1), random.randint(0,H-1)
        v = random.randint(0,25)
        draw.point((x,y), fill=(v,v,v+8))

    # フォント
    try:
        fL = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 110)
        fM = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 56)
        fS = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 40)
    except:
        fL = fM = fS = ImageFont.load_default()

    def draw_text_centered(text, y_center, font, color, shadow=True):
        bb = draw.textbbox((0,0), text, font=font)
        tw = bb[2]-bb[0]
        x = (W-tw)//2
        if shadow:
            draw.text((x+3, y_center+3), text, font=font, fill=(0,0,0))
        draw.text((x, y_center), text, font=font, fill=color)

    # メインタイトル
    title = f"{t['emoji']}  {t['name']}"
    bb = draw.textbbox((0,0), title, font=fL)
    th = bb[3]-bb[1]
    draw_text_centered(title, H//2 - th//2 - 90, fL, t["title"])

    # サブタイトル
    sub = f"{minutes}分間  睡眠・作業・リラックス"
    draw_text_centered(sub, H//2 + th//2 - 10, fM, t["sub"])

    # フッター
    foot = "⚡ 純粋な自然音  ·  BGMなし  ·  著作権フリー"
    draw_text_centered(foot, H-110, fS, (140,140,140), shadow=False)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUTPUT_DIR / f"{theme_id}_thumbnail_{ts}.png"
    img.save(str(out), "PNG")
    print(f"✅ サムネイル完了: {out.name} ({out.stat().st_size//1024}KB)")
    return str(out)

if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "rain"
    mins  = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    print(generate(theme, mins))
