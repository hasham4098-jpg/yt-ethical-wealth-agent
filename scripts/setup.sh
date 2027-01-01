#!/usr/bin/env bash
set -euo pipefail

# Repeatable environment setup for local or cloud Ubuntu runners.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq ffmpeg fonts-dejavu-core
fi

mkdir -p external
if [ ! -d external/yt-script-seo-engine ]; then
  git clone https://github.com/hasham4098-jpg/yt-script-seo-engine.git external/yt-script-seo-engine
fi
if [ ! -d external/yt-media-render-studio ]; then
  git clone https://github.com/hasham4098-jpg/yt-media-render-studio.git external/yt-media-render-studio
fi

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -r external/yt-script-seo-engine/requirements.txt
pip install -r external/yt-media-render-studio/requirements.txt

echo "Setup complete! Run:"
echo "  source .venv/bin/activate && python3 -m src.pipeline --dry-run"
