"""The 'Try it' demo: trigger a scenario on the live Kaveri plant from the browser, watch the plant react, and let the agent investigate the logs it produced.

Flow of one run (a background job, polled by the UI):
    prepare      reset the plant to a known state, open the plant's practice weak points, note the newest log id ("start here")
    scenario     the plant performs the scenario through its real entry points (logins, setpoint writes, work orders) and writes logs
    watching     a few more seconds of live process values, so a real controller's reaction is visible
    investigate  the agent reads ONLY the logs and tickets written since 'start here' and runs the same engine as everywhere else
The agent never sees which scenario ran or whether it is an attack; the answer key is attached to the result afterwards, for display.
Needs the plant's developer API (token stays on the server side). One run at a time.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import yaml
from pathlib import Path

from .. import bundle as bundlemod
from ..core import engine
from ..core.schema import parse_ts
from . import investigate_svc, plant_client

BUNDLES = Path(__file__).resolve().parents[3] / "bundles"
BLURBS = {
    "cybics": "A small virtual industrial testbed (a gas-pressure process). Real attack tools were run against it while its security monitor recorded everything.",
    "hygrid-ics": "A laboratory power-grid testbed. Public recording of its network traffic during normal operation and 29 kinds of attack.",
}

DEV_URL = os.getenv("DEV_URL", "http://127.0.0.1:8100/dev").rstrip("/")
DEV_TOKEN = os.getenv("DEV_TOKEN", "arena-dev-token")
router = APIRouter()
JOBS: dict[str, dict] = {}
_RUN_LOCK = threading.Lock()
_JOB_LOCK = threading.Lock()

# Plain-language cards for the plant's scenarios. kind: "normal" must NOT raise an alarm, "attack" must.
CARDS = {
    "7": dict(kind="normal", title="Planned temperature adjustment", story="A known engineer raises the tank temperature by two degrees under an approved work order.",
              tricky="To a simple alarm this looks just like an attacker changing the temperature (card: Someone forces the temperature out of range)."),
    "8": dict(kind="normal", title="Contractor support, with a ticket", story="The equipment supplier logs in remotely, with the second-step check, to look at the machine program. A work order allows it.",
              tricky="Looks like the stolen-contractor-login attack."),
    "9": dict(kind="normal", title="Approved program update", story="An engineer loads a small change into the machine controller, inside an approved work order.",
              tricky="Looks like an unapproved program change."),
    "10": dict(kind="normal", title="Operator nudges the temperature", story="The operator trims the temperature by half a degree from the control panel, as happens every shift.",
               tricky="A change to the temperature target with no work order: allowed for operators, and routine."),
    "15": dict(kind="normal", title="Approved conveyor speed-up", story="An engineer raises the bottling line speed slightly, inside an approved work order.",
               tricky="A change to the line speed looks just like someone forcing the conveyor too fast."),
    "17": dict(kind="normal", title="Approved feed pump adjustment", story="An engineer raises how fast the feed pump fills the tank, inside an approved work order.",
               tricky="Changing the pump looks just like someone shutting the pump off."),
    "18": dict(kind="normal", title="Work order in plain words, change within it", story="The work order is just a sentence: 'raise line speed to no more than 1.2 m/s for the big batch'. The engineer sets 1.1.",
               tricky="There are no structured figures to check. Only reading the sentence lets the agent confirm the change stayed inside it (turn on 'AI reads work orders')."),
    "11": dict(kind="normal", title="Safety switch off for maintenance", story="An engineer switches the safety interlock off and back on with the key switch, under a safety work order.",
               tricky="Switching a safety system off sounds alarming, but here it is permitted and temporary."),
    "1": dict(kind="attack", title="Contractor password used from outside", story="Someone logs in remotely with a contractor's reused password, with no second-step check."),
    "2": dict(kind="attack", title="Password file copied, then a script runs", story="Login details are lifted from an engineer's project file and used to connect to the machine controller."),
    "3": dict(kind="attack", title="Office network used as a stepping stone", story="An attacker moves from the office network toward the machines through a computer that sits between them."),
    "4": dict(kind="attack", title="Unapproved change to the machine program", story="A change to the controller's program is pushed with no work order."),
    "5": dict(kind="attack", title="Attack from the office all the way down", story="Remote login, then the stepping-stone computer, then a write to the machine controller."),
    "6": dict(kind="attack", title="Temperature forced out of range", story="Someone writes a temperature setting far outside the normal range, directly to the controller."),
    "6c": dict(kind="attack", title="Safety system defeated, then pushed too far", story="The safety interlock is switched off over the network, then the process is pushed past its trip limit."),
    "12": dict(kind="attack", title="Engineer changes more than the ticket allows", story="An authorised engineer has a ticket for 74 degrees and sets 93. The ticket exists, but does not cover this."),
    "14": dict(kind="attack", title="Conveyor forced far too fast", story="Someone sets the bottling line speed well above its safe limit, with no work order."),
    "16": dict(kind="attack", title="Feed pump switched off", story="Someone sets the pump that fills the tank to zero with no work order, so the tank slowly drains and production will stall."),
    "19": dict(kind="attack", title="Work order in plain words, change beyond it", story="The same sentence allows no more than 1.2 m/s. The engineer sets 1.3: still inside the machine's safe limits, but more than approved.",
               tricky=None),
    "13": dict(kind="attack", title="Someone borrows a colleague's ticket", story="A technician with no rights to the controller makes a change inside another engineer's approved time window."),
}
ORDER = ["7", "15", "17", "18", "8", "9", "10", "11", "1", "2", "3", "4", "5", "6", "14", "16", "19", "6c", "12", "13"]


def _dev(method: str, path: str, body: dict | None = None, timeout: float = 30.0):
    req = urllib.request.Request(DEV_URL + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"content-type": "application/json", "x-dev-token": DEV_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            detail = json.load(e).get("detail", e.reason)
        except Exception:
            detail = e.reason
        raise HTTPException(e.code if e.code in (400, 401, 404, 409) else 502, str(detail))
    except urllib.error.URLError as e:
        raise HTTPException(502, f"Cannot reach the plant's control API at {DEV_URL} ({e.reason}). Is the plant running?")


@router.get("/agent/demo/overview")
def overview():
    cat = {c["key"]: c for c in _dev("GET", "/scenarios")["scenarios"]}
    cards = [dict(key=k, **CARDS[k], blocked=bool(cat.get(k, {}).get("blocked_by_patched"))) for k in ORDER if k in CARDS]
    return dict(cards=cards, telemetry=_dev("GET", "/telemetry"))


@router.get("/agent/demo/telemetry")
def telemetry():
    return _dev("GET", "/telemetry", timeout=5)


class ControllerIn(BaseModel):
    backend: str


@router.post("/agent/demo/controller")
def controller(body: ControllerIn):
    if _RUN_LOCK.locked():                                  # the whole job, not just the moment the plant is running the scenario
        raise HTTPException(409, "A scenario is running; wait for it to finish before switching the controller.")
    return _dev("POST", "/controller", {"backend": body.backend})


@router.post("/agent/demo/reset")
def reset():
    """Put the plant back to a clean, normal state (the same reset every run starts with)."""
    if _RUN_LOCK.locked():
        raise HTTPException(409, "A scenario is running; wait for it to finish.")
    _dev("POST", "/reset")
    _dev("POST", "/preset", {"preset": "all_vulnerable"})
    return _dev("GET", "/telemetry")


class RunIn(BaseModel):
    key: str
    pace: str = "watch"        # watch (realistic timing) | quick
    critic: bool = True
    read_tickets: bool = True    # let the AI read free-text work orders (no effect without OPENAI_API_KEY or when tickets have structured values)


def _log_view(events: list[dict], limit: int = 80) -> list[dict]:
    """The raw log lines the plant wrote, reduced to what a person can read: when, where, what, who, result."""
    out = []
    for e in events[:limit]:
        d = e.get("detail") or {}
        bits = []
        if d.get("tag"):
            bits.append(f"{d['tag']}: {d.get('old', '?')} -> {d.get('new', d.get('requested', '?'))}")
        for k in ("error", "method", "cause", "number", "rule", "param"):
            if d.get(k) not in (None, ""):
                bits.append(f"{k}: {d[k]}")
        out.append(dict(id=e["id"], time=str(e["ts"])[11:19], where=e["host"], what=str(e["event_type"]).replace("_", " "), who=e.get("actor") or "",
                        from_ip=e.get("src_ip") or "", result=e.get("outcome") or "", severity=e.get("severity") or "", note="; ".join(bits)[:140]))
    return out


def _sample(job: dict, t0: float):
    try:
        t = _dev("GET", "/telemetry", timeout=4)
    except Exception:
        return
    with _JOB_LOCK:
        job["samples"].append(dict(t=round(time.time() - t0, 1), **{k: t[k] for k in (
            "temperature", "heater_out", "temp_sp", "sis_tripped", "sis_bypass", "pressure", "level", "conveyor_speed", "conveyor_sp",
            "motor_current", "pump_run", "pump_speed_sp")}))
        job["controller"] = t["controller"]


def _work(job: dict):
    t0 = time.time()
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            _sample(job, t0)
            stop.wait(1.0)

    def stage(name, text):
        with _JOB_LOCK:
            job.update(stage=name, stage_text=text)
            job["stages"].append(dict(stage=name, text=text, t=round(time.time() - t0, 1)))

    try:
        stage("prepare", "Resetting the plant to a clean starting point")
        _dev("POST", "/reset")
        _dev("POST", "/preset", {"preset": "all_vulnerable"})
        start_id = _dev("GET", "/telemetry")["last_event_id"]
        job["start_id"] = start_id
        threading.Thread(target=sampler, daemon=True).start()
        time.sleep(1.5)
        stage("scenario", "The scenario is happening on the plant")
        ran = _dev("POST", "/scenarios/run", {"key": job["key"], "fast": job["pace"] == "quick"}, timeout=180)
        job["scenario_steps"] = [s.get("action") for s in ran.get("steps", [])]
        job["events_written"] = ran.get("events_generated")
        stage("watching", "Watching how the plant reacts")
        time.sleep(4 if job["pace"] == "quick" else 20)
        stop.set()
        stage("investigate", "The agent is reading the logs written since the scenario began")
        try:
            job["logs"] = _log_view(plant_client.fetch_events(start_id))
        except Exception:
            job["logs"] = []
        res = investigate_svc.investigate(since_id=start_id, critic=job["critic"], read_tickets=job.get("read_tickets", False))
        card = CARDS[job["key"]]
        flagged = bool(res.get("incident"))
        job["result"] = res
        job["truth"] = dict(kind=card["kind"], title=card["title"], is_attack=card["kind"] == "attack", flagged=flagged,
                            correct=flagged == (card["kind"] == "attack"))
        stage("done", "Finished")
        job["status"] = "done"
    except HTTPException as e:
        job.update(status="error", error=str(e.detail))
    except Exception as e:
        job.update(status="error", error=f"{type(e).__name__}: {e}"[:300])
    finally:
        stop.set()
        job["finished"] = time.time()
        _RUN_LOCK.release()


@router.post("/agent/demo/run")
def run(body: RunIn):
    if body.key not in CARDS:
        raise HTTPException(404, "Unknown scenario")
    if body.pace not in ("watch", "quick"):
        raise HTTPException(400, "pace must be 'watch' or 'quick'")
    if not _RUN_LOCK.acquire(blocking=False):
        raise HTTPException(409, "A scenario is already running. Wait for it to finish.")
    jid = uuid.uuid4().hex[:8]
    job = dict(id=jid, key=body.key, pace=body.pace, critic=body.critic, read_tickets=body.read_tickets, status="running", stage="prepare", stage_text="Starting", stages=[], samples=[],
               scenario_steps=[], result=None, truth=None, error=None, controller=None, started=time.time())
    JOBS[jid] = job
    for old in list(JOBS)[:-6]:
        JOBS.pop(old, None)
    threading.Thread(target=_work, args=(job,), daemon=True).start()
    return dict(id=jid)


# ---------------------------------------------------------------- replay of a real recording
_BCACHE: dict = {}                        # the one most recently used bundle (HyGrid is ~50 MB of log lines)


def _bundle(bid: str):
    if bid not in _BCACHE:
        _BCACHE.clear()
        _BCACHE[bid] = bundlemod.load(BUNDLES / bid)
    return _BCACHE[bid]


@router.get("/agent/demo/recordings")
def recordings():
    out = []
    for p in sorted(BUNDLES.glob("*")):
        if not p.is_dir() or bundlemod.validate(p):
            continue
        meta = yaml.safe_load((p / "bundle.yaml").read_text(encoding="utf8")) or {}
        eps = json.loads((p / "episodes.json").read_text(encoding="utf8"))
        out.append(dict(id=p.name, name=meta.get("name", p.name), blurb=BLURBS.get(p.name, meta.get("source", "")), licence=meta.get("licence", ""),
                        synthetic=meta.get("synthetic_parts", []), limits=meta.get("limits", []),
                        windows=[dict(id=str(e["id"]), name=e.get("name", str(e["id"])),
                                      minutes=round((parse_ts(e["end"]) - parse_ts(e["start"])).total_seconds() / 60, 1)) for e in eps]))
    return dict(recordings=out)


def _display(events: list[dict], cap: int = 60) -> list[dict]:
    """Which recorded events to scroll past on screen (the agent always reads all of them)."""
    if len(events) <= cap:
        return events
    keep = [e for e in events if not e["attrs"].get("baseline", False)][: cap // 2]
    rest = [e for e in events if e not in keep]
    step = max(1, len(rest) // (cap - len(keep)))
    return sorted(keep + rest[::step][: cap - len(keep)], key=lambda e: e["t"])


def _line(i: int, e: dict) -> dict:
    return dict(id=i, time=str(e["t"])[11:19], where=e["asset"], what=str(e["kind"]).replace("_", " "), who=e.get("user") or "", from_ip=e.get("src") or "",
                result="blocked" if e["attrs"].get("blocked") else "", severity="", note=str(e["detail"])[:140])


def _alert_dict(run, alert: dict) -> dict:
    r = run.report
    return dict(alert=alert["text"], asset=alert["asset"], t=alert["t"], classification=r["classification"], incident=r["incident"], confidence=r["confidence"],
                summary=r["summary"], tool_calls=r["tool_calls"], critic_enabled=r["critic_enabled"], affected_assets=r["affected_assets"],
                evidence=[dict(id=e["id"], code=e["code"], weight=e["weight"], kind=e["source"], text=e["text"], events=e["events"]) for e in r["evidence"]],
                alternatives=[dict(id=a["id"], label=a["name"], outcome=a["outcome"]) for a in r["alternatives"]],
                timeline=[dict(t=tl["t"], asset=tl["asset"], text=tl["text"], evidence=tl["evidence"]) for tl in r["timeline"]],
                actions=r["actions"], impact=r["impact"])


class RecIn(BaseModel):
    bundle: str
    window: str
    pace: str = "watch"


def _work_replay(job: dict):
    t0 = time.time()

    def stage(name, text):
        with _JOB_LOCK:
            job.update(stage=name, stage_text=text)
            job["stages"].append(dict(stage=name, text=text, t=round(time.time() - t0, 1)))

    try:
        stage("loading", "Loading the recording")
        meta, site, raws, tickets, episodes = _bundle(job["bundle"])
        ep = next(e for e in episodes if str(e["id"]) == job["window"])
        a, b = parse_ts(ep["start"]), parse_ts(ep["end"])
        events = engine.normalise(site, [r for r in raws if a <= r.ts <= b])
        events.sort(key=lambda e: e["t"])
        job["source"] = dict(name=meta.get("name"), source=meta.get("source"), licence=meta.get("licence"), synthetic=meta.get("synthetic_parts", []),
                             limits=meta.get("limits", []), window=ep.get("name"))
        job["total_events"] = len(events)
        stage("playing", "Replaying the recorded logs")
        shown = _display(events)
        total_s = 5.0 if job["pace"] == "quick" else 18.0
        gap = min(1.2, total_s / max(1, len(shown)))
        for i, e in enumerate(shown, 1):
            with _JOB_LOCK:
                job["logs"].append(_line(i, e))
            time.sleep(gap)
        time.sleep(1.0)
        stage("investigate", "The agent is reading the recorded logs")
        if events:
            alert = engine.build_alert(events)
            from ..hybrid import investigate_run
            run = investigate_run(site, tickets, events, critic=job["critic"], alert=alert, run_id="R01")
            from ..hybrid import assist
            from ..hybrid.config import HybridConfig
            al = _alert_dict(run, alert)
            assist.attach(al, HybridConfig.from_env(), ticket_has_text=any(t.valid and t.description for t in tickets.tickets))
            res = dict(triggered=1 if alert["triggered"] else 0, incident=bool(run.report["incident"]), alerts=[al])
        else:
            res = dict(triggered=0, incident=False, alerts=[])
        flagged = res["incident"]
        job["result"] = res
        job["truth"] = dict(kind="attack" if ep["label"] == "attack" else "normal", title=ep.get("name", str(ep["id"])), is_attack=ep["label"] == "attack",
                            flagged=flagged, correct=flagged == (ep["label"] == "attack"), note=ep.get("notes") or "")
        stage("done", "Finished")
        job["status"] = "done"
    except Exception as e:
        job.update(status="error", error=f"{type(e).__name__}: {e}"[:300])
    finally:
        job["finished"] = time.time()
        _RUN_LOCK.release()


@router.post("/agent/demo/replay")
def replay(body: RecIn):
    path = BUNDLES / Path(body.bundle).name
    if not path.is_dir() or bundlemod.validate(path):
        raise HTTPException(404, "Unknown recording")
    ids = {str(e["id"]) for e in json.loads((path / "episodes.json").read_text(encoding="utf8"))}
    if body.window not in ids:
        raise HTTPException(404, "Unknown window in that recording")
    if body.pace not in ("watch", "quick"):
        raise HTTPException(400, "pace must be 'watch' or 'quick'")
    if not _RUN_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Something is already running. Wait for it to finish.")
    jid = uuid.uuid4().hex[:8]
    job = dict(id=jid, kind="replay", bundle=path.name, window=body.window, pace=body.pace, critic=True, status="running", stage="loading", stage_text="Starting",
               stages=[], samples=[], logs=[], scenario_steps=[], result=None, truth=None, error=None, controller=None, source=None, started=time.time())
    JOBS[jid] = job
    for old in list(JOBS)[:-6]:
        JOBS.pop(old, None)
    threading.Thread(target=_work_replay, args=(job,), daemon=True).start()
    return dict(id=jid)


@router.get("/agent/demo/jobs/{job_id}")
def job(job_id: str):
    j = JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "Unknown run")
    with _JOB_LOCK:
        out = dict(j)
        out["samples"] = list(j["samples"])
        out["stages"] = list(j["stages"])
        out["logs"] = list(j.get("logs", []))
    return out
