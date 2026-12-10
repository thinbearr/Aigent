#!/usr/bin/env python3
"""Polls the CybICS IDS read-only API and appends every new alert and Modbus write to JSONL files.

Standard library only. Runs until the file STOP appears in the output folder.
    python3 poller.py http://127.0.0.1:8443 OUTDIR
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
last = {"alerts": 0, "writes": 0}
paths = {"alerts": ("/api/alerts?since_id={}", "alerts", out / "alerts.jsonl"),
         "writes": ("/api/modbus/writes?since_id={}", "writes", out / "writes.jsonl")}


def poll():
    for name, (path, key, fname) in paths.items():
        try:
            with urllib.request.urlopen(base + path.format(last[name]), timeout=10) as r:
                rows = json.load(r).get(key, [])
        except Exception as exc:
            print(f"poll {name}: {exc}", file=sys.stderr)
            continue
        if rows:
            with open(fname, "a", encoding="utf8") as f:
                for row in rows:
                    f.write(json.dumps(row) + "\n")
            last[name] = max(last[name], max(int(r.get("id", 0)) for r in rows))


while not (out / "STOP").exists():
    poll()
    time.sleep(5)
poll()
print(f"poller stopped: last alert id {last['alerts']}, last write id {last['writes']}")
