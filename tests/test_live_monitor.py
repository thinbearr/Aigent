"""Live monitor: quiet when normal, investigates a trigger after the burst settles, de-duplicates, survives resets, never blocks on a dead receiver.
Stored cases are replayed as if they were the plant's live log stream; a fake clock controls time."""
import csv
import json
from pathlib import Path

import pytest

from cyberarena.bench import runner
from cyberarena.core import site as sitemod, version
from cyberarena.live import monitor as mon, notify

ROOT = Path(__file__).resolve().parent.parent
SITE = sitemod.load(runner.KAVERI_SITE)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)              # no AI calls in these tests
    old = version.engine()
    version.set_engine("v7")
    yield
    version.set_engine(old)


def case_stream(path):
    case = ROOT / path
    ev = []
    for l in (case / "events.jsonl").read_text(encoding="utf8").splitlines():
        r = json.loads(l)
        ev.append(dict(id=int(r["uid"].split("-")[1]), **{k: r.get(k) for k in ("ts", "host", "source", "event_type", "actor", "src_ip", "dst_ip", "protocol", "outcome", "severity", "detail")}))
    tk = list(csv.DictReader((case / "tickets.csv").open(encoding="utf8")))
    return ev, tk


class FakeNotifier:
    def __init__(self, ok=True):
        self.cfg = notify.NotifyConfig(url="http://localhost:5678/x", secret="s")
        self.sent, self.ok = [], ok

    def send(self, payload):
        if not self.ok:
            return dict(status="failed", http=None, attempts=3, error="ConnectionRefusedError", seconds=0.1, event=payload["event"], id=payload["id"])
        self.sent.append(payload)
        return dict(status="sent", http=200, attempts=1, error=None, seconds=0.01, event=payload["event"], id=payload["id"])


def make(path, **kw):
    ev, tk = case_stream(path)
    state = dict(events=ev, tickets=tk, clock=[1000.0], released=0)
    cfg = kw.pop("cfg", mon.MonitorConfig(settle_s=6, cooldown_s=60))
    n = kw.pop("notifier", FakeNotifier())

    def fetch_events(since):
        return [e for e in state["events"][: state["released"]] if e["id"] > since]
    m = mon.LiveMonitor(site=SITE, fetch_events=fetch_events, fetch_count=lambda: state["released"], fetch_tickets=lambda: state["tickets"], notifier=n, cfg=cfg,
                        clock=lambda: state["clock"][0], async_notify=False, engine_name="v7", **kw)
    return m, state, n


def release_all(m, state):
    state["released"] = len(state["events"])
    m.tick()


def settle(m, state, seconds=7):
    state["clock"][0] += seconds
    m.tick()


def test_routine_activity_stays_quiet():
    m, st, n = make("results/cases/seed-1/B10")                       # 'quiet shift': only routine background logs
    release_all(m, st); settle(m, st)
    assert m.stats["events_seen"] == len(st["events"]) and m.stats["triggers"] == 0 and not m.alerts and not n.sent


def test_an_attack_is_investigated_only_after_the_burst_settles_then_sent_once():
    m, st, n = make("results/cases/seed-1/A06")                       # direct setpoint manipulation by an unknown account
    release_all(m, st)
    assert m.stats["triggers"] >= 1 and not m.alerts                  # seen, but waiting to see if more arrives
    settle(m, st, 3); assert not m.alerts
    settle(m, st, 4)
    assert len(m.alerts) == 1 and m.alerts[0]["incident"] and m.alerts[0]["kind"] == "attack_suspected"
    assert len(n.sent) == 1 and n.sent[0]["event"] == "attack_suspected" and n.sent[0]["severity"] == "high"
    assert n.sent[0]["asset"] == "plc-01" and n.sent[0]["title"] == "Possible attack on plc-01"          # where the change happened
    assert m.alerts[0]["notify"]["status"] == "sent" and m.stats["alerts_sent"] == 1


def test_approved_maintenance_is_cleared_and_not_sent_by_default():
    m, st, n = make("results/cases/seed-1/B01")
    release_all(m, st); settle(m, st)
    assert len(m.alerts) == 1 and not m.alerts[0]["incident"] and m.alerts[0]["kind"] == "cleared"
    assert not n.sent and m.alerts[0]["notify"]["status"] == "skipped"
    m2, st2, n2 = make("results/cases/seed-1/B01", cfg=mon.MonitorConfig(settle_s=6, notify_cleared=True))
    release_all(m2, st2); settle(m2, st2)
    assert len(n2.sent) == 1 and n2.sent[0]["event"] == "cleared" and n2.sent[0]["severity"] == "info"


