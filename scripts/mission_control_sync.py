#!/usr/bin/env python3
"""
Mission Control 同期
Convex API でタスク管理・Memories記録
"""
import json, requests, sys
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).parent.parent
CONVEX_URL = "https://proper-meerkat-253.convex.cloud"

def _mutation(path: str, args: dict):
    try:
        r = requests.post(f"{CONVEX_URL}/api/mutation",
                          json={"path": path, "args": args},
                          headers={"Content-Type":"application/json"}, timeout=10)
        data = r.json()
        if data.get("status") == "success":
            return data.get("value")
        print(f"⚠️  Convexエラー: {data.get('errorMessage','')}")
    except Exception as e:
        print(f"⚠️  接続エラー: {e}")
    return None

def create_task(title: str, description: str = "", status: str = "in_progress") -> str | None:
    task_id = _mutation("tasks:create", {
        "title": title, "description": description,
        "status": status, "priority": "medium", "assignee": "ai"
    })
    if task_id:
        print(f"✅ タスク作成: {title}")
    return task_id

def update_task(task_id: str, status: str) -> bool:
    labels = {"todo":"⬜ Todo","in_progress":"🔄 進行中","done":"✅ 完了"}
    result = _mutation("tasks:updateStatus", {"id": task_id, "status": status})
    if result is not None:
        print(f"✅ タスク更新: {labels.get(status, status)}")
        return True
    return False

def add_memory(title: str, content: str, tags: list = None) -> bool:
    result = _mutation("memories:create", {
        "title": title, "content": content,
        "tags": tags or ["youtube","nature-sound"]
    })
    if result:
        print(f"🧠 Memory保存: {title}")
        return True
    return False

def log_video_complete(theme_id: str, url: str, minutes: int):
    ts = datetime.now().strftime("%Y/%m/%d %H:%M")
    add_memory(
        title=f"[{ts}] {theme_id} {minutes}分 投稿完了",
        content=f"投稿日時: {ts}\nテーマ: {theme_id}\n尺: {minutes}分\nURL: {url}",
        tags=["youtube","nature-sound", theme_id,"completed"]
    )

class Pipeline:
    """パイプライン進捗をMission Controlと同期"""
    def __init__(self, theme_id: str, minutes: int):
        self.theme_id = theme_id
        self.minutes  = minutes
        names = {"rain":"雨音","forest":"森の音","fire":"焚き火","ocean":"波の音","stream":"せせらぎ"}
        ts = datetime.now().strftime("%Y/%m/%d")
        self.task_id = create_task(
            title=f"[YouTube] {names.get(theme_id,theme_id)} {minutes}分 ({ts})",
            description=f"自然音動画の自動生成・投稿\nテーマ: {names.get(theme_id,theme_id)} / 尺: {minutes}分"
        )

    def done(self, url: str):
        update_task(self.task_id, "done")
        log_video_complete(self.theme_id, url, self.minutes)

    def fail(self):
        update_task(self.task_id, "todo")

if __name__ == "__main__":
    print("🔌 Mission Control 接続テスト")
    tid = create_task("[テスト] YouTube自動化パイプライン確認",
                      "接続テスト", status="done")
    print("✅ 成功！Mission Control でタスクを確認してください" if tid else "❌ 失敗")
