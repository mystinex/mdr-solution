#!/usr/bin/env bash
# Shared helpers for Linux/Codespaces scripts.
# Rust agent validation is intentionally NOT handled here: the endpoint agent
# is Windows-only and is validated by scripts/windows/validate.ps1.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/deploy/compose/dev.yml"

log_info() { printf '%s\n' "[mdr] $*"; }
log_warn() { printf '%s\n' "[mdr][warn] $*" >&2; }
log_error() { printf '%s\n' "[mdr][error] $*" >&2; }

require_cmd() {
  local name="$1"
  if ! command -v "$name" >/dev/null 2>&1; then
    log_error "required command not found: $name"
    return 1
  fi
}

venv_python() {
  printf '%s' "$REPO_ROOT/.venv/bin/python"
}

wait_for() {
  local description="$1"
  shift
  local attempt
  for attempt in $(seq 1 30); do
    if "$@" >/dev/null 2>&1; then
      log_info "$description is ready"
      return 0
    fi
    sleep 1
  done
  log_error "$description did not become ready in time"
  return 1
}
