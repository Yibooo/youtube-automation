#!/usr/bin/env python3
"""
STEP 2: TTS生成（VOICEVOX）
current_script.json の各投稿を読み上げ → output/tts/post_NNN.wav
timing_data.json に各WAVの秒数を保存
"""
import json, subprocess, time, wave, os
from pathlib import Path

import requests

ROOT_DIR     = Path(__file__).parent.parent
TTS_DIR      = ROOT_DIR / "output" / "tts"
SCRIPT_PATH  = ROOT_DIR / "output" / "current_script.json"
TIMING_PATH  = ROOT_DIR / "output" / "timing_data.json"
VOICEVOX_URL = "http://localhost:50021"

# スピーカーID: イッチ=3(ずんだもん), 名無し=2(四国めたん)
SPEAKER_ITCH = 3
SPEAKER_RES  = 2


def _ensure_voicevox():
    try:
        requests.get(f"{VOICEVOX_URL}/version", timeout=2)
        print("✅ VOICEVOX 起動済み")
        return
    except Exception:
        pass

    candidates = [
        "/Applications/VOICEVOX.app/Contents/MacOS/VOICEVOX",
        os.path.expanduser("~/Applications/VOICEVOX.app/Contents/MacOS/VOICEVOX"),
    ]
    for p in candidates:
        if os.path.exists(p):
            print("🚀 VOICEVOX を起動中...")
            subprocess.Popen([p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(30):
                time.sleep(1)
                try:
                    requests.get(f"{VOICEVOX_URL}/version", timeout=2)
                    print("✅ VOICEVOX 起動完了")
                    return
                except Exception:
                    pass
            break
    raise RuntimeError("VOICEVOX が見つかりません。手動で起動してください。")


def _synthesize(text: str, speaker: int) -> bytes:
    q = requests.post(
        f"{VOICEVOX_URL}/audio_query",
        params={"text": text, "speaker": speaker},
        timeout=30,
    ).json()
    q["speedScale"]  = 1.1   # 少し速めに読む
    q["intonationScale"] = 1.2
    wav = requests.post(
        f"{VOICEVOX_URL}/synthesis",
        params={"speaker": speaker},
        json=q,
        timeout=60,
    )
    return wav.content


def _wav_duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def generate() -> list[dict]:
    _ensure_voicevox()
    TTS_DIR.mkdir(parents=True, exist_ok=True)

    with open(SCRIPT_PATH, encoding="utf-8") as f:
        script = json.load(f)

    # 古いTTSファイルを削除
    for old in TTS_DIR.glob("post_*.wav"):
        old.unlink()

    timing = []
    posts  = script["posts"]
    print(f"🎙️  TTS生成中... ({len(posts)}投稿)")

    for post in posts:
        pid     = post["id"]
        role    = post.get("role", "名無し")
        speaker = SPEAKER_ITCH if role == "イッチ" else SPEAKER_RES
        text    = post["text"]

        wav_bytes = _synthesize(text, speaker)
        out_path  = TTS_DIR / f"post_{pid:03d}.wav"
        out_path.write_bytes(wav_bytes)

        dur = _wav_duration(out_path)
        timing.append({
            "id":       pid,
            "wav":      str(out_path),
            "duration": round(dur, 3),
            "text":     text,
            "role":     role,
        })
        print(f"   ✅ post_{pid:03d}.wav  {role}  ({dur:.1f}s)")

    with open(TIMING_PATH, "w", encoding="utf-8") as f:
        json.dump(timing, f, ensure_ascii=False, indent=2)

    total = sum(t["duration"] for t in timing)
    print(f"✅ TTS完了: {len(timing)}ファイル / 合計 {total:.0f}秒")
    return timing


if __name__ == "__main__":
    generate()
