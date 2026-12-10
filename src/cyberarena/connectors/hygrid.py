"""HyGrid-ICS connector: the public HyGrid-ICS dataset (Zeek logs + attack labels) -> benchmark bundle.

Dataset: Polat & Yolcu, "HyGrid-ICS: A Hybrid Cyber-Physical Security Dataset for SCADA-Based Industrial Control Systems",
Zenodo, doi:10.5281/zenodo.23250890, CC BY 4.0. Lab testbed: OpenDSS microgrid simulation, OpenPLC runtime (192.168.1.3),
Node-RED HMI (192.168.1.2), Zeek. Files used: zeek_modbus.log, zeek_conn.log, attack_labels.csv.

What the data turned out to be (checked before any result was computed, by counting, not by looking at labels):
* every Modbus operation in zeek_modbus.log comes from ONE client, 192.168.1.150, in normal operation and during attacks alike,
  so the source address does not separate attacks;
* Zeek logged mostly the PLC's responses, and ~260,000 error responses (illegal function / illegal data address).

Method (a standard baseline-profiling step, the way a site would tune a monitor on a quiet period):
  1. Split the labelled 12-hour normal baseline in two. The FIRST half is the profiling period and is never tested.
  2. Profile = the (client, server, function, error) combinations and the (client, server, port, state) connections seen in it.
  3. In the test windows, only traffic OUTSIDE the profile becomes evidence: a new function or error kind -> `network_enumeration`
     (probing); a write the profile never saw -> `modbus_write`; a new connection -> `network_connection` (not trusted).
  4. Episodes: every labelled attack (START->END, 29 classes); benign = 25-minute slices of the SECOND half of the baseline.
The engine is unchanged; this connector decides what counts as "different from normal", and that choice is reported.
"""
from __future__ import annotations

import csv
import json
import shutil
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from ..adapters import zeek

SITE = Path(__file__).with_name("hygrid_site.yaml")
BUCKET_S = 10


def _asset_map():
    site = yaml.safe_load(SITE.read_text(encoding="utf8"))
    return {a["ip"]: a["id"] for a in site["assets"] if a.get("ip")}


def _label_ts(s: str, offset_h: float) -> datetime:
    """Label times are naive local wall-clock times of the labelling host; shift them to UTC."""
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc) - timedelta(hours=offset_h)


def estimate_offset(modbus_path: Path) -> tuple[float, dict]:
    """Zeek writes local time in its `#open` header and UTC epoch times in records: offset = header - first record."""
    opened = first = None
    with open(modbus_path, encoding="utf8", errors="replace") as f:
        for line in f:
            if line.startswith("#open"):
                opened = datetime.strptime(line.split("\t")[1].strip(), "%Y-%m-%d-%H-%M-%S")
            elif not line.startswith("#") and line.strip():
                first = datetime.fromtimestamp(float(line.split("\t")[0]), tz=timezone.utc).replace(tzinfo=None)
                break
    if not opened or not first:
        return 0.0, {"note": "no #open header or no records: offset 0 assumed"}
    off = round((opened - first).total_seconds() / 1800) / 2
    return off, {"method": "Zeek #open header (local) vs first record (UTC)", "zeek_open_local": opened.isoformat(),
                 "first_record_utc": first.isoformat(), "offset_hours": off}


