#!/usr/bin/env bash
# Bootstrap the Python backend environment (Linux / GitHub Codespaces).
# Rust is Windows-only and is not installed or validated here.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

WITH_SERVICES=0
for arg in "$@"; do
  case "$arg" in
    --with-services) WITH_SERVICES=1 ;;
    -h | --help)
      echo "usage: bootstrap.sh [--with-services]"
      exit 0
      ;;
    *)
      log_error "unknown argument: $arg"
      exit 2
      ;;
  esac
done

PYTHON_BIN=""
for candidate in python3.12 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done
if [ -z "$PYTHON_BIN" ]; then
  log_error "Python 3.12+ not found (looked for python3.12, python3)"
  exit 1
fi

VERSION="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
MAJOR="${VERSION%%.*}"
MINOR="${VERSION#*.}"
if [ "$MAJOR" -lt 3 ] || { [ "$MAJOR" -eq 3 ] && [ "$MINOR" -lt 12 ]; }; then
  log_error "Python >= 3.12 required, found $VERSION"
  exit 1
fi
log_info "using Python $VERSION ($PYTHON_BIN)"

if [ ! -d "$REPO_ROOT/.venv" ]; then
  log_info "creating virtualenv .venv"
  "$PYTHON_BIN" -m venv "$REPO_ROOT/.venv"
fi

PY="$(venv_python)"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -e "${REPO_ROOT}[dev]"

if [ ! -f "$REPO_ROOT/.env" ]; then
  cp "$REPO_ROOT/.env.example" "$REPO_ROOT/.env"
  log_info "created .env from .env.example"
fi

if command -v cargo >/dev/null 2>&1; then
  log_info "cargo detected (agent is Windows-only): $(cargo --version)"
else
  log_info "cargo not found; this is expected on Linux (Rust agent is Windows-only)"
fi

if [ "$WITH_SERVICES" -eq 1 ]; then
  bash "$SCRIPT_DIR/services-up.sh"
fi

log_info "bootstrap complete. Next: bash scripts/linux/validate.sh F0"
