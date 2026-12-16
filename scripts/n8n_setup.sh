#!/usr/bin/env bash
# One-time setup for the OPTIONAL real n8n (tested against n8n 3.6.5: see docs/LIVE.md). Needs Docker running.
#   docker compose -f docker-compose.n8n.yml up -d
#   scripts/n8n_setup.sh
# Imports the MailHog mail credential and the "CyberArena alerts" workflow, and activates it. Afterwards: n8n http://localhost:5678, inbox http://localhost:8025.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1   # Git Bash on Windows would rewrite /files/... into a Windows path inside the container commands
C="docker compose -f docker-compose.n8n.yml"
echo "waiting for n8n..."
# /healthz answers before the database migrations finish; /healthz/readiness only when n8n is really up (importing earlier collides with the server's own migration)
for i in $(seq 1 90); do curl -fs http://localhost:5678/healthz/readiness >/dev/null 2>&1 && break || sleep 2; done
$C exec -T n8n n8n import:credentials --input=/files/mailhog.credentials.json
$C exec -T n8n n8n import:workflow --input=/files/cyberarena-alerts.workflow.json
# newer n8n (v2+/3.x) publishes with publish:workflow; update:workflow --active is the deprecated older form
$C exec -T n8n n8n publish:workflow --id=cyberarenaAlerts01 || $C exec -T n8n n8n update:workflow --id=cyberarenaAlerts01 --active=true
$C restart n8n
for i in $(seq 1 90); do curl -fs http://localhost:5678/healthz/readiness >/dev/null 2>&1 && break || sleep 2; done
echo "done. Send a test message from the Live page ('Send a test message'), then open http://localhost:8025 to read it."
