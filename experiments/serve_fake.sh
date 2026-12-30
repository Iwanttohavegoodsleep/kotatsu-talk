#!/usr/bin/env bash
# The app with a free stand-in for the cloud model, for page tests. Never costs money.
# Usage: experiments/serve_fake.sh [port]   (default 8002; Ctrl+C stops both)
cd "$(dirname "$0")/.." || exit 1
python3 experiments/fake_cloud.py &
trap 'kill $!' EXIT
export TUTOR_CLOUD_BASE_URL=http://127.0.0.1:8009/v1 TUTOR_CLOUD_API_KEY=stand-in TUTOR_CLOUD_MODEL=stand-in
uv run uvicorn tutor.app:app --host 127.0.0.1 --port "${1:-8002}"
