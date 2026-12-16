"""The 'See it work' demo: scenario cards match the plant, the controller switch refuses bad input, errors are readable."""
import pytest
from fastapi import HTTPException

from cyberarena.agentsvc import demo_svc
from cyberarena.range.kaveri import scenarios
from cyberarena.range.kaveri.plant import plc_bridge


def test_every_plant_scenario_has_a_plain_language_card():
    assert set(demo_svc.CARDS) == set(scenarios.SCENARIOS)
    assert set(demo_svc.ORDER) == set(scenarios.SCENARIOS)


def test_card_kind_matches_the_plants_own_answer_key():
    for k, sc in scenarios.SCENARIOS.items():
        assert (demo_svc.CARDS[k]["kind"] == "attack") == sc["is_attack"], k


def test_cards_use_plain_words():
    jargon = ("MITRE", "T08", "PLC", "SIS", "Modbus", "setpoint", "HMI", "Purdue")
    for k, c in demo_svc.CARDS.items():
        text = " ".join(str(v) for v in c.values())
        assert not any(j in text for j in jargon), (k, text)


def test_switch_rejects_unknown_backend():
    with pytest.raises(ValueError):
        plc_bridge.switch("quantum")


def test_switch_to_openplc_fails_clearly_when_it_is_not_running(monkeypatch):
    monkeypatch.setattr(plc_bridge.settings, "OPENPLC_HOST", "127.0.0.1")
    monkeypatch.setattr(plc_bridge.settings, "OPENPLC_PORT", 9)          # nothing listens on the discard port
    with pytest.raises(RuntimeError) as e:
        plc_bridge.switch("openplc")
    assert "not reachable" in str(e.value) and "openplc_testbed.sh" in str(e.value)


def test_unreachable_plant_gives_a_readable_error(monkeypatch):
    monkeypatch.setattr(demo_svc, "DEV_URL", "http://127.0.0.1:9/dev")
    with pytest.raises(HTTPException) as e:
        demo_svc._dev("GET", "/telemetry", timeout=2)
    assert e.value.status_code == 502 and "Is the plant running" in e.value.detail


def test_run_rejects_unknown_scenario_and_pace():
    with pytest.raises(HTTPException) as e:
        demo_svc.run(demo_svc.RunIn(key="nope"))
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        demo_svc.run(demo_svc.RunIn(key="7", pace="warp"))
    assert e.value.status_code == 400


def test_controller_cannot_be_switched_while_a_demo_run_is_active():
    assert demo_svc._RUN_LOCK.acquire(blocking=False)
    try:
        with pytest.raises(HTTPException) as e:
            demo_svc.controller(demo_svc.ControllerIn(backend="builtin"))
        assert e.value.status_code == 409
    finally:
        demo_svc._RUN_LOCK.release()


# ----------------------------------------------------------------- replay of real recordings
def _wait(jid, timeout=60):
    import time
    t0 = time.time()
    while demo_svc.JOBS[jid]["status"] == "running" and time.time() - t0 < timeout:
        time.sleep(0.2)
    return demo_svc.job(jid)


def test_recordings_list_describes_each_window_without_leaking_the_answer():
    rec = {r["id"]: r for r in demo_svc.recordings()["recordings"]}
    assert "cybics" in rec and len(rec["cybics"]["windows"]) == 12
    assert all(set(w) == {"id", "name", "minutes"} for w in rec["cybics"]["windows"])          # no label field in the list


def test_replay_rejects_bad_input():
    with pytest.raises(HTTPException) as e:
        demo_svc.replay(demo_svc.RecIn(bundle="nope", window="x"))
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        demo_svc.replay(demo_svc.RecIn(bundle="cybics", window="nope"))
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        demo_svc.replay(demo_svc.RecIn(bundle="cybics", window="T01", pace="warp"))
    assert e.value.status_code == 400


@pytest.mark.parametrize("window,is_attack", [("T01", True), ("M01", False)])
def test_replay_of_the_cybics_recording_reaches_the_right_verdict(window, is_attack):
    from cyberarena.core import version
    old = version.engine()
    version.set_engine("v7")                       # the engine that reads detector alerts; v2 (the code default) misses T01 by design
    try:
        _replay_and_check(window, is_attack)
    finally:
        version.set_engine(old)


def _replay_and_check(window, is_attack):
    s = _wait(demo_svc.replay(demo_svc.RecIn(bundle="cybics", window=window, pace="quick"))["id"])
    assert s["status"] == "done", s.get("error")
    assert s["truth"]["is_attack"] is is_attack and s["truth"]["correct"], s["truth"]
    assert s["logs"] and s["source"]["limits"]
    assert not demo_svc._RUN_LOCK.locked()


def test_a_second_replay_while_one_runs_is_refused():
    assert demo_svc._RUN_LOCK.acquire(blocking=False)
    try:
        with pytest.raises(HTTPException) as e:
            demo_svc.replay(demo_svc.RecIn(bundle="cybics", window="T01"))
        assert e.value.status_code == 409
    finally:
        demo_svc._RUN_LOCK.release()


def test_display_subset_is_capped_and_ordered():
    ev = [dict(t=f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}", asset="a", kind="k", attrs={"baseline": i % 3 == 0}, detail="d") for i in range(500)]
    shown = demo_svc._display(ev, cap=60)
    assert len(shown) <= 60 and shown == sorted(shown, key=lambda e: e["t"])
