#!/usr/bin/env python3
"""
STEP 1: 高品質自然音生成 v2
- 複数ノイズ層のミックスでリアルな質感
- 時間変化する揺らぎ（波・炎の動き）
- Haasエフェクトでステレオ空間拡張
- YouTube標準 -14 LUFS マスタリング
- 全てFFmpeg lavfi使用：著作権フリー・外部素材ゼロ
"""
import subprocess, json, sys
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
OUTPUT_DIR = ROOT_DIR / "output" / "audio"

THEME_NAMES = {
    "rain":   "雨音",
    "forest": "森の音",
    "fire":   "焚き火",
    "ocean":  "波の音",
    "stream": "せせらぎ",
}

def build_filter(theme_id: str, duration_sec: int) -> tuple[list[str], str]:
    """
    テーマごとの高品質フィルターチェーンを構築
    returns: (inputs list, filter_complex string)
    """
    d = duration_sec

    if theme_id == "rain":
        # ============================================================
        # 雨音 v3 — 教師データ分析に基づく設計
        #
        # 参考動画(bviin_ZWz14)の周波数分析結果:
        #   100Hz以下: -60.1dB  (ほぼなし)
        #   200-400Hz: -48.8dB  (かなり弱い)
        #   400-800Hz: -43.5dB  (中程度)
        #   800-2kHz : -39.6dB  ← 最強帯域（ここが雨の「ザー」の核心）
        #   2k-6kHz  : -40.6dB  (800-2kHzとほぼ同等)
        #   6kHz以上 : -44.2dB  (少し落ちる)
        #   LRA      : 0.9dB    (ほぼ無変動・均一)
        #
        # 設計方針:
        #   1. ピンクノイズ主体（800Hz-4kHz にエネルギー集中）
        #   2. ホワイトノイズを薄く重ねて高域の「シャー」感を追加
        #   3. ブラウンノイズは極少量（低域がモコモコしないよう抑制）
        #   4. LRA≒0 → dynaudnorm無効・音量変動させない
        #   5. Haas効果でステレオ自然拡張
        # ============================================================
        inputs = [
            f"anoisesrc=a=0.45:c=pink:d={d}",   # 主軸: ピンクノイズ（1/fノイズ、自然音に最も近い）
            f"anoisesrc=a=0.15:c=white:d={d}",  # 高域補強: ホワイトは控えめに
            f"anoisesrc=a=0.02:c=brown:d={d}",  # 低域: ブラウンは極微量
        ]
        fc = (
            "[0:a][1:a][2:a]amix=inputs=3:duration=first:weights=6 2 1[mixed];"
            # 入力段で 9kHz以上をすぐに絞る
            "[mixed]lowpass=f=9000[lp0];"
            # 300Hz以下をカット（教師データは低域が圧倒的に少ない）
            "[lp0]highpass=f=300[hp];"
            # 500Hz付近を削る（こもり感除去）
            "[hp]equalizer=f=500:width_type=q:width=0.9:g=-3[eq1];"
            # 1000Hz をブースト（雨の「ザー」核心帯域）
            "[eq1]equalizer=f=1000:width_type=q:width=1.5:g=5[eq2];"
            # 3.5kHz をブースト（明瞭感）
            "[eq2]equalizer=f=3500:width_type=q:width=1.4:g=3[eq3];"
            # 6kHz以上を軽く削る（過多にならない程度）
            "[eq3]equalizer=f=6500:width_type=q:width=0.9:g=-3[eq4];"
            # LRA=1で均一（教師データLRA=0.9）
            "[eq4]loudnorm=I=-14:TP=-1.5:LRA=1[norm];"
            # 自然なステレオ拡張
            "[norm]haas=left_delay=1.5:right_delay=2.5:side_gain=1.2[out]"
        )

    elif theme_id == "forest":
        # 森の音: ピンクノイズ + 風の揺らぎ + 広い空間感
        inputs = [
            f"anoisesrc=a=0.12:c=pink:d={d}",
            f"anoisesrc=a=0.05:c=white:d={d}",
            f"aevalsrc=0.04*sin(2*PI*0.07*t)*sin(2*PI*0.05*t)+0.015*sin(2*PI*2.1*t):d={d}:s=44100:c=mono",
            f"aevalsrc=0.02*sin(2*PI*0.13*t):d={d}:s=44100:c=mono",
        ]
        fc = (
            "[0:a][1:a][2:a][3:a]amix=inputs=4:duration=first:weights=5 2 1 1[mixed];"
            "[mixed]aecho=0.4:0.35:40|120|300:0.4|0.25|0.1[echo];"
            "[echo]highpass=f=80[hp];"
            "[hp]lowpass=f=8000[lp];"
            "[lp]equalizer=f=300:width_type=q:width=0.8:g=-4[eq1];"
            "[eq1]equalizer=f=2000:width_type=q:width=1.2:g=2[eq2];"
            "[eq2]equalizer=f=6000:width_type=q:width=0.9:g=-3[eq3];"
            "[eq3]dynaudnorm=g=3:f=500[dyn];"
            "[dyn]loudnorm=I=-14:TP=-1.5:LRA=11[norm];"
            "[norm]haas=left_delay=2.05:right_delay=2.18:side_gain=1.6[out]"
        )

    elif theme_id == "fire":
        # 焚き火: ブラウン+ホワイト + 炎の揺らぎ変調 + パチパチ感
        inputs = [
            f"anoisesrc=a=0.20:c=brown:d={d}",
            f"anoisesrc=a=0.10:c=white:d={d}",
            f"aevalsrc=0.06*sin(2*PI*0.25*t)*(0.7+0.3*sin(2*PI*0.08*t)):d={d}:s=44100:c=mono",
            f"aevalsrc=0.03*sin(2*PI*3.7*t)*sin(2*PI*0.5*t):d={d}:s=44100:c=mono",  # パチパチ感
        ]
        fc = (
            "[0:a][1:a][2:a][3:a]amix=inputs=4:duration=first:weights=4 2 2 1[mixed];"
            "[mixed]aecho=0.25:0.45:35|70:0.35|0.2[echo];"
            "[echo]highpass=f=120[hp];"
            "[hp]lowpass=f=4000[lp];"
            "[lp]equalizer=f=800:width_type=q:width=1.0:g=3[eq1];"
            "[eq1]equalizer=f=3000:width_type=q:width=1.2:g=2[eq2];"
            "[eq2]equalizer=f=200:width_type=q:width=0.8:g=-2[eq3];"
            "[eq3]dynaudnorm=g=5:f=300[dyn];"
            "[dyn]loudnorm=I=-14:TP=-1.5:LRA=11[norm];"
            "[norm]haas=left_delay=1.8:right_delay=2.0:side_gain=1.2[out]"
        )

    elif theme_id == "ocean":
        # 波の音: 周期的な波の寄せ返し + 深い低域 + 広大な空間
        inputs = [
            f"anoisesrc=a=0.22:c=brown:d={d}",
            f"anoisesrc=a=0.10:c=pink:d={d}",
            # 波の寄せ返し（7〜9秒周期）
            f"aevalsrc=0.12*sin(2*PI*0.13*t)*(0.8+0.2*sin(2*PI*0.03*t)):d={d}:s=44100:c=mono",
            # 遠くからの波
            f"aevalsrc=0.05*sin(2*PI*0.07*t+1.5):d={d}:s=44100:c=mono",
        ]
        fc = (
            "[0:a][1:a][2:a][3:a]amix=inputs=4:duration=first:weights=3 2 3 1[mixed];"
            "[mixed]aecho=0.8:0.4:80|200|450:0.5|0.35|0.15[echo];"
            "[echo]highpass=f=30[hp];"
            "[hp]lowpass=f=5000[lp];"
            "[lp]equalizer=f=80:width_type=q:width=0.6:g=4[eq1];"
            "[eq1]equalizer=f=250:width_type=q:width=0.9:g=-3[eq2];"
            "[eq2]equalizer=f=1200:width_type=q:width=1.0:g=-2[eq3];"
            "[eq3]equalizer=f=4000:width_type=q:width=1.1:g=-4[eq4];"
            "[eq4]dynaudnorm=g=5:f=500[dyn];"
            "[dyn]loudnorm=I=-14:TP=-1.5:LRA=11[norm];"
            "[norm]haas=left_delay=2.05:right_delay=2.20:side_gain=1.8[out]"
        )

    elif theme_id == "stream":
        # せせらぎ: 白+ピンク + 流れの変化 + 明るい高域
        inputs = [
            f"anoisesrc=a=0.10:c=white:d={d}",
            f"anoisesrc=a=0.08:c=pink:d={d}",
            f"aevalsrc=0.05*sin(2*PI*0.18*t)*(1+0.4*sin(2*PI*0.06*t)):d={d}:s=44100:c=mono",
            f"aevalsrc=0.02*sin(2*PI*4.5*t)*sin(2*PI*0.3*t):d={d}:s=44100:c=mono",
        ]
        fc = (
            "[0:a][1:a][2:a][3:a]amix=inputs=4:duration=first:weights=3 2 2 1[mixed];"
            "[mixed]aecho=0.5:0.3:20|60:0.35|0.2[echo];"
            "[echo]highpass=f=150[hp];"
            "[hp]lowpass=f=9000[lp];"
            "[lp]equalizer=f=500:width_type=q:width=0.9:g=-2[eq1];"
            "[eq1]equalizer=f=1500:width_type=q:width=1.0:g=2[eq2];"
            "[eq2]equalizer=f=5000:width_type=q:width=1.1:g=1[eq3];"
            "[eq3]dynaudnorm=g=3:f=400[dyn];"
            "[dyn]loudnorm=I=-14:TP=-1.5:LRA=11[norm];"
            "[norm]haas=left_delay=1.9:right_delay=2.1:side_gain=1.5[out]"
        )

    else:
        raise ValueError(f"未知のテーマ: {theme_id}")

    return inputs, fc


