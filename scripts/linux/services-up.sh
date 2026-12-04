#!/usr/bin/env bash
# Start local dev services (PostgreSQL 16 + pgvector, Redis 7 with AOF).
# Linux / Codespaces only.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

require_cmd docker
if ! docker compose version >/dev/null 2>&1; then
  log_error "docker compose v2 is required"
  exit 1
fi

log_info "starting dev services from $COMPOSE_FILE"
docker compose -f "$COMPOSE_FILE" up -d

wait_for "PostgreSQL" docker compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U mdr -d mdr
wait_for "Redis" docker compose -f "$COMPOSE_FILE" exec -T redis redis-cli ping
wait_for "Teams mock" docker compose -f "$COMPOSE_FILE" exec -T teams-mock python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"

log_info "dev services are up (Postgres :5432, Redis :6379, Teams mock :8080)"
