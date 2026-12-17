"""Against a REAL n8n (docker-compose.n8n.yml + scripts/n8n_setup.sh). Skipped automatically when n8n or MailHog is not running.

Verified by hand on 2026-12-17 against n8n 3.6.5: signed message accepted, email in MailHog, acknowledgement returned; unsigned and stale messages rejected.
"""
import json
import time
import urllib.error
import urllib.request

import pytest

from cyberarena.live import notify

N8N, MAIL = "http://localhost:5678", "http://localhost:8025"
SECRET = "cyberarena-local-demo"


def _up(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not (_up(N8N + "/healthz/readiness") and _up(MAIL + "/api/v2/messages")), reason="real n8n + MailHog are not running")


def _mails() -> list[dict]:
    with urllib.request.urlopen(MAIL + "/api/v2/messages", timeout=5) as r:
        return json.load(r)["items"]


def _post(body: bytes, headers: dict) -> int:
    req = urllib.request.Request(N8N + "/webhook/cyberarena-alert", data=body, headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def _payload(i: str) -> dict:
    cfg = notify.NotifyConfig(secret=SECRET)
    return notify.build_payload(dict(incident=True, classification="Incident", confidence=0.9, asset="plc-01", plain="real-n8n test " + i), cfg, "attack_suspected", i)


def test_signed_message_is_accepted_and_emailed():
    n = len(_mails())
    res = notify.Notifier(notify.NotifyConfig(secret=SECRET)).send(_payload("REAL-1"))
    assert res["status"] == "sent" and res["http"] == 200
    time.sleep(2)
    mails = _mails()
    assert len(mails) == n + 1
    assert "[CyberArena] Possible attack on plc-01" in mails[0]["Content"]["Headers"]["Subject"]


def test_unsigned_and_stale_and_tampered_messages_are_rejected():
    n = len(_mails())
    body = json.dumps(_payload("REAL-2")).encode()
    assert _post(body, {}) >= 400                                                                           # no signature
    old = str(int(time.time()) - 3600)
    assert _post(body, {"X-CyberArena-Timestamp": old, "X-CyberArena-Signature": notify.sign(SECRET, old, body)}) >= 400   # validly signed but stale
    ts = str(int(time.time()))
    assert _post(body + b" ", {"X-CyberArena-Timestamp": ts, "X-CyberArena-Signature": notify.sign(SECRET, ts, body)}) >= 400  # body changed after signing
    time.sleep(1)
    assert len(_mails()) == n
