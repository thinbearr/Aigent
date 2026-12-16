"""Replay recorded real data through the engine, and say which data sources are available.

A "source" is anywhere events come from: the built-in Kaveri range, the range driving a real OpenPLC runtime, or a recorded
dataset converted to a benchmark bundle (bundles/<name>/). Replay runs systems A (rules), C (agents, no Critic) and D (agents +
Critic) on each labelled episode of a bundle and reports the verdicts next to the ground truth. It is read-only and keeps results
in memory only. One replay runs at a time.
"""
from __future__ import annotations

import socket
import threading
import time
import uuid
from pathlib import Path

import yaml
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import bundle as bundlemod
from ..bench import stats
from ..core import engine, llm, systems, version

ROOT = Path(__file__).resolve().parents[3]
BUNDLES = ROOT / "bundles"
JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()          # one replay at a time
_JOB_LOCK = threading.Lock()      # guards reads of a job while its worker updates it
router = APIRouter()


def _bundle_info(p: Path) -> dict | None:
    if bundlemod.validate(p):
        return None
    meta = yaml.safe_load((p / "bundle.yaml").read_text(encoding="utf8")) or {}
    import json
    eps = json.loads((p / "episodes.json").read_text(encoding="utf8"))
    return dict(id=p.name, name=meta.get("name"), source=meta.get("source"), licence=meta.get("licence"),
                synthetic=meta.get("synthetic_parts", []), limits=meta.get("limits", []), episodes=len(eps),
                attacks=sum(1 for e in eps if e["label"] == "attack"), benign=sum(1 for e in eps if e["label"] == "benign"))


def _port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return True
    except OSError as exc:
        _port_open.last_error = f"{host}:{port} {type(exc).__name__}: {exc}"
        return False


_port_open.last_error = ""


@router.get("/agent/sources")
def sources():
    import os
    bundles = [b for b in (_bundle_info(p) for p in sorted(BUNDLES.glob("*")) if p.is_dir()) if b]
    return dict(
        range=dict(id="range", name="Kaveri range (built-in controller)", kind="simulated", active=os.environ.get("PLC_BACKEND", "builtin") != "openplc"),
        openplc=dict(id="openplc", name="Kaveri range with a real OpenPLC controller", kind="simulated plant, real PLC runtime",
                     active=os.environ.get("PLC_BACKEND", "builtin") == "openplc",
                     runtime_reachable=_port_open("127.0.0.1" if os.environ.get("PLC_BACKEND", "builtin") != "openplc" else os.environ.get("OPENPLC_HOST", "127.0.0.1"),
                                                  int(os.environ.get("OPENPLC_PORT", "1503")))),
        datasets=bundles, engine=version.engine(), probe_error=_port_open.last_error)


class ReplayIn(BaseModel):
    bundle: str
    systems: list[str] = ["A", "C", "D"]


def _work(job_id: str, path: Path, keys: list[str]):
    job = JOBS[job_id]
    try:
        llm.set_narration(False)
        rows = []
        for ep, events, tickets, site, meta in bundlemod.cases(path):
            alert = engine.build_alert(events) if events else dict(t=ep["start"], asset="", kind="other", text="No events in this window", triggered=False)
            row = dict(id=str(ep["id"]), name=ep.get("name", str(ep["id"])), label=ep["label"], attack=ep["label"] == "attack", hard=bool(ep.get("hard")),
                       events=len(events), alert=alert["text"][:160], results={})
            for k in keys:
                if not events:
                    row["results"][k] = dict(incident=False, confidence=None, empty=True)
                    continue
                try:
                    v = systems.SYSTEMS[k]["fn"](site, tickets, events, alert)
                    r = dict(incident=bool(v["incident"]), confidence=v.get("confidence"))
                    if k == "D":
                        r.update(prelim=v.get("prelim"), overturned=bool(v.get("overturned")),
                                 evidence=[dict(code=e["code"], weight=e["weight"]) for e in v.get("evidence", [])])
                    row["results"][k] = r
                except Exception as exc:
                    row["results"][k] = dict(incident=False, confidence=None, error=f"{type(exc).__name__}: {exc}"[:160])
            rows.append(row)
            with _JOB_LOCK:
                job.update(done=len(rows), rows=list(rows))
        metrics = {k: stats.metrics((r["attack"], r["results"][k]["incident"]) for r in rows if k in r["results"]) for k in keys}
        with _JOB_LOCK:
            job.update(metrics=metrics, status="done", finished=time.time())
    except Exception as exc:
        with _JOB_LOCK:
            job.update(status="error", error=f"{type(exc).__name__}: {exc}"[:300])
    finally:
        _LOCK.release()


@router.post("/agent/replay")
def start(body: ReplayIn):
    path = BUNDLES / Path(body.bundle).name
    if not path.is_dir() or bundlemod.validate(path):
        raise HTTPException(404, f"No valid bundle named {body.bundle}")
    keys = [k for k in body.systems if k in ("A", "C", "D")] or ["D"]
    if not _LOCK.acquire(blocking=False):
        raise HTTPException(409, "A replay is already running; wait for it to finish.")
    import json
    total = len(json.loads((path / "episodes.json").read_text(encoding="utf8")))
    jid = uuid.uuid4().hex[:8]
    JOBS[jid] = dict(id=jid, bundle=path.name, status="running", total=total, done=0, rows=[], engine=version.engine(), systems=keys, started=time.time())
    for old in list(JOBS)[:-8]:
        JOBS.pop(old, None)
    threading.Thread(target=_work, args=(jid, path, keys), daemon=True).start()
    return dict(id=jid, total=total)


@router.get("/agent/replay/{job_id}")
def status(job_id: str):
    j = JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "Unknown replay")
    with _JOB_LOCK:
        return dict(j)                # a snapshot: the worker keeps updating the live dict


@router.get("/agent/plc-compare")
def plc_compare():
    """Recorded run of the same scenarios on the built-in controller and on a real OpenPLC runtime (scripts/compare_plc.py)."""
    import json
    d = ROOT / "results-plc"
    if not (d / "comparison.json").exists():
        return dict(available=False, hint="Run: python scripts/compare_plc.py run --backend builtin --out results-plc/builtin; "
                                          "the same with --backend openplc; then python scripts/compare_plc.py compare results-plc")
    cmp = json.loads((d / "comparison.json").read_text(encoding="utf8"))
    tj = {b: json.loads((d / b / "trajectories.json").read_text(encoding="utf8")) for b in ("builtin", "openplc")}
    scenarios = []
    for key in cmp["builtin"]:
        truth_p = d / "builtin" / "cases" / "seed-1" / key / "truth.json"
        truth = json.loads(truth_p.read_text(encoding="utf8")) if truth_p.exists() else {}
        scenarios.append(dict(key=key, name=truth.get("name", key), attack=truth.get("attack"), description=truth.get("description", ""),
                              builtin=dict(metrics=cmp["builtin"][key], traj=tj["builtin"]["traj"][key]),
                              openplc=dict(metrics=cmp["openplc"][key], traj=tj["openplc"]["traj"][key])))
    return dict(available=True, warmup=tj["builtin"]["warmup"], horizon=tj["builtin"]["horizon"], scenarios=scenarios)
