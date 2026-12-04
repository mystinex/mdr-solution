#!/usr/bin/env bash
# Stop local dev services. Pass --volumes to also delete persisted data.
# Linux / Codespaces only.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

require_cmd docker

if [ "${1:-}" = "--volumes" ]; then
  log_warn "stopping dev services and removing volumes"
  docker compose -f "$COMPOSE_FILE" down --volumes
else
  log_info "stopping dev services (volumes preserved)"
  docker compose -f "$COMPOSE_FILE" down
fi
