#!/usr/bin/env python3
"""
STEP 5: YouTube投稿（2chお金スレ仕様）
current_script.json のタイトル・タグ・説明文を使用して public で投稿
"""
import json, os
from pathlib import Path

ROOT_DIR    = Path(__file__).parent.parent
SCRIPT_PATH = ROOT_DIR / "output" / "current_script.json"


def _get_service():
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    SCOPES     = ["https://www.googleapis.com/auth/youtube.upload"]
    token_path = ROOT_DIR / "token.json"
    creds_path = ROOT_DIR / "credentials.json"
    creds      = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow  = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())
        print("✅ token.json 更新済み")

    return build("youtube", "v3", credentials=creds)


def _latest_video() -> str:
    files = list((ROOT_DIR / "output" / "video").glob("*.mp4"))
    if not files:
        raise FileNotFoundError("output/video/ にMP4がありません")
    return str(sorted(files, key=os.path.getmtime)[-1])


def _latest_thumbnail() -> str:
    files = list((ROOT_DIR / "output" / "images").glob("*.png"))
    if not files:
        return None
    return str(sorted(files, key=os.path.getmtime)[-1])


def upload(video_path: str = None) -> str:
    from googleapiclient.http import MediaFileUpload

    if video_path is None:
        video_path = _latest_video()

    with open(SCRIPT_PATH, encoding="utf-8") as f:
        script = json.load(f)

    title  = script["title"]
    amount = script.get("amount", "")
    hook   = script.get("hook", "")

    description = f"""{hook}

2chの匿名掲示板から、お金にまつわるリアルな体験談をまとめました。

【スレの内容】
{title}

投資・節約・副業・FIRE…お金について本音で語るスレです。

━━━━━━━━━━━━━━━━━━━━━━━━━
▶ チャンネル登録で毎日お金の話が届きます
━━━━━━━━━━━━━━━━━━━━━━━━━
#2ch #お金 #投資 #資産形成 #NISA #節約 #{amount} #2chまとめ"""

    tags = [
        "2ch", "お金", "投資", "資産形成", "NISA", "節約", "FIRE",
        "貯金", "インデックス投資", "2chまとめ", "お金の話", "2chお金スレ",
        amount,
    ] + script.get("tags", [])
    tags = [t for t in tags if t]  # 空文字を除去

    print(f"📤 アップロード中...\n   タイトル: {title}")
    yt   = _get_service()
    body = {
        "snippet": {
            "title":       title,
            "description": description,
            "tags":        tags,
            "categoryId":  "27",   # Education
        },
        "status": {
            "privacyStatus": "public",
        },
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True, chunksize=5*1024*1024)
    req   = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp  = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"   進捗: {int(status.progress()*100)}%", end="\r")

    video_id = resp["id"]
    url      = f"https://www.youtube.com/watch?v={video_id}"
    print(f"\n✅ アップロード完了!\n   URL: {url}")

    # サムネイルを設定
    thumb = _latest_thumbnail()
    if thumb:
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumb, mimetype="image/png"),
            ).execute()
            print(f"✅ サムネイル設定完了")
        except Exception as e:
            print(f"⚠️  サムネイル設定失敗（手動で設定してください）: {e}")

    return url


if __name__ == "__main__":
    import sys
    vpath = sys.argv[1] if len(sys.argv) > 1 else None
    upload(vpath)
