#!/usr/bin/env python3
"""
STEP 1: スクリプト選択
script_bank/ から最も古い（または未使用の）スクリプトを選択し
output/current_script.json に保存する
"""
import json, random
from pathlib import Path
from datetime import datetime

ROOT_DIR    = Path(__file__).parent.parent
BANK_DIR    = ROOT_DIR / "script_bank"
USAGE_LOG   = BANK_DIR / "usage_log.json"
OUTPUT_PATH = ROOT_DIR / "output" / "current_script.json"


def load_usage() -> dict:
    if USAGE_LOG.exists():
        with open(USAGE_LOG, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_usage(usage: dict):
    with open(USAGE_LOG, "w", encoding="utf-8") as f:
        json.dump(usage, f, ensure_ascii=False, indent=2)


def select() -> dict:
    scripts = sorted(p for p in BANK_DIR.glob("*.json") if p.name != "usage_log.json")
    if not scripts:
        raise FileNotFoundError(f"{BANK_DIR} にスクリプトJSONがありません")

    usage = load_usage()

    # 未使用 → 最も古い使用日時の順でソートし、上位3本からランダム選択
    def last_used(p: Path) -> str:
        return usage.get(p.name, {}).get("last_used", "1970-01-01")

    scripts.sort(key=last_used)
    candidates = scripts[:min(3, len(scripts))]
    chosen = random.choice(candidates)

    with open(chosen, encoding="utf-8") as f:
        script = json.load(f)

    # 使用履歴を更新
    usage[chosen.name] = {
        "last_used": datetime.now().isoformat(),
        "use_count": usage.get(chosen.name, {}).get("use_count", 0) + 1,
    }
    save_usage(usage)

    # output/ に保存
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)

    print(f"✅ スクリプト選択: {chosen.name}")
    print(f"   タイトル: {script['title']}")
    print(f"   投稿数  : {len(script['posts'])}件")
    return script


if __name__ == "__main__":
    select()