def test_identical_verdict_on_the_same_asset_is_not_sent_twice_inside_the_cooldown():
    m, st, n = make("results/cases/seed-1/A06")
    release_all(m, st); settle(m, st)
    assert len(n.sent) == 1
    # a second, identical burst a little later (same plant, same asset, same verdict)
    st["events"] = st["events"] + [dict(e, id=e["id"] + 1000) for e in st["events"] if e["event_type"] == "setpoint_change"]
    st["released"] = len(st["events"]); st["clock"][0] += 20
    m.tick(); settle(m, st)
    assert len(m.alerts) == 2 and len(n.sent) == 1 and m.alerts[0]["notify"]["status"] == "skipped"


def test_a_plant_reset_restarts_the_watch():
    m, st, n = make("results/cases/seed-1/A06")
    release_all(m, st); settle(m, st)
    assert m.cursor > 0
    st["released"] = 0; m.tick()                                       # event count went down: the plant was reset
    assert m.cursor == 0 and m.stats["resets"] == 1 and not m.pending


def test_activity_during_a_demo_run_is_not_alerted_from_here():
    m, st, n = make("results/cases/seed-1/A06", pause_when=lambda: True)
    release_all(m, st); settle(m, st)
    assert not m.alerts and not n.sent and any("demo run" in a["text"] for a in m.activity)


def test_a_dead_receiver_does_not_stop_the_monitor():
    m, st, n = make("results/cases/seed-1/A06", notifier=FakeNotifier(ok=False))
    release_all(m, st); settle(m, st)
    assert len(m.alerts) == 1 and m.alerts[0]["notify"]["status"] == "failed"
    assert any(a["kind"] == "warn" for a in m.activity)
    m.tick()                                                            # still running


def test_a_process_alarm_alone_triggers_a_check():
    base, _ = case_stream("results/cases/seed-1/B10")
    alarm = dict(id=9999, ts=base[-1]["ts"], host="process", source="process", event_type="alarm_raised", actor=None, src_ip=None, dst_ip=None, protocol=None, outcome="info", severity="high",
                 detail=dict(tag="temperature", level="high", value=88.0))
    m, st, n = make("results/cases/seed-1/B10")
    st["events"] = st["events"] + [alarm]
    release_all(m, st)
    assert m.stats["triggers"] == 1


def test_payload_carries_no_ground_truth_and_a_feed_for_the_screen():
    m, st, n = make("results/cases/seed-1/A06")
    release_all(m, st); settle(m, st)
    p = n.sent[0]
    assert set(p) >= {"event", "id", "title", "summary", "link", "severity"} and "truth" not in json.dumps(p).lower()
    feed = m.feed_since(0)
    assert feed and any(x["trigger"] for x in feed) and all(set(x) >= {"id", "time", "where", "what"} for x in feed)
    assert m.feed_since(feed[-1]["id"]) == []
    snap = m.snapshot()
    assert snap["alerts"] and "alert" not in snap["alerts"][0] and m.alert(m.alerts[0]["id"])["alert"]["evidence"]


def test_start_watches_from_now_and_ignores_history():
    m, st, n = make("results/cases/seed-1/A06")
    st["released"] = len(st["events"])                                  # the attack is already in the log when the monitor starts
    m._from_now = True
    m.tick(); settle(m, st); settle(m, st)
    assert m.stats["events_seen"] == 0 and not m.alerts and m.cursor == len(st["events"])


def test_a_normal_change_after_an_attack_does_not_inherit_the_attack():
    """Each event is investigated once: a later window never reaches back into events an earlier investigation covered."""
    atk, tk = case_stream("results/cases/seed-1/A06")
    ben, _ = case_stream("results/cases/seed-1/B01")
    last = max(atk, key=lambda e: e["ts"])["ts"]
    shift = (mon.parse_ts(last) - min((mon.parse_ts(e["ts"]) for e in ben))).total_seconds() + 30      # place the benign change 30 s after the attack, inside the 5-minute lookback
    from datetime import timedelta
    ben2 = [dict(e, id=e["id"] + 5000, ts=(mon.parse_ts(e["ts"]) + timedelta(seconds=shift)).isoformat()) for e in ben]
    m, st, n = make("results/cases/seed-1/A06")
    st["events"] = atk
    release_all(m, st); settle(m, st)
    assert len(m.alerts) == 1 and m.alerts[0]["incident"]
    _, tk2 = case_stream("results/cases/seed-1/B01")
    st["events"] = atk + ben2; st["tickets"] = tk + tk2
    st["released"] = len(st["events"]); st["clock"][0] += 120
    m.tick(); settle(m, st)
    assert len(m.alerts) == 2 and not m.alerts[0]["incident"], m.alerts[0]["verdict"]
