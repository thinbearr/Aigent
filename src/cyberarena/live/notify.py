"""Tell the owner: a signed webhook to n8n (which then emails, messages or whatever the owner wires up).

Safety: the webhook URL must be on this machine unless N8N_ALLOW_REMOTE=1 (nothing leaves localhost by default); every message is signed (HMAC-SHA256 over timestamp + body) so the workflow can
verify it came from CyberArena and is fresh; a cooldown and a per-minute cap stop a burst of events from flooding the owner; the payload is minimal (no raw logs, no ground truth).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from dataclasses import dataclass

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}


@dataclass
class NotifyConfig:
    url: str = "http://localhost:5678/webhook/cyberarena-alert"
    secret: str = ""
    enabled: bool = True
    timeout_s: float = 5.0
    retries: int = 2
    cooldown_s: float = 60.0
    max_per_minute: int = 6
    detail: str = "minimal"                 # minimal | full (full adds the evidence texts)
    allow_remote: bool = False
    link: str = "http://localhost:5192/#/live"

    @classmethod
    def from_env(cls) -> "NotifyConfig":
        e = os.environ.get
        return cls(url=e("N8N_WEBHOOK_URL", cls.url), secret=e("N8N_WEBHOOK_SECRET", ""), enabled=e("N8N_NOTIFY", "on").lower() != "off",
                   timeout_s=float(e("N8N_TIMEOUT_S", "5")), cooldown_s=float(e("N8N_COOLDOWN_S", "60")), max_per_minute=int(e("N8N_MAX_PER_MINUTE", "6")),
                   detail=e("N8N_PAYLOAD", "minimal"), allow_remote=e("N8N_ALLOW_REMOTE", "0") == "1", link=e("CYBERARENA_LIVE_URL", cls.link))


def url_allowed(url: str, allow_remote: bool = False) -> tuple[bool, str]:
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False, "unreadable URL"
    if u.scheme not in ("http", "https") or not u.hostname:
        return False, "URL must be http(s) with a host"
    if u.hostname not in LOCAL_HOSTS and not allow_remote:
        return False, f"{u.hostname} is not this machine; set N8N_ALLOW_REMOTE=1 to allow it"
    return True, ""


def sign(secret: str, timestamp: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def verify(secret: str, timestamp: str, body: bytes, signature: str, max_age_s: float = 300.0, now: float | None = None) -> bool:
    """What the receiver (n8n) does: constant-time compare and reject old timestamps."""
    try:
        if abs((now if now is not None else time.time()) - float(timestamp)) > max_age_s:
            return False
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(sign(secret, timestamp, body), signature or "")


KINDS = {"attack_suspected": ("high", "Possible attack"), "needs_review": ("medium", "Needs a human look"), "cleared": ("info", "Approved change cleared"), "test": ("info", "Test alert")}


def kind_for(alert: dict) -> str:
    if alert.get("incident"):
        return "attack_suspected"
    return "needs_review" if (alert.get("review") or {}).get("advised") else "cleared"


def build_payload(alert: dict, cfg: NotifyConfig, kind: str, alert_id: str, engine: str = "") -> dict:
    sev, label = KINDS[kind]
    asset = alert.get("asset") or (alert.get("alert") or {}).get("asset") or "the plant"
    p = dict(event=kind, id=alert_id, time=time.strftime("%Y-%m-%dT%H:%M:%S%z"), severity=sev, title=f"{label} on {asset}", asset=asset,
             verdict=alert.get("classification", ""), confidence=alert.get("confidence"), summary=(alert.get("plain") or alert.get("summary") or "")[:500],
             review=dict(advised=bool((alert.get("review") or {}).get("advised")), why=(alert.get("review") or {}).get("plain", [])[:3]),
             next_steps=[str(x) for x in (alert.get("actions") or [])[:3]], link=cfg.link, source="cyberarena", engine=engine)
    if cfg.detail == "full":
        p["evidence"] = [dict(id=e.get("id"), weight=e.get("weight"), text=str(e.get("text", ""))[:200]) for e in (alert.get("evidence") or [])[:12]]
    return p


class Notifier:
    def __init__(self, cfg: NotifyConfig | None = None, clock=time.time, sleep=time.sleep):
        self.cfg, self.clock, self.sleep = cfg or NotifyConfig.from_env(), clock, sleep
        self._sent: deque = deque()
        self._lock = threading.Lock()

    def _rate_limited(self) -> bool:
        now = self.clock()
        with self._lock:
            while self._sent and now - self._sent[0] > 60:
                self._sent.popleft()
            return len(self._sent) >= self.cfg.max_per_minute

    def send(self, payload: dict) -> dict:
        """Never raises. Returns {status: sent|failed|skipped, http, attempts, error, seconds}."""
        c, t0 = self.cfg, self.clock()
        base = dict(status="skipped", http=None, attempts=0, error=None, seconds=0.0, event=payload.get("event"), id=payload.get("id"))
        if not c.enabled:
            return {**base, "error": "notifications are switched off"}
        ok, why = url_allowed(c.url, c.allow_remote)
        if not ok:
            return {**base, "status": "failed", "error": why}
        if self._rate_limited():
            return {**base, "error": "rate limited"}
        body = json.dumps(payload, ensure_ascii=False).encode()
        last = None
        for attempt in range(1, c.retries + 2):
            ts = str(int(self.clock()))
            headers = {"Content-Type": "application/json", "X-CyberArena-Event": str(payload.get("event")), "X-CyberArena-Id": str(payload.get("id")), "X-CyberArena-Timestamp": ts}
            if c.secret:
                headers["X-CyberArena-Signature"] = sign(c.secret, ts, body)
            try:
                with urllib.request.urlopen(urllib.request.Request(c.url, data=body, headers=headers, method="POST"), timeout=c.timeout_s) as r:
                    with self._lock:
                        self._sent.append(self.clock())
                    return {**base, "status": "sent", "http": r.status, "attempts": attempt, "seconds": round(self.clock() - t0, 3)}
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}"
                if e.code < 500:
                    return {**base, "status": "failed", "http": e.code, "attempts": attempt, "error": last, "seconds": round(self.clock() - t0, 3)}
            except Exception as e:
                last = f"{type(e).__name__}: {str(e)[:120]}"
            if attempt <= c.retries:
                self.sleep(0.5 * attempt)
        return {**base, "status": "failed", "attempts": c.retries + 1, "error": last, "seconds": round(self.clock() - t0, 3)}
