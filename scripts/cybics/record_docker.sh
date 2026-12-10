#!/usr/bin/env bash
# Records a CybICS session on Docker Desktop for Windows (Git Bash). The CybICS IDS uses Docker host networking, which Windows
# cannot reach directly, so the read-only poller runs inside a small container on that host network.
#
#   bash record_docker.sh start            # prints the run folder and the label commands
#   bash record_docker.sh stop RUN_FOLDER  # stops the recorder and packs RUN_FOLDER.zip
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in
  start)
    RUN="cybics-run-$(date -u +%Y%m%dT%H%M%SZ)"
    mkdir -p "$RUN"
    printf '{"started_utc": "%s", "ids_url": "http://127.0.0.1:8443 (docker host network)", "host": "%s"}\n' \
      "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$(uname -sr)" > "$RUN/meta.json"
    MSYS_NO_PATHCONV=1 docker run -d --rm --name cyberarena-recorder --network host \
      -v "$(cd "$RUN" && pwd -W):/run" -v "$(cd "$HERE" && pwd -W):/scripts:ro" \
      python:3.12-slim python -u /scripts/poller.py http://127.0.0.1:8443 /run >/dev/null
    echo "Recording into $RUN"
    echo "Label each activity in another terminal:"
    echo "  python $HERE/label.py $RUN start N01 benign \"Normal operation\""
    echo "  python $HERE/label.py $RUN stop N01"
    echo "When finished:  bash $HERE/record_docker.sh stop $RUN"
    ;;
  stop)
    RUN="${2:?usage: record_docker.sh stop RUN_FOLDER}"
    touch "$RUN/STOP"
    docker wait cyberarena-recorder >/dev/null 2>&1 || true
    python "$HERE/label.py" "$RUN" list
    python -c "import shutil,sys; shutil.make_archive(sys.argv[1], 'zip', '.', sys.argv[1])" "$RUN"
    echo "Done: $RUN.zip"
    ;;
  *) echo "usage: bash record_docker.sh start | stop RUN_FOLDER"; exit 1 ;;
esac
