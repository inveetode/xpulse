#!/usr/bin/env bash
# Convenience launcher for local development (no Docker).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Backend
( cd backend && \
  [ -d .venv ] || python -m venv .venv && \
  source .venv/bin/activate && \
  pip install -q -r requirements.txt && \
  uvicorn app.main:app --reload --port 8000 ) &
BACKEND_PID=$!

# Frontend
( cd frontend && \
  [ -d node_modules ] || npm install && \
  npm run dev ) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT
wait
