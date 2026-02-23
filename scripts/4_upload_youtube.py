#!/usr/bin/env python3
"""
STEP 4: YouTube投稿
YouTube Data API v3 で動画をアップロード
初回のみブラウザ認証（以降はtoken.jsonで自動）
"""
import json, sys, os
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).parent.parent

def load_config():
    with open(ROOT_DIR/"config.json", encoding="utf-8") as f:
        return json.load(f)

def get_service():
    from googleapiclient.discovery import build
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    token_path = ROOT_DIR / "token.json"
    creds_path = ROOT_DIR / "credentials.json"
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)  # 空きポートを自動選択
        with open(token_path, "w") as f:
            f.write(creds.to_json())
        print("✅ token.json 保存済み（次回から自動ログイン）")
    return build("youtube", "v3", credentials=creds)

def upload(video_path: str, theme_id: str, minutes: int = 30) -> str:
    from googleapiclient.http import MediaFileUpload
    config = load_config()
    theme  = next(t for t in config["themes"] if t["id"] == theme_id)
    title  = f"【{theme['name']}】{minutes}分間の自然音 | 睡眠・勉強・作業用 BGMなし"
    desc   = config["channel"]["description_template"].format(
                title=theme["name"], duration=minutes, keyword=theme["keyword"])
    tags   = config["youtube"]["tags"] + [theme["keyword"], theme["name"]]

    print(f"📤 アップロード中...\n   タイトル: {title}")
    yt = get_service()
    body = {
        "snippet": {"title":title,"description":desc,"tags":tags,"categoryId":config["youtube"]["category_id"]},
        "status":  {"privacyStatus": config["youtube"]["privacy_status"]}
    }
    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True, chunksize=5*1024*1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"   進捗: {int(status.progress()*100)}%", end="\r")
    url = f"https://www.youtube.com/watch?v={resp['id']}"
    print(f"\n✅ アップロード完了!\n   URL: {url}")
    return url

def latest_video() -> str:
    vdir = ROOT_DIR/"output"/"video"
    files = list(vdir.glob("*.mp4"))
    if not files: raise FileNotFoundError("output/video/ にMP4なし")
    return str(sorted(files, key=os.path.getmtime)[-1])

if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "rain"
    vpath = sys.argv[2] if len(sys.argv) > 2 else latest_video()
    mins  = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    print(f"📁 動画: {Path(vpath).name}")
    upload(vpath, theme, mins)
