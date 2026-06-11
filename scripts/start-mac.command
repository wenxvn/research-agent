#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_DIR="$ROOT_DIR/apps/api"
WEB_DIR="$ROOT_DIR/apps/web"

API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-3000}"
API_BASE_URL="${NEXT_PUBLIC_API_BASE_URL:-http://localhost:${API_PORT}}"

API_VENV_DIR="$API_DIR/.venv"
API_VENV_PYTHON="$API_VENV_DIR/bin/python"

API_PID=""
WEB_PID=""

log() {
  printf "\n==> %s\n" "$1"
}

fail() {
  printf "\n[ERROR] %s\n" "$1" >&2
  exit 1
}

cleanup() {
  local status=$?

  if [ -n "${API_PID:-}" ] && kill -0 "$API_PID" 2>/dev/null; then
    kill "$API_PID" 2>/dev/null || true
  fi

  if [ -n "${WEB_PID:-}" ] && kill -0 "$WEB_PID" 2>/dev/null; then
    kill "$WEB_PID" 2>/dev/null || true
  fi

  wait "$API_PID" 2>/dev/null || true
  wait "$WEB_PID" 2>/dev/null || true
  exit "$status"
}

find_python() {
  local candidate

  for candidate in python3.12 python3.13 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
      then
        printf "%s" "$candidate"
        return 0
      fi
    fi
  done

  return 1
}

ensure_env_file() {
  if [ ! -f "$ROOT_DIR/.env" ]; then
    log "Creating .env from .env.example"
    cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
  fi
}

ensure_api_dependencies() {
  local python_bin
  local marker

  python_bin="$(find_python)" || fail "Python 3.11+ is required. Install Python 3.12 or 3.13 and run this script again."

  if [ ! -x "$API_VENV_PYTHON" ]; then
    log "Creating API virtual environment"
    "$python_bin" -m venv "$API_VENV_DIR"
  fi

  marker="$API_VENV_DIR/.deps-installed"
  if [ -f "$marker" ] && [ "$API_DIR/pyproject.toml" -nt "$marker" ]; then
    log "Installing API dependencies"
    (
      cd "$API_DIR"
      "$API_VENV_PYTHON" -m pip install --upgrade pip
      "$API_VENV_PYTHON" -m pip install -e ".[test]"
    )
    touch "$marker"
    return 0
  fi

  if "$API_VENV_PYTHON" - <<'PY' >/dev/null 2>&1
from importlib import import_module
for module in ("fastapi", "uvicorn", "sqlalchemy", "pydantic", "httpx", "bs4"):
    import_module(module)
PY
  then
    touch "$marker"
    return 0
  fi

  log "Installing API dependencies"
  (
    cd "$API_DIR"
    "$API_VENV_PYTHON" -m pip install --upgrade pip
    "$API_VENV_PYTHON" -m pip install -e ".[test]"
  )
  touch "$marker"
}

ensure_web_dependencies() {
  local marker

  command -v npm >/dev/null 2>&1 || fail "npm is required. Install Node.js LTS and run this script again."

  marker="$WEB_DIR/node_modules/.deps-installed"
  if [ -f "$marker" ] && { [ "$WEB_DIR/package.json" -nt "$marker" ] || [ "$WEB_DIR/package-lock.json" -nt "$marker" ]; }; then
    log "Installing web dependencies"
    (
      cd "$WEB_DIR"
      npm install
    )
    touch "$marker"
    return 0
  fi

  if [ -d "$WEB_DIR/node_modules" ] && node -e "require('next/package.json'); require('react/package.json'); require('react-dom/package.json')" >/dev/null 2>&1; then
    touch "$marker"
    return 0
  fi

  log "Installing web dependencies"
  (
    cd "$WEB_DIR"
    npm install
  )
  touch "$marker"
}

start_services() {
  trap cleanup INT TERM EXIT

  log "Starting API on http://localhost:${API_PORT}"
  (
    cd "$API_DIR"
    "$API_VENV_PYTHON" -m uvicorn app.main:app --reload --port "$API_PORT"
  ) &
  API_PID=$!

  log "Starting web app on http://localhost:${WEB_PORT}"
  (
    cd "$WEB_DIR"
    NEXT_PUBLIC_API_BASE_URL="$API_BASE_URL" npm run dev -- --port "$WEB_PORT"
  ) &
  WEB_PID=$!

  cat <<EOF

Research Agent is starting.

Web:    http://localhost:${WEB_PORT}
API:    http://localhost:${API_PORT}
Health: http://localhost:${API_PORT}/health

Press Ctrl+C in this window to stop both services.

EOF

  while true; do
    if ! kill -0 "$API_PID" 2>/dev/null; then
      wait "$API_PID"
      exit $?
    fi

    if ! kill -0 "$WEB_PID" 2>/dev/null; then
      wait "$WEB_PID"
      exit $?
    fi

    sleep 2
  done
}

cd "$ROOT_DIR"
ensure_env_file
ensure_api_dependencies
ensure_web_dependencies
start_services
