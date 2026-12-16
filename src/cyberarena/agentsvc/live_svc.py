"""HTTP surface of the live monitor: status, the live log feed, alert details, settings, a test alert, "make something happen" on the plant, and n8n's confirmation callback."""
from __future__ import annotations

import hmac
import os
import threading
import time
from collections import deque

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from ..core import site as sitemod, version
from ..live import monitor as mon, notify
from . import demo_svc, investigate_svc, plant_client

router = APIRouter()
_MON: mon.LiveMonitor | None = None
_LOCK = threading.Lock()
_ACKS: deque = deque(maxlen=30)


def monitor() -> mon.LiveMonitor:
    global _MON
    with _LOCK:
        if _MON is None:
            _MON = mon.LiveMonitor(site=sitemod.load(str(investigate_svc.SITE_YAML)), fetch_events=plant_client.fetch_events,
                                   fetch_count=lambda: int(plant_client.plant_health().get("event_count", 0)), fetch_tickets=plant_client.fetch_tickets,
                                   notifier=notify.Notifier(notify.NotifyConfig.from_env()), cfg=mon.MonitorConfig.from_env(),
                                   pause_when=lambda: demo_svc._RUN_LOCK.locked(), engine_name=version.engine())
        return _MON


def autostart():
    """Called when the agent service starts (LIVE_MONITOR=on): the process is always watching, and quiet while the plant is normal."""
    if os.environ.get("LIVE_MONITOR", "off").lower() == "on":
        monitor().start()


@router.get("/agent/live/status")
def status():
    m = monitor()
    s = m.snapshot()
    s["acks"] = list(_ACKS)
    s["plant"] = dict(url=plant_client.plant_url(), error=s["stats"]["last_error"])
    return s


@router.post("/agent/live/start")
def start():
    monitor().start()
    return status()


@router.post("/agent/live/stop")
def stop():
    monitor().stop()
    return status()


@router.get("/agent/live/feed")
def feed(since: int = 0, limit: int = 60):
    return dict(lines=monitor().feed_since(since, min(max(limit, 1), 200)))


@router.get("/agent/live/alerts/{alert_id}")
def alert_detail(alert_id: str):
    a = monitor().alert(alert_id)
    if not a:
        raise HTTPException(404, "Unknown alert")
    return a


class ConfigIn(BaseModel):
    notify_cleared: bool | None = None          # also tell the owner about approved changes that were cleared
    read_tickets: bool | None = None            # let the AI read free-text work orders during automatic checks


@router.post("/agent/live/config")
def config(body: ConfigIn):
    m = monitor()
    if body.notify_cleared is not None:
        m.cfg.notify_cleared = body.notify_cleared
    if body.read_tickets is not None:
        m.cfg.read_tickets = body.read_tickets
    return status()


@router.post("/agent/live/test-notify")
def test_notify():
    """Send a clearly labelled test message to n8n, to check the wiring without waiting for an event."""
    m = monitor()
    payload = notify.build_payload(dict(incident=False, classification="Test", confidence=0.0, asset="plant", plain="This is a test message from CyberArena. If you can read it, n8n is connected.",
                                        review=dict(advised=False, plain=[]), actions=[]), m.notifier.cfg, "test", f"T-{int(time.time()) % 100000}", m.engine_name)
    res = m.notifier.send(payload)
    m.log("notify" if res["status"] == "sent" else "warn", "Test message " + ("sent to n8n." if res["status"] == "sent" else f"not delivered ({res.get('error')})."))
    return dict(result=res, payload=payload)


class TriggerIn(BaseModel):
    key: str


@router.post("/agent/live/trigger")
def trigger(body: TriggerIn):
    """Make something happen on the live plant (one of the demo scenarios). The monitor is NOT told: it has to notice by itself."""
    if body.key not in demo_svc.CARDS:
        raise HTTPException(404, "Unknown scenario")
    if demo_svc._RUN_LOCK.locked():
        raise HTTPException(409, "A run from the See it work page is in progress; wait for it to finish.")

    def go():
        try:
            demo_svc._dev("POST", "/scenarios/run", {"key": body.key, "fast": False}, timeout=180)
        except Exception as exc:
            monitor().log("warn", f"The scenario could not run: {getattr(exc, 'detail', exc)}")
    threading.Thread(target=go, daemon=True).start()
    monitor().log("info", f"Started on the plant: {demo_svc.CARDS[body.key]['title']}. The monitor has not been told.")
    return dict(started=True, title=demo_svc.CARDS[body.key]["title"])


class AckIn(BaseModel):
    id: str = ""
    message: str = ""
    channel: str = ""


@router.post("/agent/live/ack")
def ack(body: AckIn, x_cyberarena_ack: str | None = Header(default=None)):
    """n8n calls this once it has processed an alert, so the website can show the round trip. Protected by the shared secret when one is set."""
    secret = notify.NotifyConfig.from_env().secret
    if secret and not hmac.compare_digest(x_cyberarena_ack or "", secret):
        raise HTTPException(401, "Bad or missing acknowledgement secret")
    row = dict(t=time.strftime("%H:%M:%S"), id=body.id[:40], message=body.message[:600], channel=body.channel[:40])
    _ACKS.appendleft(row)
    a = monitor().alert(body.id)
    if a:
        a["notify"] = dict(a.get("notify") or {}, acknowledged=True, channel=row["channel"])
    monitor().log("notify", f"n8n confirmed it handled {body.id or 'a message'}" + (f" ({body.channel})" if body.channel else "") + ".")
    return dict(ok=True)
