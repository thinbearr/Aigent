"""The live monitor: watch the plant's log stream; do nothing while it is normal; when a trigger fires, wait for the burst to settle, investigate it automatically with the same engine as
everywhere else, and tell the owner (through the notifier). Read-only: it only ever reads logs and tickets.

What triggers an investigation: any log line the detection rules would flag (a controller change, a safety-system change, an outside login, a scan, a detector alert...) and any process alarm
(a value crossing its alarm limit). Most triggers are approved maintenance; those are investigated, cleared, and (by default) not sent to the owner.
"""
from __future__ import annotations

import csv
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .. import adapters
from ..core import engine, investigate
from ..core.result_shape import shape
from ..core.schema import RawEvent, parse_ts
from ..core.tickets import TicketStore
from ..hybrid.config import HybridConfig
from . import notify


@dataclass
class MonitorConfig:
    poll_s: float = 2.0
    settle_s: float = 6.0            # wait this long after the last trigger of a burst before investigating it
    lookback_s: int = 300            # context before the first trigger that goes into the investigation
    tail_s: int = 60
    gap_s: int = 300                 # triggers closer than this belong to one incident
    buffer_s: int = 1800
    cooldown_s: float = 60.0         # an identical verdict on the same asset inside this window is not sent twice
    notify_cleared: bool = False
    read_tickets: bool = True
    critic: bool = True
    max_alerts: int = 40

    @classmethod
    def from_env(cls):
        import os
        e = os.environ.get
        return cls(poll_s=float(e("LIVE_POLL_S", "2")), settle_s=float(e("LIVE_SETTLE_S", "6")), cooldown_s=float(e("N8N_COOLDOWN_S", "60")),
                   notify_cleared=e("LIVE_NOTIFY_CLEARED", "off").lower() == "on")


def is_trigger(e: dict) -> bool:
    if investigate.rule_based([e]) is not None:
        return True
    return e["kind"] == "process_state" and bool(e["attrs"].get("beyond"))


def to_raw(r: dict) -> RawEvent:
    return RawEvent(ts=parse_ts(r["ts"]), host=r["host"], event_type=r["event_type"], source=r.get("source", ""), actor=r.get("actor"), src_ip=r.get("src_ip"),
                    dst_ip=r.get("dst_ip"), protocol=r.get("protocol"), outcome=r.get("outcome") or "success", severity=r.get("severity") or "info",
                    detail=r.get("detail") or {}, uid=f"EV-{r['id']}")


def display_line(r: dict, trigger: bool = False) -> dict:
    d = r.get("detail") or {}
    bits = []
    if d.get("tag"):
        bits.append(f"{d['tag']}: {d.get('old', '?')} -> {d.get('new', d.get('requested', '?'))}")
    for k in ("error", "method", "cause", "number", "rule", "param", "note"):
        if d.get(k) not in (None, "") and k != "note":
            bits.append(f"{k}: {d[k]}")
    return dict(id=r["id"], time=str(r["ts"])[11:19], where=r["host"], what=str(r["event_type"]).replace("_", " "), who=r.get("actor") or "", from_ip=r.get("src_ip") or "",
                result=r.get("outcome") or "", note="; ".join(bits)[:140], trigger=trigger)


TICKET_COLS = ["ticket", "asset", "assigned_to", "requested_by", "approved_by", "start", "end", "change_type", "status", "description", "approved_values"]


def tickets_from_plant(raw: list[dict]) -> TicketStore:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "tickets.csv"
        with open(p, "w", newline="", encoding="utf8") as f:
            w = csv.writer(f)
            w.writerow(TICKET_COLS)
            for t in raw:
                w.writerow([t.get(c, "") or "" for c in TICKET_COLS])
        return adapters.load_tickets(str(p))


