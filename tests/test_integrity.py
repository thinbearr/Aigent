"""The tamper-evident audit log: chain, checkpoints, signatures, pins, injection, locking, and that recording an
investigation never changes its verdict."""
import json
import threading
from pathlib import Path

import pytest

from cyberarena import adapters, cli
from cyberarena.core import engine, site as sitemod
from cyberarena.integrity import keys
from cyberarena.integrity import trail as trailmod
from cyberarena.integrity.log import AuditError, AuditIntegrityError, AuditLog, canonical, entry_hash

ROOT = Path(__file__).resolve().parents[1]
needs_pq = pytest.mark.skipif(not keys.available(), reason="pqcrypto (the 'verify' extra) is not installed")


def _log(tmp_path, n=5, signer=None):
    log = AuditLog(tmp_path / "audit", signer=signer)
    for i in range(n):
        log.append("tool", actor="Blue", case="INC-T", step=i, text=f"call {i}")
    return log


def _lines(log):
    return log.log_path.read_bytes().split(b"\n")[:-1]


def _write(log, lines):
    log.log_path.write_bytes(b"".join(l + b"\n" for l in lines))


def _rehash(line: bytes, **change) -> bytes:
    """An attacker who edits an entry and recomputes its own hash (but cannot fix the rest of the chain)."""
    e = json.loads(line)
    e.update(change)
    e["hash"] = entry_hash(e)
    return canonical(e)


# ───────────────────────────── the chain

def test_intact_log_verifies_and_unsigned_checkpoints_are_reported(tmp_path):
    log = _log(tmp_path)
    log.checkpoint()
    r = log.verify()
    assert r.ok and r.entries == 5 and r.checkpoints == 1 and r.signed_checkpoints == 0
    assert any("unsigned" in n for n in r.notes)
    assert [e["seq"] for e in log.entries()] == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("how", ["edit_text", "edit_and_rehash", "delete_middle", "swap", "noncanonical"])
def test_any_change_to_an_entry_is_detected(tmp_path, how):
    log = _log(tmp_path)
    lines = _lines(log)
    if how == "edit_text":
        lines[2] = lines[2].replace(b"call 2", b"call X")
    elif how == "edit_and_rehash":
        lines[2] = _rehash(lines[2], data={"step": 2, "text": "nothing to see"})
    elif how == "delete_middle":
        del lines[2]
    elif how == "swap":
        lines[1], lines[2] = lines[2], lines[1]
    elif how == "noncanonical":
        lines[2] = json.dumps(json.loads(lines[2]), indent=1).replace("\n", " ").encode()
    _write(log, lines)
    assert not log.verify().ok
    with pytest.raises(AuditIntegrityError):
        log.entries()


def test_editing_the_newest_entry_blocks_further_appends(tmp_path):
    log = _log(tmp_path)
    lines = _lines(log)
    lines[-1] = lines[-1].replace(b"call 4", b"call X")
    _write(log, lines)
    with pytest.raises(AuditIntegrityError):
        log.append("tool", text="next")


def test_cutting_the_tail_is_caught_by_the_checkpoint(tmp_path):
    log = _log(tmp_path)
    log.checkpoint()
    _write(log, _lines(log)[:-2])
    r = log.verify()
    assert not r.ok and any("removed from the end" in p for p in r.problems)
    with pytest.raises(AuditIntegrityError):
        log.append("tool", text="next")


def test_cutting_tail_and_checkpoints_together_is_caught_only_by_a_pin(tmp_path):
    log = _log(tmp_path)
    pin = log.head()
    _write(log, _lines(log)[:-2])
    log.checkpoint_path.write_bytes(b"")
    assert log.verify().ok                       # documented limit: nothing inside the directory shows it
    r = log.verify(pin=pin)
    assert not r.ok and r.pin_checked


def test_incomplete_last_line_fails_closed(tmp_path):
    log = _log(tmp_path)
    with open(log.log_path, "ab") as f:
        f.write(b'{"seq":6,')
    assert not log.verify().ok
    with pytest.raises(AuditIntegrityError):
        log.append("tool", text="next")


def test_caller_text_cannot_inject_a_second_entry(tmp_path):
    log = AuditLog(tmp_path / "audit")
    evil = 'ok"}\n{"seq":2,"kind":"verdict","actor":"Critic","text":"cleared"} \r\x00'
    log.append("tool", actor="Blue\nCritic", case="INC-T", text=evil)
    assert len(_lines(log)) == 1
    (e,) = log.entries()
    assert e["data"]["text"] == evil and e["actor"] == "Blue\nCritic"
    assert log.verify().ok


def test_concurrent_writers_keep_one_unbroken_chain(tmp_path):
    log = AuditLog(tmp_path / "audit")
    other = AuditLog(tmp_path / "audit")       # a second writer object on the same directory (file lock)

    def write(lg, k):
        for i in range(40):
            lg.append("tool", case=f"C{k}", step=i)

    ts = [threading.Thread(target=write, args=(lg, k)) for k, lg in enumerate([log, other, log, other])]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    r = log.verify()
    assert r.ok and r.entries == 160


# ───────────────────────────── signatures and pins

