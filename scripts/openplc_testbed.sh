#!/usr/bin/env bash
# A real OpenPLC v3 runtime running the project's mix-tank controller, for the OpenPLC source.
#   scripts/openplc_testbed.sh up       clone (first time), build the image, start the container, compile + register + auto-run the program
#   scripts/openplc_testbed.sh status   is the runtime up, and does Modbus answer
#   scripts/openplc_testbed.sh down     stop and remove the container
# Ports (localhost only): Modbus/TCP 1503 -> 502 in the container, OpenPLC web UI 8081 -> 8080. Needs Docker running.
# The container is --privileged, as OpenPLC's own Docker instructions require; it only listens on 127.0.0.1.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/external/openplc-v3"
NAME=openplc-testbed
case "${1:-status}" in
  up)
    [ -d "$SRC" ] || git clone --depth 1 https://github.com/thiagoralves/OpenPLC_v3.git "$SRC"
    docker image inspect openplc:v3 >/dev/null 2>&1 || docker build -t openplc:v3 "$SRC"
    docker rm -f $NAME >/dev/null 2>&1 || true
    docker run -d --name $NAME --privileged -p 127.0.0.1:8081:8080 -p 127.0.0.1:1503:502 openplc:v3 >/dev/null
    sleep 8
    docker cp "$ROOT/plc/MixTankControl.st" $NAME:/workdir/webserver/st_files/MixTankControl.st
    docker exec $NAME sh -c 'cd /workdir/webserver/scripts && ./compile_program.sh MixTankControl.st | tail -1'
    cat > /tmp/openplc_setup.sql <<'SQL'
INSERT INTO Programs (Name, Description, File, Date_upload) VALUES ('MixTankControl', 'CyberArena mix-tank PI controller', 'MixTankControl.st', strftime('%s','now'));
UPDATE Settings SET Value='true' WHERE Key='Start_run_mode';
SQL
    docker cp /tmp/openplc_setup.sql $NAME:/tmp/openplc_setup.sql
    docker exec $NAME sh -c 'sqlite3 /docker_persistent/openplc.db < /tmp/openplc_setup.sql'
    docker restart $NAME >/dev/null
    sleep 20
    "$0" status
    ;;
  down) docker rm -f $NAME ;;
  status)
    docker ps --format '{{.Names}} {{.Status}}' | grep "^$NAME" || { echo "container not running"; exit 1; }
    python3 - <<'PY'
import socket, struct
s = socket.create_connection(("127.0.0.1", 1503), timeout=3)
s.sendall(struct.pack(">HHHBBHH", 1, 0, 6, 1, 3, 20, 1))
print("Modbus answers:", len(s.recv(64)) > 0)
PY
    ;;
esac
