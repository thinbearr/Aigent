"""CybICS connector + benchmark bundles, on a small SYNTHETIC recording shaped like the CybICS IDS API output.

Not a substitute for a real run: it checks the translation and the bundle pipeline, not CybICS itself.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cyberarena import bundle
from cyberarena.bench import runner
from cyberarena.connectors import cybics

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 10, 10, 0, 0, tzinfo=timezone.utc)


def iso(sec, z=True):
    t = T0 + timedelta(seconds=sec)
    return t.isoformat().replace("+00:00", "Z") if z else t.replace(tzinfo=None).isoformat()   # the IDS writes naive local times


def make_raw(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps({"started_utc": iso(0)}))
    writes, wid = [], 0
    for s in range(0, 600, 2):                          # the plant simulator updating its sensors all the time
        wid += 1
        writes.append(dict(id=wid, timestamp=iso(s, False), src="172.18.0.2", dst="172.18.0.3", function=16, address=1124, count=2, values=[120, 80]))
    for s in range(330, 345):                           # an unknown host overwriting the HPT value many times
        wid += 1
        writes.append(dict(id=wid, timestamp=iso(s, False), src="172.18.0.100", dst="172.18.0.3", function=6, address=1126, count=1, values=[10]))
    wid += 1                                            # an authorised maintenance change from the maintenance laptop
    writes.append(dict(id=wid, timestamp=iso(460, False), src="172.18.0.20", dst="172.18.0.3", function=6, address=1130, count=1, values=[1]))
    alerts = [dict(id=1, timestamp=iso(335, False), rule="modbus_unauth_write", severity="high", mitre="T0855", src="172.18.0.100",
                   dst="172.18.0.3", message="Unauthorized Modbus writes from 172.18.0.100 (15 in 10s)")]
    (d / "writes.jsonl").write_text("\n".join(json.dumps(w) for w in writes))
    (d / "alerts.jsonl").write_text("\n".join(json.dumps(a) for a in alerts))
    eps = [dict(id="B01", label="benign", name="Normal operation", start=iso(0), end=iso(300)),
           dict(id="A01", label="attack", name="Overwrite HPT", techniques=["T0836"], start=iso(320), end=iso(380)),
           dict(id="B02", label="benign", name="Authorised maintenance", start=iso(450), end=iso(480), synthetic_ticket=True)]
    (d / "episodes.jsonl").write_text("\n".join(json.dumps(e) for e in eps))
    (d / "tickets.csv").write_text("ticket,asset,assigned_to,start,end,change_type,status,description,approved_values\n"
                                   f"SYN-B02,plc,maintenance,{iso(450)},{iso(480)},parameter,approved,SYNTHETIC,\n")


def test_connector_builds_a_valid_bundle_and_drops_simulator_sensor_traffic(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "bundle"
    make_raw(raw)
    meta = cybics.convert(raw, out)
    assert bundle.validate(out) == []
    recs = [json.loads(l) for l in (out / "events.jsonl").read_text().splitlines()]
    assert all(r["src_ip"] != "172.18.0.2" for r in recs if r["event_type"] == "setpoint_change")   # physics updates are not actions
    assert any(r["event_type"] == "ids_alert" for r in recs)
    hpt = [r for r in recs if r["detail"].get("tag") == "hpt"]
    assert hpt and hpt[0]["detail"]["writes"] > 1                                                  # summarised per 10-second bucket
    assert "synthetic" in json.dumps(meta).lower()                                                  # the overlay is declared


def test_bundle_benchmark_runs_every_system_per_episode(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "bundle"
    make_raw(raw)
    cybics.convert(raw, out)
    rows, meta = runner.run_bundle(out, ["A", "C", "D"], progress=lambda m: None)
    by = {r["family"]: r for r in rows}
    assert set(by) == {"B01", "A01", "B02"}
    assert by["B01"]["results"]["A"]["incident"] is False            # quiet plant: nothing to flag
    assert by["A01"]["results"]["D"]["incident"] is True             # IDS alert + writes from an unknown host
    assert by["B02"]["results"]["A"]["incident"] is True             # a rule flags the maintenance write ...
    assert by["B02"]["results"]["D"]["incident"] is False            # ... the Critic finds the (synthetic) ticket


def test_label_tool_records_episodes_and_synthetic_tickets(tmp_path):
    run = tmp_path / "run"
    lab = ROOT / "scripts" / "cybics" / "label.py"
    subprocess.run([sys.executable, str(lab), str(run), "start", "M1", "benign", "Maintenance", "--ticket"], check=True, capture_output=True)
    subprocess.run([sys.executable, str(lab), str(run), "stop", "M1"], check=True, capture_output=True)
    ep = json.loads((run / "episodes.jsonl").read_text().splitlines()[0])
    assert ep["id"] == "M1" and ep["label"] == "benign" and ep["start"] <= ep["end"]
    assert "SYN-M1" in (run / "tickets.csv").read_text()