def episodes(labels, offset_h: float):
    attacks, open_, baseline = [], {}, []
    for r in labels:
        key = (r["attack_id"], r["session_id"])
        t = _label_ts(r["real_timestamp"], offset_h)
        ph = r["phase"].upper()
        if ph == "START":
            open_[key] = (t, r)
        elif ph == "END" and key in open_:
            t0, r0 = open_.pop(key)
            attacks.append(dict(id=f"A{int(r['attack_id']):03d}-{r['session_id'][-6:]}", label="attack", name=r["attack_name"],
                                start=t0.isoformat(), end=(t + timedelta(seconds=20)).isoformat(), attack_id=int(r["attack_id"]),
                                notes=f"{r0['details']} / {r['details']}"[:200]))
        elif ph == "NORMAL":
            baseline.append([t, None])
        elif ph == "NORMAL_END" and baseline and baseline[-1][1] is None:
            baseline[-1][1] = t
    dur = statistics.median((datetime.fromisoformat(a["end"]) - datetime.fromisoformat(a["start"])).total_seconds() for a in attacks)
    profile, benign = [], []
    for t0, t1 in baseline:
        if t1 is None:
            continue
        mid = t0 + (t1 - t0) / 2
        profile.append((t0.timestamp(), mid.timestamp()))
        s = mid + timedelta(minutes=5)
        while s + timedelta(seconds=dur) <= t1:
            benign.append(dict(id=f"N{len(benign) + 1:03d}", label="benign", name="Normal operation (second half of the baseline)",
                               start=s.isoformat(), end=(s + timedelta(seconds=dur)).isoformat(), notes=""))
            s += timedelta(seconds=dur)
    return attacks, benign, profile


def _inside(t, wins):
    return any(a <= t <= b for a, b in wins)


def _func(r):
    f = str(r.get("func") or "").upper()
    return f.replace("_EXCEPTION", ""), (r.get("exception") or "")


def build_profile(modbus_path, conn_path, profile_wins):
    mb, cn = set(), set()
    for r in zeek.read_log(modbus_path):
        try:
            t = float(r["ts"])
        except (TypeError, ValueError, KeyError):
            continue
        if _inside(t, profile_wins):
            f, exc = _func(r)
            mb.add((r.get("id.orig_h"), r.get("id.resp_h"), f, exc))
    if conn_path.exists():
        for r in zeek.read_log(conn_path):
            try:
                t = float(r["ts"])
            except (TypeError, ValueError, KeyError):
                continue
            if _inside(t, profile_wins):
                cn.add((r.get("id.orig_h"), r.get("id.resp_h"), r.get("id.resp_p"), r.get("conn_state")))
    return mb, cn


