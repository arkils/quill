#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
VENV="$BACKEND/.venv"
API_HOST="127.0.0.1"
API_PORT="8000"
UI_HOST="127.0.0.1"
UI_PORT="5173"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required."
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "Node.js and npm are required."
  exit 1
fi

if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
fi

"$VENV/bin/pip" install -q -r "$BACKEND/requirements.txt"

if [ ! -d "$FRONTEND/node_modules" ]; then
  (cd "$FRONTEND" && npm install)
fi

cleanup() {
  if [ -n "${API_PID:-}" ]; then
    kill "$API_PID" >/dev/null 2>&1 || true
  fi
  if [ -n "${UI_PID:-}" ]; then
    kill "$UI_PID" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

(
  cd "$BACKEND"
  "$VENV/bin/uvicorn" app.main:app --host "$API_HOST" --port "$API_PORT"
) &
API_PID=$!

(
  cd "$FRONTEND"
  npm run dev -- --host "$UI_HOST" --port "$UI_PORT"
) &
UI_PID=$!

echo "Quill UI:  http://$UI_HOST:$UI_PORT"
echo "Quill API: http://$API_HOST:$API_PORT/health"

wait