class LiveMonitor:
    def __init__(self, *, site, fetch_events: Callable, fetch_count: Callable, fetch_tickets: Callable, notifier: notify.Notifier | None = None,
                 cfg: MonitorConfig | None = None, ai_cfg=None, pause_when: Callable[[], bool] | None = None, clock=time.time, async_notify: bool = True, engine_name: str = ""):
        self.site, self.fetch_events, self.fetch_count, self.fetch_tickets = site, fetch_events, fetch_count, fetch_tickets
        self.notifier = notifier or notify.Notifier()
        self.cfg, self.pause_when, self.clock, self.async_notify, self.engine_name = cfg or MonitorConfig.from_env(), pause_when, clock, async_notify, engine_name
        from ..hybrid.config import HybridConfig
        self._ai_cfg = ai_cfg                                   # None = follow the dual-mode switch (read the environment on every use)
        self.lock = threading.RLock()
        self._stop, self._thread = threading.Event(), None
        self.cursor, self._count = 0, 0
        self.buffer: list[dict] = []
        self.pending: dict[str, float] = {}                  # trigger event id -> wall time it arrived
        self.handled: set[str] = set()
        self.feed: deque = deque(maxlen=200)
        self.alerts: deque = deque(maxlen=self.cfg.max_alerts)
        self.activity: deque = deque(maxlen=80)
        self._last_sent: dict = {}
        self.stats = dict(running=False, polls=0, events_seen=0, triggers=0, investigations=0, alerts_sent=0, last_poll=None, last_event=None, last_error=None, started=None, resets=0)
        self._n = 0
        self._from_now = False                       # start() sets this: skip the plant's history and watch only what happens from now on
        self._covered_until: float | None = None     # end of the last investigated window: later windows never reach back before it (each event is investigated once)

    # ------------------------------------------------------------------ helpers
    def log(self, kind: str, text: str):
        with self.lock:
            self.activity.appendleft(dict(t=time.strftime("%H:%M:%S", time.localtime(self.clock())), kind=kind, text=text))

    def _reset(self, why: str):
        self.cursor, self._count, self._covered_until = 0, 0, None
        self.buffer.clear(); self.pending.clear(); self.handled.clear()
        self.stats["resets"] += 1
        self.log("info", why)

    # ------------------------------------------------------------------ one step (the thread calls this every poll_s; tests call it directly)
    def tick(self):
        now = self.clock()
        with self.lock:
            self.stats["polls"] += 1
            self.stats["last_poll"] = now
        count = self.fetch_count()
        if self._from_now:
            self.cursor, self._count, self._from_now = count, count, False
            self.log("info", f"Watching from now: the {count} log lines already there are not re-checked.")
            return
        if count < self._count:
            with self.lock:
                self._reset("The plant was reset: starting the watch again from its first log line.")
        self._count = count
        raw = self.fetch_events(self.cursor)
        if raw:
            norm = engine.normalise(self.site, [to_raw(r) for r in raw])
            trig_ids = set()
            with self.lock:
                for e in norm:
                    if is_trigger(e):
                        trig_ids.add(e["id"])
                        self.pending[e["id"]] = now
                        self.stats["triggers"] += 1
                for r in raw:
                    self.feed.append(display_line(r, f"EV-{r['id']}" in trig_ids))
                    self.cursor = max(self.cursor, r["id"])
                self.buffer.extend(norm)
                self.stats["events_seen"] += len(raw)
                self.stats["last_event"] = now
                latest = parse_ts(self.buffer[-1]["t"]) if self.buffer else None
                if latest:
                    self.buffer = [e for e in self.buffer if (latest - parse_ts(e["t"])).total_seconds() <= self.cfg.buffer_s]
            if trig_ids:
                self.log("trigger", f"{len(trig_ids)} log line(s) look worth checking: waiting {self.cfg.settle_s:g}s to see if more arrive.")
        self._process(now)

    def _clusters(self) -> list[list[dict]]:
        by_id = {e["id"]: e for e in self.buffer}
        trig = sorted((by_id[i] for i in self.pending if i in by_id), key=lambda e: e["t"])
        out: list[list[dict]] = []
        for e in trig:
            if out and (parse_ts(e["t"]) - parse_ts(out[-1][-1]["t"])).total_seconds() <= self.cfg.gap_s:
                out[-1].append(e)
            else:
                out.append([e])
        return out

    def _process(self, now: float):
        for c in self._clusters():
            if now - max(self.pending[e["id"]] for e in c) < self.cfg.settle_s:
                continue                                                                  # the burst may not be over yet
            ids = [e["id"] for e in c]
            for i in ids:
                self.pending.pop(i, None); self.handled.add(i)
            if self.pause_when and self.pause_when():
                self.log("info", "A demo run on the See it work page is in progress: its activity is not alerted from here.")
                continue
            try:
                self._investigate(c)
            except Exception as exc:
                self.stats["last_error"] = f"{type(exc).__name__}: {exc}"
                self.log("warn", f"Investigation failed: {exc}")

    def _investigate(self, cluster: list[dict]):
        from ..hybrid import assist, ticket_reader
        first, last = parse_ts(cluster[0]["t"]), parse_ts(cluster[-1]["t"])
        lo = first.timestamp() - self.cfg.lookback_s
        if self._covered_until is not None:
            lo = max(lo, self._covered_until + 1e-6)                                          # never re-use events that an earlier investigation already covered
        with self.lock:
            win = [e for e in self.buffer if lo <= parse_ts(e["t"]).timestamp() <= last.timestamp() + self.cfg.tail_s]
        if win:
            self._covered_until = max(parse_ts(e["t"]).timestamp() for e in win)
        tickets = tickets_from_plant(self.fetch_tickets())
        reading = ticket_reader.enrich_tickets(self.site, tickets, self.ai_cfg) if self.cfg.read_tickets else []
        al = engine.build_alert(win)
        with self.lock:
            self._n += 1
            n = self._n
        aid = f"L-{n:04d}"
        from ..hybrid import investigate_run                 # LangGraph, in whichever mode the dual-mode switch says
        run = investigate_run(self.site, tickets, win, critic=self.cfg.critic, alert=al, run_id=aid, cfg=self.ai_cfg)
        a = shape(run, n, dict(alert=al, events=win, hits=len(cluster)))
        has_text = any(t.valid and t.description for t in tickets.tickets)
        unread = bool(reading) and any(not r["applied"] and r["skipped"] != "already has structured values" and ticket_reader._has_number(r["text"]) for r in reading)
        assist.attach(a, self.ai_cfg, ticket_has_text=has_text, ticket_unread=unread)
        kind = notify.kind_for(a)
        # tell the owner where the CHANGE happened (the controller), not just which machine logged the first suspicious line (e.g. a firewall)
        cfg_assets = [e["asset"] for e in win if e["kind"] == "config" and not e["attrs"].get("baseline") and not e["attrs"].get("blocked")]
        a["asset"] = (cfg_assets[-1] if cfg_assets else None) or (a["affected_assets"][-1] if a.get("affected_assets") else None) or a["alert"]["asset"]
        changed = tuple(sorted({str(e["attrs"].get("param")) for e in win if e["kind"] == "config" and not e["attrs"].get("baseline") and e["attrs"].get("param")}))
        key = (a["asset"], a["incident"], changed, tuple(sorted({e["code"] for e in a["evidence"] if e["weight"] > 0}))[:4])      # what changed + the kinds of evidence, not how many lines
        rec = dict(id=aid, detected_at=time.strftime("%H:%M:%S", time.localtime(self.clock())), kind=kind, verdict=a["classification"], incident=a["incident"], confidence=a["confidence"],
                   asset=a["asset"], plain=a.get("plain", ""), review=a.get("review"), triggers=len(cluster), events=len(win), notify=dict(status="pending"), alert=a,
                   ticket_reading=[r for r in reading if r["applied"]])
        with self.lock:
            self.stats["investigations"] += 1
            self.alerts.appendleft(rec)
        self.log("alert", f"{aid}: {a['classification']} on {rec['asset']} ({round(100 * (a['confidence'] or 0))}% sure).")
        if kind == "cleared" and not self.cfg.notify_cleared:
            rec["notify"] = dict(status="skipped", error="cleared change: not sent (the owner has not asked for these)")
            return
        last_sent = self._last_sent.get(key)
        if last_sent is not None and self.clock() - last_sent < self.cfg.cooldown_s:
            rec["notify"] = dict(status="skipped", error="same verdict on the same asset was just sent")
            return
        self._last_sent[key] = self.clock()
        payload = notify.build_payload(a, self.notifier.cfg, kind, aid, self.engine_name)
        if self.async_notify:
            threading.Thread(target=self._send, args=(rec, payload), daemon=True).start()
        else:
            self._send(rec, payload)

    def _send(self, rec: dict, payload: dict):
        res = self.notifier.send(payload)
        with self.lock:
            rec["notify"] = res
            if res["status"] == "sent":
                self.stats["alerts_sent"] += 1
        self.log("notify" if res["status"] == "sent" else "warn", f"{rec['id']}: " + ("sent to n8n." if res["status"] == "sent" else f"not delivered ({res.get('error')})."))

    # ------------------------------------------------------------------ thread
    @property
    def ai_cfg(self):
        return self._ai_cfg or HybridConfig.from_env()

    def start(self, from_now: bool = True):
        if self._thread and self._thread.is_alive():
            return
        self._from_now = from_now
        self._stop.clear()
        self.stats.update(running=True, started=time.time())
        self.log("info", "Watching the plant's log stream.")
        self._thread = threading.Thread(target=self._loop, daemon=True, name="live-monitor")
        self._thread.start()

    def stop(self):
        self._stop.set()
        self.stats["running"] = False
        self.log("info", "Stopped watching.")

    def _loop(self):
        wait = self.cfg.poll_s
        while not self._stop.is_set():
            try:
                self.tick()
                self.stats["last_error"] = None
                wait = self.cfg.poll_s
            except Exception as exc:
                self.stats["last_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
                wait = min(15.0, wait * 1.7)                                              # back off while the plant is unreachable
            self._stop.wait(wait)
        self.stats["running"] = False

    # ------------------------------------------------------------------ views for the API
    def snapshot(self, include_alert_detail: bool = False) -> dict:
        with self.lock:
            alerts = [a if include_alert_detail else {k: v for k, v in a.items() if k != "alert"} for a in self.alerts]
            return dict(stats=dict(self.stats), config=dict(poll_s=self.cfg.poll_s, settle_s=self.cfg.settle_s, notify_cleared=self.cfg.notify_cleared, read_tickets=self.cfg.read_tickets,
                                   cooldown_s=self.cfg.cooldown_s), pending=len(self.pending), alerts=alerts, activity=list(self.activity), engine=self.engine_name,
                        notifier=dict(enabled=self.notifier.cfg.enabled, host=_host(self.notifier.cfg.url), signed=bool(self.notifier.cfg.secret), detail=self.notifier.cfg.detail))

    def feed_since(self, since: int = 0, limit: int = 60) -> list[dict]:
        with self.lock:
            return [x for x in self.feed if x["id"] > since][-limit:]

    def alert(self, aid: str) -> dict | None:
        with self.lock:
            return next((a for a in self.alerts if a["id"] == aid), None)


def _host(url: str) -> str:
    from urllib.parse import urlparse
    try:
        u = urlparse(url)
        return f"{u.hostname}:{u.port}" if u.port else str(u.hostname)
    except ValueError:
        return ""
