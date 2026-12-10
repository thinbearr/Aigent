"""CybICS connector: a recorded CybICS run -> benchmark bundle.

CybICS (github.com/mniedermaier/CybICS, MIT licence) is an independent open-source ICS training testbed: a simulated gas-pressure
plant on a real OpenPLC runtime with a FUXA HMI, Modbus/S7/OPC-UA/DNP3, an attack shell with scripted training attacks and a
rule-based IDS. Its IDS exposes two read-only HTTP endpoints this connector uses:

    GET /api/alerts          the IDS alerts (rule, severity, src, dst, mitre, message)
    GET /api/modbus/writes   every Modbus write request it saw, trusted writers included (src, dst, function, address, values)

`scripts/cybics/campaign.sh` (run on a machine with Docker) starts CybICS, runs a fixed campaign of normal operation and attacks,
polls those endpoints, and packs a raw dump:

    meta.json        campaign metadata (times are UTC from the campaign machine)
    alerts.jsonl     IDS alerts, one JSON object per line
    writes.jsonl     IDS Modbus write journal, one JSON object per line
    episodes.jsonl   the campaign's own record of what ran when (the ground truth)
    tickets.csv      optional SYNTHETIC change tickets for the maintenance episodes (CybICS has no ticketing)

This module turns that dump into a bundle (cyberarena/bundle.py). It only translates; the engine is unchanged.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from datetime import timedelta
from pathlib import Path

import yaml

from ..core.schema import parse_ts

SITE = Path(__file__).with_name("cybics_site.yaml")

# OpenPLC exposes %MW n at Modbus holding register 1024 + n (wire address). From software/OpenPLC/cybICS.st and
# training/register_map_recon in the CybICS repository.
HOLDING = {1124: "gst", 1126: "hpt", 1128: "stop", 1130: "manual", 1132: "systemSen", 1134: "boSen", 1224: "compressorState", 1226: "gstState"}
COILS = {0: "heartbeat", 1: "compressor", 2: "systemValve", 3: "gstSig"}
SENSOR_REGS = set(range(1124, 1136))           # the %MW100-%MW111 block the plant simulator (hwio) refreshes every cycle (it may write it as one block)
HWIO_IP = "172.18.0.2"
MARKER = (1300, 4242)                            # register/value the campaign writes once to align the two clocks
BUCKET_S = 10                                    # writes are summarised per source, register and 10-second bucket


def _read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def _dedupe(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        k = r.get("id")
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return sorted(out, key=lambda r: r.get("id", 0))


def _clock_offset(writes: list[dict], episodes: list[dict]) -> tuple[timedelta, str]:
    """IDS timestamps come from the IDS container clock; episodes from the campaign shell. Align them with the marker write."""
    mark = next((e for e in episodes if e.get("id") == "calibration"), None)
    hit = next((w for w in writes if w.get("address") == MARKER[0] and MARKER[1] in (w.get("values") or [])), None)
    if mark and hit and mark.get("marker_at"):
        off = parse_ts(mark["marker_at"]) - parse_ts(hit["timestamp"])
        return off, f"clock offset {off.total_seconds():+.2f} s from the marker write"
    return timedelta(0), "no marker found: clocks assumed equal (both UTC)"


def _asset_map() -> dict:
    site = yaml.safe_load(SITE.read_text(encoding="utf8"))
    return {a["ip"]: a["id"] for a in site["assets"] if a.get("ip")}


def to_records(alerts, writes, offset):
    """IDS alerts and the write journal -> canonical records (dicts the JSONL adapter reads)."""
    hosts = _asset_map()
    host = lambda ip: hosts.get(ip or "", ip or "unknown")            # the asset id the site config knows, else the address
    recs = []
    for a in alerts:
        ts = parse_ts(a["timestamp"]) + offset
        recs.append(dict(ts=ts.isoformat(), host=host(a.get("dst")), source="ids", event_type="ids_alert", actor=None,
                         src_ip=a.get("src"), dst_ip=a.get("dst"), outcome="info", severity=a.get("severity", "medium"),
                         uid=f"IDS-{a.get('id')}",
                         detail=dict(detector="CybICS IDS", rule=a.get("rule"), message=a.get("message", ""), mitre=a.get("mitre"),
                                     details=str(a.get("details", ""))[:300])))
    last = {}                                    # register -> last value written by anyone (for "old")
    buckets: dict = {}
    for w in writes:
        if w.get("address") == MARKER[0]:
            continue
        ts = parse_ts(w["timestamp"]) + offset
        func, addr, vals = w.get("function"), int(w.get("address", 0)), list(w.get("values") or [])
        coil = func in (5, 15)
        for i, v in enumerate(vals):
            reg = addr + i
            if not coil and w.get("src") == HWIO_IP and reg in SENSOR_REGS:
                last[("hr", reg)] = v
                continue                         # the plant simulator updating its own sensors: process physics, not an action
            key = (w.get("src"), w.get("dst"), "coil" if coil else "hr", reg, int(ts.timestamp()) // BUCKET_S)
            b = buckets.get(key)
            if b is None:
                b = buckets[key] = dict(ts=ts, first_old=last.get(("coil" if coil else "hr", reg)), new=v, n=0, func=func)
            b["new"], b["n"] = v, b["n"] + 1
            last[("coil" if coil else "hr", reg)] = v
    for (src, dst, table, reg, _), b in buckets.items():
        tag = (COILS if table == "coil" else HOLDING).get(reg, f"{'coil' if table == 'coil' else 'hr'}{reg}")
        recs.append(dict(ts=b["ts"].isoformat(), host=host(dst), source="plc",
                         event_type="modbus_write" if table == "coil" else "setpoint_change", actor=None, src_ip=src, dst_ip=dst,
                         protocol="modbus/tcp", outcome="success", severity="info",
                         detail=dict(tag=tag, old=b["first_old"], new=b["new"], writes=b["n"], function_code=b["func"], address=reg)))
    recs.sort(key=lambda r: r["ts"])
    return recs


def convert(raw: str | Path, out: str | Path) -> dict:
    raw = Path(raw)
    tmp = None
    if raw.suffix == ".zip":
        tmp = Path(tempfile.mkdtemp(prefix="cybics-raw-"))
        with zipfile.ZipFile(raw) as z:
            for n in z.namelist():                       # extract data files only, never paths outside the folder
                if n.endswith("/") or ".." in Path(n).parts or Path(n).is_absolute():
                    continue
                if Path(n).suffix in (".json", ".jsonl", ".csv", ".txt", ".log"):
                    (tmp / Path(n).name).write_bytes(z.read(n))
        raw = tmp
    meta = json.loads((raw / "meta.json").read_text(encoding="utf8")) if (raw / "meta.json").exists() else {}
    alerts = _dedupe(_read_jsonl(raw / "alerts.jsonl"))
    writes = _dedupe(_read_jsonl(raw / "writes.jsonl"))
    eps = _read_jsonl(raw / "episodes.jsonl")
    offset, note = _clock_offset(writes, eps)
    recs = to_records(alerts, writes, offset)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "events.jsonl", "w", encoding="utf8") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    episodes = [dict(id=e["id"], start=e["start"], end=e["end"], label=e["label"], name=e.get("name", e["id"]),
                     techniques=e.get("techniques", []), hard=bool(e.get("hard")), notes=e.get("notes", ""), command=e.get("command", ""))
                for e in eps if e.get("label") in ("attack", "benign")]
    (out / "episodes.json").write_text(json.dumps(episodes, indent=1), encoding="utf8")
    shutil.copyfile(SITE, out / "site.yaml")
    synthetic = []
    if (raw / "tickets.csv").exists():
        shutil.copyfile(raw / "tickets.csv", out / "tickets.csv")
        synthetic.append("tickets.csv: synthetic change tickets written by the campaign script (CybICS has no ticketing system)")
    bundle_meta = dict(
        name=f"CybICS virtual testbed run {meta.get('started_utc', '')[:10]}".strip(),
        source="https://github.com/mniedermaier/CybICS (independent third-party testbed; attacks from its training modules)",
        licence="CybICS: MIT. This recording: same terms as this repository.",
        provenance=dict(campaign=meta, clock=note, alerts=len(alerts), modbus_writes=len(writes), records=len(recs)),
        synthetic_parts=synthetic or ["none"],
        limits=["simulated gas-pressure process, not a real plant",
                "Modbus carries no user identity, so the Critic's authorisation check has no user to check on this source",
                "ground truth = the campaign's own timeline of what it ran"])
    (out / "bundle.yaml").write_text(yaml.safe_dump(bundle_meta, sort_keys=False), encoding="utf8")
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    return bundle_meta


def main(a):
    m = convert(a.raw, a.out)
    print(f"bundle written to {a.out}: {m['provenance']['records']} records from {m['provenance']['alerts']} IDS alerts and "
          f"{m['provenance']['modbus_writes']} Modbus writes; {m['provenance']['clock']}")
    from ..bundle import validate
    problems = validate(a.out)
    print("\n".join(problems) if problems else "bundle OK")
    return 1 if problems else 0
