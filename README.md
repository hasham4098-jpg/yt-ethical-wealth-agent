# yt-ethical-wealth-agent

Cloud-based, free/open-source YouTube automation agent for **Global Business Empires, Economics & Ethical Wealth** (long-form, faceless, English — built for both Muslim and Non-Muslim audiences worldwide).

## Multi-Repository Architecture
1. **[yt-ethical-wealth-agent](https://github.com/hasham4098-jpg/yt-ethical-wealth-agent)** (this repo) — Orchestrator, topic queue, channel config, YouTube uploader, and GitHub Actions cloud scheduler.
2. **[yt-script-seo-engine](https://github.com/hasham4098-jpg/yt-script-seo-engine)** — Documentary scriptwriter, chapters, visual cues, and SEO metadata (free Groq/Gemini/Ollama + deterministic fallback).
3. **[yt-media-render-studio](https://github.com/hasham4098-jpg/yt-media-render-studio)** — Natural `edge-tts` narration, 1080p Pillow/Matplotlib documentary slides & charts, optional Pexels B-roll, 1280×720 thumbnail, SRT captions, and FFmpeg assembly.

## Free GitHub Secrets to Add (Optional for Dry Runs)
Go to **Settings → Secrets and variables → Actions** and add:

| Secret | Purpose | Cost |
| --- | --- | --- |
| `GROQ_API_KEY` | Fast Llama 3.3 70B script generation | Free tier |
| `GEMINI_API_KEY` | Gemini 2.0 Flash script generation | Free tier |
| `PEXELS_API_KEY` | Landscape stock photo backgrounds | Free |
| `YOUTUBE_CLIENT_ID` | YouTube Data API v3 OAuth client ID | Free |
| `YOUTUBE_CLIENT_SECRET` | YouTube Data API v3 OAuth client secret | Free |
| `YOUTUBE_REFRESH_TOKEN` | Refresh token for unattended uploads | Free |

> **Tip:** Leave `default_privacy_status` as `"unlisted"` in `config/channel.json` so you can review each video before making it public. This protects quality and helps comply with YouTube's monetization policies.

## Run in the Cloud (GitHub Actions)
- **Automatic:** Runs every Tuesday & Friday at 10:00 UTC.
- **Manual:** Go to **Actions → Auto-Produce YouTube Documentary → Run workflow**.
  - Set `dry_run: true` to test script generation only.
  - Set `upload: false` to render the full MP4 + thumbnail and download it from the workflow **Artifacts** section for review.

## Local Setup
```bash
bash scripts/setup.sh
source .venv/bin/activate
python3 -m src.pipeline --dry-run
```
