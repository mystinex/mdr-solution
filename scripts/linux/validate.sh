#!/usr/bin/env bash
# Milestone-aware validation for the Python backend (Linux / Codespaces).
# Rust agent validation is Windows-only: scripts/windows/validate.ps1.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

MILESTONE="ALL"
WITH_SERVICES=0
FAST=0
for arg in "$@"; do
  case "$arg" in
    --with-services) WITH_SERVICES=1 ;;
    --fast) FAST=1 ;;
    -h | --help)
      echo "usage: validate.sh [F0|F1|F2|F3|F4|F5|all] [--with-services] [--fast]"
      exit 0
      ;;
    F0 | F1 | F2 | F3 | F4 | F5 | f0 | f1 | f2 | f3 | f4 | f5 | all | ALL)
      MILESTONE="$(printf '%s' "$arg" | tr '[:lower:]' '[:upper:]')"
      ;;
    *)
      log_error "unknown argument: $arg"
      exit 2
      ;;
  esac
done

PY="$(venv_python)"
if [ ! -x "$PY" ]; then
  log_error "virtualenv not found; run: bash scripts/linux/bootstrap.sh"
  exit 1
fi

ARTIFACTS="$REPO_ROOT/.artifacts"
mkdir -p "$ARTIFACTS"
LOG="$ARTIFACTS/linux-validate-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1

log_info "milestone=$MILESTONE with_services=$WITH_SERVICES fast=$FAST"
log_info "log=$LOG"

run() {
  log_info "==> $*"
  "$@"
}

cd "$REPO_ROOT"

run "$PY" -m ruff check .
run "$PY" -m ruff format --check .
run "$PY" -m mypy src
run "$PY" -m pytest tests/unit -q --junitxml="$ARTIFACTS/junit-unit.xml"
run "$PY" tools/validate_contracts.py

if [ "$FAST" -eq 0 ]; then
  run "$PY" -m pip_audit --skip-editable
else
  log_warn "skipping dependency audit (--fast)"
fi

NEEDS_INTEGRATION=0
INTEGRATION_MARKER="integration"
case "$MILESTONE" in
  F1)
    NEEDS_INTEGRATION=1
    INTEGRATION_MARKER="integration and f1"
    ;;
  F2)
    NEEDS_INTEGRATION=1
    INTEGRATION_MARKER="integration and f2"
    ;;
  F3)
    NEEDS_INTEGRATION=1
    INTEGRATION_MARKER="integration and f3"
    ;;
  F4)
    NEEDS_INTEGRATION=1
    INTEGRATION_MARKER="integration and f4"
    ;;
  F5)
    NEEDS_INTEGRATION=1
    INTEGRATION_MARKER="integration and f5"
    ;;
  ALL) NEEDS_INTEGRATION=1 ;;
esac

if [ "$NEEDS_INTEGRATION" -eq 1 ]; then
  if [ "$WITH_SERVICES" -eq 1 ]; then
    bash "$SCRIPT_DIR/services-up.sh"
    run "$PY" -m pytest tests/integration -q -m "$INTEGRATION_MARKER" \
      --junitxml="$ARTIFACTS/junit-integration.xml"
  else
    log_warn "integration tests skipped; re-run with --with-services (Docker required)"
  fi
fi

log_info "validation passed for milestone $MILESTONE"
