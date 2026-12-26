#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3.13}"
if [ ! -d "$ROOT_DIR/backend/.venv" ]; then "$PYTHON_BIN" -m venv "$ROOT_DIR/backend/.venv"; fi
source "$ROOT_DIR/backend/.venv/bin/activate"
pip install -q -r "$ROOT_DIR/backend/requirements.txt"
API_PORT="${API_PORT:-8001}"
FRONTEND_PORT="${FRONTEND_PORT:-5174}"
OLLAMA_PID=""
if command -v ollama >/dev/null 2>&1 && ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  ollama serve >/tmp/siteclause-ollama.log 2>&1 &
  OLLAMA_PID=$!
  sleep 2
fi
(cd "$ROOT_DIR/backend" && uvicorn app.main:app --reload --port "$API_PORT") &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true; if [ -n "$OLLAMA_PID" ]; then kill "$OLLAMA_PID" 2>/dev/null || true; fi' EXIT
(cd "$ROOT_DIR/frontend" && npm install && VITE_API_URL="http://localhost:${API_PORT}" npm run dev -- --host 0.0.0.0 --port "$FRONTEND_PORT")

