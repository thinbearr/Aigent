"""The live API: acknowledgement is secret-protected, settings toggle, the test message reaches the receiver, the trigger is guarded, nothing starts unless asked."""
import pytest
from fastapi import HTTPException

from cyberarena.agentsvc import demo_svc, live_svc
from cyberarena.live import monitor as mon, notify
from test_live_monitor import FakeNotifier, make
from test_notify import Receiver


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    m, st, n = make("results/cases/seed-1/A06")
    monkeypatch.setattr(live_svc, "_MON", m)
    live_svc._ACKS.clear()
    yield m, st, n
    monkeypatch.setattr(live_svc, "_MON", None)


def test_nothing_starts_unless_the_monitor_is_switched_on(monkeypatch):
    monkeypatch.setattr(live_svc, "_MON", None)
    monkeypatch.delenv("LIVE_MONITOR", raising=False)
    live_svc.autostart()
    assert live_svc._MON is None


def test_ack_needs_the_secret_and_marks_the_alert(monkeypatch, _fresh):
    m, st, n = _fresh
    st["released"] = len(st["events"]); m.tick(); st["clock"][0] += 7; m.tick()
    aid = m.alerts[0]["id"]
    monkeypatch.setenv("N8N_WEBHOOK_SECRET", "s3cret")
    with pytest.raises(HTTPException) as e:
        live_svc.ack(live_svc.AckIn(id=aid, message="hi"), x_cyberarena_ack="wrong")
    assert e.value.status_code == 401
    assert live_svc.ack(live_svc.AckIn(id=aid, message="Email sent to the owner", channel="email"), x_cyberarena_ack="s3cret")["ok"]
    assert live_svc.status()["acks"][0]["message"].startswith("Email sent") and m.alert(aid)["notify"]["acknowledged"]


def test_settings_toggle(_fresh):
    m, _, _ = _fresh
    live_svc.config(live_svc.ConfigIn(notify_cleared=True, read_tickets=False))
    assert m.cfg.notify_cleared is True and m.cfg.read_tickets is False
    live_svc.config(live_svc.ConfigIn(notify_cleared=False))
    assert m.cfg.notify_cleared is False and m.cfg.read_tickets is False        # only the field that was sent changes


def test_test_message_reaches_the_receiver(_fresh):
    m, _, _ = _fresh
    rx = Receiver()
    try:
        m.notifier = notify.Notifier(notify.NotifyConfig(url=rx.url, secret="k", retries=0))
        out = live_svc.test_notify()
        assert out["result"]["status"] == "sent" and out["payload"]["event"] == "test" and rx.got
    finally:
        rx.close()


def test_trigger_is_guarded():
    with pytest.raises(HTTPException) as e:
        live_svc.trigger(live_svc.TriggerIn(key="nope"))
    assert e.value.status_code == 404
    assert demo_svc._RUN_LOCK.acquire(blocking=False)
    try:
        with pytest.raises(HTTPException) as e:
            live_svc.trigger(live_svc.TriggerIn(key="6"))
        assert e.value.status_code == 409
    finally:
        demo_svc._RUN_LOCK.release()


def test_status_has_what_the_screen_needs(_fresh):
    s = live_svc.status()
    assert set(s) >= {"stats", "config", "alerts", "activity", "notifier", "acks", "plant"} and s["notifier"]["host"]