def test_records(modbus_path, conn_path, test_wins, mb_prof, cn_prof, host_of):
    buckets = {}
    for r in zeek.read_log(modbus_path):
        try:
            t = float(r["ts"])
        except (TypeError, ValueError, KeyError):
            continue
        if not _inside(t, test_wins):
            continue
        f, exc = _func(r)
        key = (r.get("id.orig_h"), r.get("id.resp_h"), f, exc)
        if key in mb_prof or not f:
            continue                                          # looks like the profiled normal traffic
        b = buckets.setdefault(("mb",) + key + (int(t) // BUCKET_S,), dict(ts=t, n=0))
        b["n"] += 1
    if conn_path.exists():
        for r in zeek.read_log(conn_path):
            try:
                t = float(r["ts"])
            except (TypeError, ValueError, KeyError):
                continue
            if not _inside(t, test_wins):
                continue
            key = (r.get("id.orig_h"), r.get("id.resp_h"), r.get("id.resp_p"), r.get("conn_state"))
            if key in cn_prof:
                continue
            # one record per (server, port, state, minute) with the number of distinct clients: a flood from thousands of
            # sources stays visible as one large record instead of thousands of tiny ones
            b = buckets.setdefault(("cn", key[1], key[2], key[3], int(t) // 60), dict(ts=t, n=0, origs={}))
            b["n"] += 1
            b["origs"][key[0]] = b["origs"].get(key[0], 0) + 1
    recs = []
    for k, b in buckets.items():
        ts = datetime.fromtimestamp(b["ts"], tz=timezone.utc).isoformat()
        if k[0] == "mb":
            _, orig, resp, f, exc, _ = k
            if exc or f not in zeek.WRITE_FUNCS:
                et, source = "network_enumeration", "network"     # an error or a function normal traffic never uses: probing
            else:
                et, source = "modbus_write", "plc"
            recs.append(dict(ts=ts, host=host_of(resp), source=source, event_type=et, src_ip=orig, dst_ip=resp, protocol="modbus/tcp",
                             outcome="failure" if exc else "success", severity="info",
                             detail=dict(tag=f.lower(), function=f, exception=exc or None, requests=b["n"], src_host=host_of(orig))))
        else:
            _, resp, port, state, _ = k
            orig = max(b["origs"], key=b["origs"].get)                 # the busiest client in this minute
            refused = state in ("REJ", "S0", "RSTOS0", "RSTRH", "SH", "SHR", "OTH")
            recs.append(dict(ts=ts, host=host_of(resp), source="network", event_type="network_connection", src_ip=orig, dst_ip=resp,
                             outcome="blocked" if refused else "success", severity="info",
                             detail=dict(dst_port=port, conn_state=state, connections=b["n"], distinct_clients=len(b["origs"]),
                                         src_host=host_of(orig), dst_host=host_of(resp))))
    recs.sort(key=lambda r: r["ts"])
    return recs


def convert(src: str | Path, out: str | Path, offset_h: float | None = None) -> dict:
    src, out = Path(src), Path(out)
    labels = list(csv.DictReader(open(src / "attack_labels.csv", encoding="utf8")))
    align = {"note": "offset given by the caller"}
    if offset_h is None:
        offset_h, align = estimate_offset(src / "zeek_modbus.log")
    attacks, benign, profile_wins = episodes(labels, offset_h)
    eps = attacks + benign
    test_wins = sorted((datetime.fromisoformat(e["start"]).timestamp(), datetime.fromisoformat(e["end"]).timestamp()) for e in eps)
    hosts = _asset_map()
    host_of = lambda ip: hosts.get(ip or "", ip or "unknown")
    mb_prof, cn_prof = build_profile(src / "zeek_modbus.log", src / "zeek_conn.log", profile_wins)
    recs = test_records(src / "zeek_modbus.log", src / "zeek_conn.log", test_wins, mb_prof, cn_prof, host_of)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "events.jsonl", "w", encoding="utf8") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    (out / "episodes.json").write_text(json.dumps(eps, indent=1), encoding="utf8")
    shutil.copyfile(SITE, out / "site.yaml")
    meta = dict(
        name="HyGrid-ICS (public dataset, Zeek modbus.log + conn.log)",
        source="Polat & Yolcu, HyGrid-ICS, Zenodo doi:10.5281/zenodo.23250890 (v1.1.1)",
        licence="CC BY 4.0 (dataset). Cite the dataset and its paper.",
        provenance=dict(records=len(recs), attack_episodes=len(attacks), benign_episodes=len(benign), clock_alignment=align,
                        profile_period=[[datetime.fromtimestamp(a, tz=timezone.utc).isoformat(), datetime.fromtimestamp(b, tz=timezone.utc).isoformat()]
                                        for a, b in profile_wins],
                        profile_modbus_combinations=sorted(" ".join(str(x) for x in k) for k in mb_prof),
                        profile_connection_combinations=len(cn_prof)),
        synthetic_parts=["none (no tickets: the Critic has nothing to check on this source)"],
        method="first half of the labelled normal baseline profiles normal traffic and is never tested; only traffic outside that profile is evidence",
        limits=["lab testbed (OpenDSS simulation + OpenPLC), not a production plant",
                "all Modbus traffic, normal and attack, comes from one client (192.168.1.150); source address does not separate attacks",
                "Zeek's basic modbus.log has no register addresses or values. False-data injection was caught here ONLY because normal operation in this dataset never writes; in a plant where operators write routinely it would be invisible",
                "low-rate floods are weakly visible in Zeek (dataset technical notes, item 9)",
                "benign episodes are slices of the second half of one 12-hour baseline"])
    (out / "bundle.yaml").write_text(yaml.safe_dump(meta, sort_keys=False, allow_unicode=True), encoding="utf8")
    return meta


def main(a):
    m = convert(a.raw, a.out, getattr(a, "offset_hours", None))
    p = dict(m["provenance"])
    p.pop("profile_modbus_combinations", None)
    print(json.dumps(p, indent=1, default=str))
    print("profiled normal Modbus traffic:", m["provenance"]["profile_modbus_combinations"])
    from ..bundle import validate
    problems = validate(a.out)
    print("\n".join(problems) if problems else "bundle OK")
    return 1 if problems else 0