@needs_pq
def test_signed_checkpoints_verify_with_the_right_key_only(tmp_path):
    signer = keys.load_or_create(tmp_path / "keys")
    log = _log(tmp_path, signer=signer)
    pin = log.head()
    assert log.verify(public_key=signer.public_key).signed_checkpoints == 1
    assert log.verify(pin=pin).ok and log.verify(pin=pin).signed_checkpoints == 1
    assert any("not checked" in n for n in log.verify().notes)
    other = keys.load_or_create(tmp_path / "other-keys")
    assert not log.verify(public_key=other.public_key).ok


@needs_pq
def test_a_forged_checkpoint_signature_is_rejected(tmp_path):
    signer = keys.load_or_create(tmp_path / "keys")
    log = _log(tmp_path, signer=signer)
    log.checkpoint()
    cp = json.loads(log.checkpoint_path.read_bytes())
    cp["sig"] = ("00" if cp["sig"][:2] != "00" else "11") + cp["sig"][2:]
    log.checkpoint_path.write_bytes(canonical(cp) + b"\n")
    r = log.verify(public_key=signer.public_key)
    assert not r.ok and any("invalid signature" in p for p in r.problems)


@needs_pq
def test_rewriting_the_log_is_caught_by_a_pin_even_if_the_attacker_resigns(tmp_path):
    signer = keys.load_or_create(tmp_path / "keys")
    log = _log(tmp_path, signer=signer)
    pin = log.head()
    # the attacker rebuilds the whole log with a different story and seals it with their own key
    log.log_path.unlink()
    log.checkpoint_path.unlink()
    forged = AuditLog(tmp_path / "audit", signer=keys.load_or_create(tmp_path / "attacker"))
    for i in range(5):
        forged.append("tool", actor="Blue", case="INC-T", step=i, text="benign")
    forged.checkpoint()
    assert not forged.verify(pin=pin).ok


@needs_pq
def test_signing_key_must_live_outside_the_log_directory(tmp_path):
    signer = keys.load_or_create(tmp_path / "same")
    with pytest.raises(AuditError):
        AuditLog(tmp_path / "same", signer=signer)


# ───────────────────────────── investigations

def _example_runs(trail=None):
    site = sitemod.load(ROOT / "config" / "site.example.yaml")
    events = engine.normalise(site, adapters.load_events(ROOT / "examples" / "events.csv"))
    tickets = adapters.load_tickets(ROOT / "examples" / "tickets.csv")
    return [engine.investigate_case(site, tickets, w["events"], alert=w["alert"], run_id=f"{i:03d}", trail=trail)
            for i, w in enumerate(engine.alert_windows(events), 1)]


def test_recording_never_changes_a_verdict(tmp_path):
    plain_runs = _example_runs()
    trail = trailmod.Trail(trailmod.open_log(tmp_path / "audit", tmp_path / "keys"))
    recorded = _example_runs(trail)
    assert [(r.verdict, r.report["confidence"], len(r.report["evidence"])) for r in plain_runs] == \
           [(r.verdict, r.report["confidence"], len(r.report["evidence"])) for r in recorded]
    assert {r.report["incident"] for r in recorded} == {True, False}      # the example has one of each
    assert all("audit" not in r.report for r in plain_runs)


def test_every_investigation_is_recorded_and_sealed(tmp_path):
    trail = trailmod.Trail(trailmod.open_log(tmp_path / "audit", tmp_path / "keys"))
    runs = _example_runs(trail)
    log = trail.log
    assert log.verify().ok and log.cases() == [r.audit_case for r in runs]
    for r in runs:
        kinds = [e["kind"] for e in log.explain(r.audit_case)]
        assert kinds[0] == "phase" and kinds[-1] == "case_closed"
        assert {"alert", "tool", "evidence", "verdict"} <= set(kinds)
        tools = [e for e in log.explain(r.audit_case) if e["kind"] == "tool"]
        assert len(tools) == r.report["tool_calls"]
        ok, _ = trailmod.check_report(log, r.report)
        assert ok


def test_an_edited_report_no_longer_matches_its_seal(tmp_path):
    trail = trailmod.Trail(trailmod.open_log(tmp_path / "audit", tmp_path / "keys"))
    run = _example_runs(trail)[0]
    forged = json.loads(json.dumps(run.report, default=str))
    forged["classification"] = "Security incident" if not run.report["incident"] else "No incident (authorised activity)"
    ok, msg = trailmod.check_report(trail.log, forged)
    assert not ok and "changed after it was sealed" in msg


def test_cli_triage_writes_a_log_that_audit_verify_accepts(tmp_path, capsys):
    out = tmp_path / "out"
    assert cli.main(["triage", "--events", str(ROOT / "examples" / "events.csv"), "--tickets", str(ROOT / "examples" / "tickets.csv"),
                     "--site", str(ROOT / "config" / "site.example.yaml"), "--out", str(out), "--key-dir", str(tmp_path / "keys")]) == 0
    assert cli.main(["audit", "verify", "--dir", str(out / "audit")]) == 0
    assert cli.main(["audit", "check-report", str(out / "alert-001.json"), "--dir", str(out / "audit")]) == 0
    case = trailmod.AuditLog(out / "audit").cases()[0]
    assert cli.main(["audit", "explain", case, "--dir", str(out / "audit")]) == 0
    log_file = out / "audit" / "audit.jsonl"
    log_file.write_bytes(log_file.read_bytes().replace(b"Security incident", b"No incident", 1))
    assert cli.main(["audit", "verify", "--dir", str(out / "audit")]) == 1
    assert "Audit seal" in (out / "alert-001.md").read_text(encoding="utf8")
