"""n8n notifier: signed, local-only, retrying, rate-limited. Uses a real HTTP server on localhost (no n8n needed)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from cyberarena.live import notify

SECRET = "s3cret"


class Receiver:
    def __init__(self, statuses=(200,)):
        outer = self
        self.got, self.statuses = [], list(statuses)

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                outer.got.append(({k.lower(): v for k, v in self.headers.items()}, body))
                code = outer.statuses.pop(0) if len(outer.statuses) > 1 else outer.statuses[0]
                self.send_response(code); self.end_headers(); self.wfile.write(b"{}")

            def log_message(self, *a):
                pass
        self.srv = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/webhook/x"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


@pytest.fixture
def rx():
    r = Receiver()
    yield r
    r.close()


ALERT = dict(incident=True, classification="Security incident", confidence=0.83, asset="plc-01", plain="The agent thinks this is an attack.", actions=["Check the ticket", "Call the engineer"],
             review=dict(advised=False, plain=[]), evidence=[dict(id="E-01", weight=1.5, text="a change")])


def test_message_is_signed_and_verifiable(rx):
    n = notify.Notifier(notify.NotifyConfig(url=rx.url, secret=SECRET, retries=0))
    res = n.send(notify.build_payload(ALERT, n.cfg, "attack_suspected", "L-0001", "v7"))
    assert res["status"] == "sent" and res["http"] == 200
    headers, body = rx.got[0]
    assert notify.verify(SECRET, headers["x-cyberarena-timestamp"], body, headers["x-cyberarena-signature"])
    assert not notify.verify("wrong", headers["x-cyberarena-timestamp"], body, headers["x-cyberarena-signature"])
    assert not notify.verify(SECRET, headers["x-cyberarena-timestamp"], body + b" ", headers["x-cyberarena-signature"])           # tampered body
    assert not notify.verify(SECRET, "1", body, headers["x-cyberarena-signature"])                                               # stale timestamp (replay)
    p = json.loads(body)
    assert p["event"] == "attack_suspected" and p["severity"] == "high" and p["title"] == "Possible attack on plc-01" and "evidence" not in p


def test_remote_urls_are_refused_unless_allowed():
    n = notify.Notifier(notify.NotifyConfig(url="http://hooks.example.com/x"))
    r = n.send(dict(event="test", id="1"))
    assert r["status"] == "failed" and "not this machine" in r["error"]
    assert notify.url_allowed("http://hooks.example.com/x", allow_remote=True)[0]
    assert not notify.url_allowed("file:///etc/passwd")[0] and not notify.url_allowed("not a url")[0]


def test_payload_never_carries_logs_or_truth_and_full_adds_evidence_only():
    cfg = notify.NotifyConfig(detail="full")
    p = notify.build_payload(dict(ALERT, scenario="attack", ground_truth=True), cfg, "attack_suspected", "L-1")
    assert "scenario" not in p and "ground_truth" not in p and p["evidence"][0]["id"] == "E-01"


def test_retries_on_server_error_but_not_on_client_error():
    r = Receiver(statuses=(500, 200))
    try:
        n = notify.Notifier(notify.NotifyConfig(url=r.url, retries=2), sleep=lambda s: None)
        res = n.send(dict(event="test", id="1"))
        assert res["status"] == "sent" and res["attempts"] == 2
    finally:
        r.close()
    r = Receiver(statuses=(404,))
    try:
        res = notify.Notifier(notify.NotifyConfig(url=r.url, retries=2), sleep=lambda s: None).send(dict(event="test", id="1"))
        assert res["status"] == "failed" and res["attempts"] == 1 and res["http"] == 404
    finally:
        r.close()


def test_unreachable_receiver_fails_cleanly():
    res = notify.Notifier(notify.NotifyConfig(url="http://127.0.0.1:9/x", retries=1, timeout_s=1), sleep=lambda s: None).send(dict(event="test", id="1"))
    assert res["status"] == "failed" and res["attempts"] == 2 and res["error"]


def test_rate_limit_and_off_switch(rx):
    now = [1000.0]
    n = notify.Notifier(notify.NotifyConfig(url=rx.url, max_per_minute=2, retries=0), clock=lambda: now[0], sleep=lambda s: None)
    assert [n.send(dict(event="test", id=str(i)))["status"] for i in range(3)] == ["sent", "sent", "skipped"]
    now[0] += 61
    assert n.send(dict(event="test", id="9"))["status"] == "sent"
    assert notify.Notifier(notify.NotifyConfig(url=rx.url, enabled=False)).send(dict(event="test", id="1"))["status"] == "skipped"


def test_kind_follows_the_verdict_and_the_flag():
    assert notify.kind_for(dict(incident=True)) == "attack_suspected"
    assert notify.kind_for(dict(incident=False, review=dict(advised=True))) == "needs_review"
    assert notify.kind_for(dict(incident=False)) == "cleared"