def generate(theme_id: str, duration_min: int = 30) -> str:
    if theme_id not in THEME_NAMES:
        print(f"❌ 無効なテーマ: {theme_id}  有効: {list(THEME_NAMES.keys())}")
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUTPUT_DIR / f"{theme_id}_{duration_min}min_{ts}.wav"
    dur = duration_min * 60

    print(f"🎵 [{THEME_NAMES[theme_id]}] {duration_min}分 高品質生成中...")
    print(f"   4層ノイズミックス + EQ + Haasステレオ + -14LUFS")

    inputs, fc = build_filter(theme_id, dur)

    # ffmpegコマンド構築（複数入力）
    cmd = ["ffmpeg"]
    for inp in inputs:
        cmd += ["-f", "lavfi", "-i", inp]
    cmd += [
        "-filter_complex", fc,
        "-map", "[out]",
        "-t", str(dur),
        "-ar", "44100",
        "-ac", "2",
        str(out),
        "-y", "-v", "quiet", "-stats"
    ]

    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"❌ FFmpegエラー:\n{r.stderr}")
        sys.exit(1)

    size_mb = out.stat().st_size / 1024 / 1024
    print(f"✅ 完了: {out.name} ({size_mb:.1f}MB)")
    return str(out)


if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "rain"
    mins  = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    print(generate(theme, mins))
