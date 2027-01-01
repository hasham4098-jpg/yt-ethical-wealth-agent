"""End-to-end cloud pipeline orchestrating script generation, media render, and upload."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def _add_external_engines() -> None:
    """Support both GitHub Actions layout (external/) and local sibling layout."""
    candidates = [
        ROOT / "external" / "yt-script-seo-engine",
        ROOT / "external" / "yt-media-render-studio",
        ROOT.parent / "yt-script-seo-engine",
        ROOT.parent / "yt-media-render-studio",
    ]
    for path in candidates:
        if path.exists() and str(path) not in sys.path:
            sys.path.insert(0, str(path))


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _pick_next_topic(queue: list[dict[str, Any]], topic_id: int | None = None) -> dict[str, Any]:
    if topic_id is not None:
        for item in queue:
            if int(item["id"]) == topic_id:
                return item
        raise ValueError(f"Topic id {topic_id} not found in queue.")
    for item in queue:
        if item.get("status", "pending") == "pending":
            return item
    raise RuntimeError("No pending topics left in queue/topics.json.")


def run_pipeline(
    topic_id: int | None = None,
    provider: str = "auto",
    skip_render: bool = False,
    upload: bool = False,
    privacy: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    _add_external_engines()
    from script_seo_engine.generator import generate_episode

    config = _load_json(ROOT / "config" / "channel.json")
    queue_path = ROOT / "queue" / "topics.json"
    queue = _load_json(queue_path)
    entry = _pick_next_topic(queue, topic_id=topic_id)

    run_dir = ROOT / "artifacts" / f"episode_{int(entry['id']):03d}"
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/3] Generating script for topic #{entry['id']}: {entry['topic']}")
    episode = generate_episode(
        topic=entry["topic"],
        angle=entry.get("angle", ""),
        target_minutes=int(config.get("target_minutes", 8)),
        channel_name=config.get("channel_name", "Wealth & Wisdom Global"),
        scene_count=int(config.get("scene_count", 8)),
        provider=provider,
    )
    episode_path = run_dir / "episode.json"
    _save_json(episode_path, episode)

    summary: dict[str, Any] = {
        "topic_id": entry["id"],
        "topic": entry["topic"],
        "title": episode["title"],
        "provider": episode.get("_provider", provider),
        "scenes": len(episode["scenes"]),
        "episode_path": str(episode_path),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    if skip_render or dry_run:
        print("[2/3] Skipping video render (dry-run / skip-render mode).")
    else:
        from media_studio.renderer import render_episode

        print("[2/3] Rendering 1080p MP4, thumbnail, and captions...")
        meta = render_episode(
            episode_path=episode_path,
            output_dir=run_dir,
            voice=config.get("voice", "en-US-AndrewMultilingualNeural"),
            rate=config.get("voice_rate", "-2%"),
        )
        summary["render"] = meta

    has_yt_secrets = all(
        os.getenv(k, "").strip()
        for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    )
    if upload and not skip_render and not dry_run:
        if not has_yt_secrets:
            print("[3/3] Upload requested, but YouTube OAuth secrets are not configured. Skipping upload.")
            summary["upload"] = {"skipped": True, "reason": "missing_youtube_secrets"}
        else:
            from src.upload_youtube import upload_video

            chosen_privacy = privacy or config.get("default_privacy_status", "unlisted")
            print(f"[3/3] Uploading to YouTube (privacy={chosen_privacy})...")
            upload_res = upload_video(
                metadata_path=run_dir / "metadata.json",
                privacy_status=chosen_privacy,
                made_for_kids=bool(config.get("made_for_kids", False)),
            )
            summary["upload"] = upload_res
            entry["status"] = "uploaded"
            entry["youtube_url"] = upload_res["url"]
            entry["updated_at"] = summary["timestamp"]
            _save_json(queue_path, queue)
    else:
        print("[3/3] Upload skipped (review artifacts before publishing).")
        if not dry_run:
            entry["status"] = "rendered"
            entry["updated_at"] = summary["timestamp"]
            _save_json(queue_path, queue)

    _save_json(run_dir / "run_summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the YouTube automation pipeline.")
    parser.add_argument("--topic-id", type=int, default=None, help="Specific queue topic ID")
    parser.add_argument(
        "--provider",
        default="auto",
        choices=["auto", "groq", "gemini", "openai", "ollama", "fallback"],
        help="LLM provider",
    )
    parser.add_argument("--skip-render", action="store_true", help="Skip FFmpeg/TTS render")
    parser.add_argument("--dry-run", action="store_true", help="Generate script only; do not mutate queue")
    parser.add_argument("--upload", action="store_true", help="Upload to YouTube if secrets are present")
    parser.add_argument(
        "--privacy",
        default=None,
        choices=["private", "unlisted", "public"],
        help="Override upload privacy status",
    )
    args = parser.parse_args()

    result = run_pipeline(
        topic_id=args.topic_id,
        provider=args.provider,
        skip_render=args.skip_render,
        upload=args.upload,
        privacy=args.privacy,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
