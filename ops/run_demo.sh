#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
source .venv/bin/activate

docker compose -f ops/docker-compose.yml up -d

echo "Start API in a new terminal:"
echo "  source .venv/bin/activate && python -m uvicorn services.receiver_api.app:app --reload --host 127.0.0.1 --port 18000"
echo "Start MLLP engine in a new terminal:"
echo "  source .venv/bin/activate && python -m engine.mllp_server"
