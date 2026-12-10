#!/usr/bin/env bash
# Records a CybICS session for CyberArena: polls the CybICS IDS read-only API until you press Enter, then packs a zip.
# It does not touch the testbed. Run inside WSL2 (Ubuntu) or Linux while CybICS is running.
#
#   bash record.sh                 # creates ./cybics-run-<time>/ and prints the label commands to use
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
IDS="${IDS_URL:-http://127.0.0.1:8443}"
RUN="cybics-run-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN"
curl -fsS "$IDS/health" >/dev/null || { echo "CybICS IDS not reachable at $IDS - start CybICS first."; exit 1; }
cat > "$RUN/meta.json" <<EOF
{"started_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)", "ids_url": "$IDS", "host": "$(uname -sr)"}
EOF
python3 "$HERE/poller.py" "$IDS" "$RUN" &
POLLER=$!
echo "Recording into $RUN (IDS $IDS)."
echo "In another terminal, label each activity, for example:"
echo "  python3 $HERE/label.py $RUN start B01 benign \"Normal operation\""
echo "  python3 $HERE/label.py $RUN stop B01"
echo "Press Enter here when the session is finished."
read -r _
touch "$RUN/STOP"
wait $POLLER || true
python3 "$HERE/label.py" "$RUN" list
zip -qr "$RUN.zip" "$RUN"
echo "Done: send $RUN.zip"
