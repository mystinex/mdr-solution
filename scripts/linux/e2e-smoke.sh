#!/usr/bin/env bash
# End-to-end stream smoke against the local dev stack (Linux/Codespaces).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

PY="$(venv_python)"
if [ ! -x "$PY" ]; then
  log_error "virtualenv not found; run: bash scripts/linux/bootstrap.sh"
  exit 1
fi

bash "$SCRIPT_DIR/services-up.sh"
"$PY" tools/e2e_smoke.py "$@"
