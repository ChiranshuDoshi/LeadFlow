#!/usr/bin/env bash
# Import credentials and workflows into the running n8n container and publish them.
set -euo pipefail
cd "$(dirname "$0")/.."

n8n() { docker compose exec -T n8n n8n "$@"; }
wait_for_n8n() {
  for _ in $(seq 1 90); do
    curl -fsS http://localhost:5678/healthz/readiness >/dev/null 2>&1 && return 0
    sleep 2
  done
  echo "n8n did not become ready" >&2
  return 1
}

wait_for_n8n
n8n import:credentials --input=/leadflow-n8n/credentials/postgres.json
for file in error_handler lead_intake lifecycle_updates; do
  n8n import:workflow --input="/leadflow-n8n/workflows/${file}.json"
done
for id in leadflowErrors01 leadflowIntake01 leadflowStage001; do
  n8n publish:workflow --id="$id"
done
# Webhooks register on start-up.
docker compose restart n8n >/dev/null
wait_for_n8n
echo "workflows are live on http://localhost:5678"
