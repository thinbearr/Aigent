#!/usr/bin/env bash
# One-time setup for the OPTIONAL real n8n (NOT tested against a real n8n yet: see docs/LIVE.md). Needs Docker running.
#   docker compose -f docker-compose.n8n.yml up -d
#   scripts/n8n_setup.sh
# Imports the MailHog mail credential and the "CyberArena alerts" workflow, and activates it. Afterwards: n8n http://localhost:5678, inbox http://localhost:8025.
set -euo pipefail
cd "$(dirname "$0")/.."
C="docker compose -f docker-compose.n8n.yml"
echo "waiting for n8n..."
for i in $(seq 1 60); do curl -fs http://localhost:5678/healthz >/dev/null 2>&1 && break || sleep 2; done
$C exec -T n8n n8n import:credentials --input=/files/mailhog.credentials.json
$C exec -T n8n n8n import:workflow --input=/files/cyberarena-alerts.workflow.json
$C exec -T n8n n8n update:workflow --id=cyberarenaAlerts01 --active=true
$C restart n8n
echo "done. Send a test message from the Live page ('Send a test message'), then open http://localhost:8025 to read it."
