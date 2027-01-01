"""YouTube Data API v3 uploader using OAuth refresh token stored in GitHub Secrets."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any


def upload_video(
    metadata_path: Path,
    privacy_status: str = "unlisted",
    made_for_kids: bool = False,
) -> dict[str, Any]:
    """Upload rendered MP4 + thumbnail to YouTube using OAuth2 refresh token."""
    client_id = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing YouTube OAuth secrets: YOUTUBE_CLIENT_ID, "
            "YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN."
        )

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds)

    meta = json.loads(metadata_path.read_text(encoding="utf-8"))
    video_file = Path(meta["video_path"])
    thumb_file = Path(meta.get("thumbnail_path", ""))

    body = {
        "snippet": {
            "title": meta["title"][:95],
            "description": meta["description"][:4900],
            "tags": meta.get("tags", [])[:20],
            "categoryId": str(meta.get("category_id", "27")),
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": bool(made_for_kids),
        },
    }

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(video_file), chunksize=1024 * 1024 * 8, resumable=True),
    )

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]
    if thumb_file.exists():
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumb_file)),
        ).execute()

    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "privacy_status": privacy_status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload rendered video to YouTube.")
    parser.add_argument("--metadata", required=True, help="Path to metadata.json")
    parser.add_argument(
        "--privacy",
        default="unlisted",
        choices=["private", "unlisted", "public"],
        help="Upload privacy status (defaults to unlisted for review)",
    )
    args = parser.parse_args()
    result = upload_video(Path(args.metadata), privacy_status=args.privacy)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
