"""Zeek log reader (TSV with #fields headers, or JSON lines) and mappers for modbus.log and conn.log.

Zeek is the most common network-monitoring log a plant's security team can export. Industrial traffic is mostly polling, so a
raw modbus.log has millions of lines; the mappers summarise it into one canonical record per (client, server, function) per
time bucket, which keeps every write and every new client visible while dropping the repetition.

    rows = read_log("modbus.log")                       # dicts keyed by Zeek field names
    recs = modbus_records(rows, bucket_s=10)            # canonical records (dicts the JSONL adapter reads)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator

WRITE_FUNCS = {"WRITE_SINGLE_COIL", "WRITE_SINGLE_REGISTER", "WRITE_MULTIPLE_COILS", "WRITE_MULTIPLE_REGISTERS",
               "READ_WRITE_MULTIPLE_REGISTERS", "MASK_WRITE_REGISTER", "WRITE_FILE_RECORD"}
DIAG_FUNCS = {"DIAGNOSTICS", "ENCAP_INTERFACE_TRANSPORT", "READ_DEVICE_IDENTIFICATION", "REPORT_SLAVE_ID", "GET_COMM_EVENT_COUNTER",
              "GET_COMM_EVENT_LOG", "READ_EXCEPTION_STATUS"}


def read_log(path: str | Path) -> Iterator[dict]:
    """Yield one dict per log line. Handles Zeek's TSV format (#separator/#fields/#unset_field) and JSON-lines logs."""
    sep, fields, unset = "\t", None, "-"
    with open(path, encoding="utf8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            if line.startswith("{"):
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    pass
                continue
            if line.startswith("#"):
                if line.startswith("#separator"):
                    sep = line.split(" ", 1)[1].encode().decode("unicode_escape")
                elif line.startswith("#fields"):
                    fields = line.split(sep)[1:]
                elif line.startswith("#unset_field"):
                    unset = line.split(sep)[1]
                continue
            if fields is None:
                continue
            vals = line.split(sep)
            yield {k: (None if v in (unset, "(empty)") else v) for k, v in zip(fields, vals)}


def _ts(v) -> datetime:
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.replace(".", "", 1).isdigit()):
        return datetime.fromtimestamp(float(v), tz=timezone.utc)
    s = str(v).replace("Z", "+00:00")
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def modbus_records(rows: Iterable[dict], bucket_s: int = 10, host_of=lambda ip: ip) -> list[dict]:
    """Zeek modbus.log -> canonical records: writes as `modbus_write`, diagnostics as `network_enumeration`,
    reads as `modbus_read`; one record per (client, server, function, outcome) per bucket."""
    buckets: dict = {}
    for r in rows:
        func = str(r.get("func") or r.get("function") or "").upper()
        if not func:
            continue
        if str(r.get("pdu_type") or "").upper() == "REQ" and not r.get("exception"):
            continue                                     # Zeek can log request and response; count completed operations (responses) once
        func = func.replace("_EXCEPTION", "")
        ts = _ts(r["ts"])
        orig, resp = r.get("id.orig_h"), r.get("id.resp_h")
        failed = bool(r.get("exception"))
        key = (orig, resp, func, failed, int(ts.timestamp()) // bucket_s)
        b = buckets.get(key)
        if b is None:
            buckets[key] = dict(ts=ts, n=1, exc=r.get("exception"))
        else:
            b["n"] += 1
    out = []
    for (orig, resp, func, failed, _), b in buckets.items():
        if func in WRITE_FUNCS:
            et, source = "modbus_write", "plc"
        elif func in DIAG_FUNCS:
            et, source = "network_enumeration", "network"
        else:
            et, source = "modbus_read", "plc"
        out.append(dict(ts=b["ts"].isoformat(), host=host_of(resp), source=source, event_type=et, src_ip=orig, dst_ip=resp,
                        protocol="modbus/tcp", outcome="failure" if failed else "success", severity="info",
                        detail=dict(tag=func.lower(), function=func, requests=b["n"], exception=b["exc"], count=b["n"])))
    out.sort(key=lambda r: r["ts"])
    return out


def conn_records(rows: Iterable[dict], bucket_s: int = 60, host_of=lambda ip: ip, ports: set[int] | None = None) -> list[dict]:
    """Zeek conn.log -> `network_connection` records, one per (client, server, port, state) per bucket. `ports` limits it to
    the services you care about (e.g. industrial ports); None keeps all."""
    buckets: dict = {}
    for r in rows:
        try:
            port = int(r.get("id.resp_p") or 0)
        except ValueError:
            continue
        if ports is not None and port not in ports:
            continue
        ts = _ts(r["ts"])
        state = r.get("conn_state") or ""
        key = (r.get("id.orig_h"), r.get("id.resp_h"), port, state, int(ts.timestamp()) // bucket_s)
        b = buckets.get(key)
        if b is None:
            buckets[key] = dict(ts=ts, n=1, proto=r.get("proto"), service=r.get("service"))
        else:
            b["n"] += 1
    out = []
    for (orig, resp, port, state, _), b in buckets.items():
        refused = state in ("REJ", "S0", "RSTOS0", "RSTRH", "SH", "SHR", "OTH")
        out.append(dict(ts=b["ts"].isoformat(), host=host_of(resp), source="network", event_type="network_connection",
                        src_ip=orig, dst_ip=resp, protocol=b["proto"], outcome="blocked" if refused else "success", severity="info",
                        detail=dict(dst_port=port, src_host=host_of(orig), dst_host=host_of(resp), conn_state=state, service=b["service"],
                                    connections=b["n"])))
    out.sort(key=lambda r: r["ts"])
    return out
