#!/usr/bin/env python3
"""Ground-truth labeller for a CybICS recording. It only writes timestamps to episodes.jsonl; it does nothing to the testbed.

    python3 label.py RUN_DIR start ID attack|benign "Name" [--techniques T0836,T0846] [--hard] [--notes "..."]
    python3 label.py RUN_DIR stop ID
    python3 label.py RUN_DIR list

Mark `start` just before you begin an activity (a CybICS training exercise, or a stretch of normal operation) and `stop` about
20 seconds after it ends, so late alerts still fall inside the window. Times are UTC from this machine's clock, the same clock
the CybICS IDS uses when it runs on this machine.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


p = argparse.ArgumentParser()
p.add_argument("run_dir")
p.add_argument("action", choices=["start", "stop", "list"])
p.add_argument("id", nargs="?")
p.add_argument("label", nargs="?", choices=["attack", "benign"])
p.add_argument("name", nargs="?", default="")
p.add_argument("--techniques", default="")
p.add_argument("--hard", action="store_true")
p.add_argument("--notes", default="")
p.add_argument("--ticket", action="store_true", help="add a SYNTHETIC change ticket for the PLC covering this episode (CybICS has no ticketing)")
a = p.parse_args()
run = Path(a.run_dir)
run.mkdir(parents=True, exist_ok=True)
open_f, eps_f = run / "open_episodes.json", run / "episodes.jsonl"
opened = json.loads(open_f.read_text()) if open_f.exists() else {}

if a.action == "start":
    if not a.id or not a.label:
        raise SystemExit("start needs ID and attack|benign")
    if a.id in opened:
        raise SystemExit(f"{a.id} is already open")
    opened[a.id] = dict(id=a.id, label=a.label, name=a.name or a.id, hard=a.hard, notes=a.notes,
                        techniques=[t for t in a.techniques.split(",") if t], start=now(), synthetic_ticket=a.ticket)
    open_f.write_text(json.dumps(opened, indent=1))
    print(f"started {a.id} ({a.label}) at {opened[a.id]['start']}")
elif a.action == "stop":
    ep = opened.pop(a.id, None)
    if ep is None:
        raise SystemExit(f"{a.id} is not open")
    ep["end"] = now()
    with open(eps_f, "a", encoding="utf8") as f:
        f.write(json.dumps(ep) + "\n")
    open_f.write_text(json.dumps(opened, indent=1))
    print(f"stopped {a.id} at {ep['end']}")
    if ep.get("synthetic_ticket"):
        tk = run / "tickets.csv"
        new = not tk.exists()
        with open(tk, "a", encoding="utf8") as f:
            if new:
                f.write("ticket,asset,assigned_to,requested_by,approved_by,start,end,change_type,status,description,approved_values\n")
            f.write(f"SYN-{a.id},plc,maintenance,ops,supervisor,{ep['start']},{ep['end']},parameter,approved,"
                    f"SYNTHETIC ticket for episode {a.id} (CybICS has no ticketing),\n")
        print(f"synthetic ticket SYN-{a.id} written to {tk}")
else:
    for line in (eps_f.read_text().splitlines() if eps_f.exists() else []):
        e = json.loads(line)
        print(f"{e['id']:8} {e['label']:7} {e['start']} -> {e['end']}  {e['name']}")
    for k in opened:
        print(f"{k:8} (still open)")
