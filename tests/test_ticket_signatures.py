"""Signed change tickets: signing, tamper detection, the off/warn/require policy, and what the Critic concludes."""
import copy
import csv
from pathlib import Path

import pytest
import yaml

from cyberarena import adapters, cli
from cyberarena.core import engine, site as sitemod
from cyberarena.integrity import keys
from cyberarena.integrity import tickets as tsig

pytestmark = pytest.mark.skipif(not keys.available(), reason="pqcrypto (the 'verify' extra) is not installed")
ROOT = Path(__file__).resolve().parents[1]
SITE_YAML = yaml.safe_load((ROOT / "config" / "site.example.yaml").read_text(encoding="utf8"))


@pytest.fixture
def issuer(tmp_path):
    return keys.load_or_create(tmp_path / "issuer", tsig.ISSUER_KEY)


def _site(policy=None, trusted=()):
    d = copy.deepcopy(SITE_YAML)
    if policy:
        d["ticket_signatures"] = {"policy": policy, "trusted_keys": [k.hex() if isinstance(k, bytes) else str(k) for k in trusted]}
    return sitemod.load(d)


def _signed_sheet(tmp_path, issuer, edit=None):
    out = tmp_path / "signed.csv"
    assert cli.main(["tickets", "sign", "--tickets", str(ROOT / "examples" / "tickets.csv"), "--key-dir", str(issuer.key_dir),
                     "--out", str(out)]) == 0
    if edit:
        rows = list(csv.DictReader(open(out, newline="", encoding="utf8")))
        edit(rows[0])
        with open(out, "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return out


def _verdicts(site, sheet):
    events = engine.normalise(site, adapters.load_events(ROOT / "examples" / "events.csv"))
    tickets = adapters.load_tickets(sheet)
    runs = [engine.investigate_case(site, tickets, w["events"], alert=w["alert"], run_id=f"{i:03d}")
            for i, w in enumerate(engine.alert_windows(events), 1)]
    return runs


def _codes(run):
    return {i["code"] for i in run.report["evidence"]}


# ───────────────────────────── signatures

@pytest.mark.parametrize("field,value", [("assigned_to", "vendor.svc"), ("approved_values", "temp_sp=95"), ("end", "2026-03-02 18:00:00"),
                                         ("status", "in_progress"), ("asset", "plc-02"), ("description", "anything else")])
def test_changing_any_field_breaks_the_signature(tmp_path, issuer, field, value):
    good = adapters.load_tickets(_signed_sheet(tmp_path, issuer)).tickets[0]
    pol = tsig.TicketPolicy("warn", {issuer.key_id: issuer.public_key})
    assert tsig.check(good, pol) == "valid"
    bad = adapters.load_tickets(_signed_sheet(tmp_path, issuer, lambda r: r.__setitem__(field, value))).tickets[0]
    assert tsig.check(bad, pol) == "invalid"


def test_reformatting_without_changing_meaning_keeps_the_signature(tmp_path, issuer):
    sheet = _signed_sheet(tmp_path, issuer, lambda r: r.__setitem__("approved_values", '{"temp_sp": 74.0}'))
    pol = tsig.TicketPolicy("warn", {issuer.key_id: issuer.public_key})
    assert tsig.check(adapters.load_tickets(sheet).tickets[0], pol) == "valid"


def test_a_ticket_signed_by_another_key_is_untrusted(tmp_path, issuer):
    other = keys.load_or_create(tmp_path / "attacker", tsig.ISSUER_KEY)
    t = adapters.load_tickets(_signed_sheet(tmp_path, other)).tickets[0]
    assert tsig.check(t, tsig.TicketPolicy("warn", {issuer.key_id: issuer.public_key})) == "untrusted_key"


def test_policy_matrix(tmp_path, issuer):
    signed = adapters.load_tickets(_signed_sheet(tmp_path, issuer)).tickets[0]
    forged = adapters.load_tickets(_signed_sheet(tmp_path, issuer, lambda r: r.__setitem__("assigned_to", "x"))).tickets[0]
    unsigned = adapters.load_tickets(ROOT / "examples" / "tickets.csv").tickets[0]
    from cyberarena.core.tickets import TicketStore
    for policy, expect in {"warn": (True, False, True), "require": (True, False, False)}.items():
        store = TicketStore([copy.copy(signed), copy.copy(forged), copy.copy(unsigned)])
        tsig.enforce(_site(policy, [issuer.public_key]), store)
        assert tuple(t.valid for t in store.tickets) == expect, policy
        assert [t.sig_status for t in store.tickets] == ["valid", "invalid", "unsigned"]


def test_without_a_config_section_nothing_changes(tmp_path):
    store = adapters.load_tickets(ROOT / "examples" / "tickets.csv")
    pol = tsig.enforce(_site(), store)
    assert not pol.active and all(t.valid and t.sig_status == "" for t in store.tickets)


def test_require_without_a_trusted_key_is_a_config_error():
    with pytest.raises(ValueError):
        tsig.TicketPolicy.from_site(_site("require"))


def test_trusted_key_paths_resolve_from_the_site_file(tmp_path, issuer):
    d = copy.deepcopy(SITE_YAML)
    d["ticket_signatures"] = {"policy": "warn", "trusted_keys": ["issuer/ticket-issuer.pub"]}
    (tmp_path / "site.yaml").write_text(yaml.safe_dump(d), encoding="utf8")
    pol = tsig.TicketPolicy.from_site(sitemod.load(tmp_path / "site.yaml"))
    assert list(pol.trusted) == [issuer.key_id]


# ───────────────────────────── what the Critic concludes

@pytest.mark.parametrize("policy", ["warn", "require"])
def test_an_honestly_signed_ticket_still_clears_the_planned_change(tmp_path, issuer, policy):
    runs = _verdicts(_site(policy, [issuer.public_key]), _signed_sheet(tmp_path, issuer))
    assert [r.verdict for r in runs] == [False, True]
    assert "maintenance_match" in _codes(runs[0])
    assert "signature verified" in next(i["text"] for i in runs[0].report["evidence"] if i["code"] == "maintenance_match")


@pytest.mark.parametrize("policy", ["warn", "require"])
def test_a_tampered_ticket_no_longer_clears_the_change(tmp_path, issuer, policy):
    sheet = _signed_sheet(tmp_path, issuer, lambda r: r.__setitem__("requested_by", "s.iyer"))
    runs = _verdicts(_site(policy, [issuer.public_key]), sheet)
    assert runs[0].verdict is True
    assert "ticket_signature_invalid" in _codes(runs[0]) and "maintenance_match" not in _codes(runs[0])
    assert runs[0].report["ticket_signatures"]["rejected"][0]["ticket"] == "WO-7001"


def test_unsigned_tickets_are_used_under_warn_and_ignored_under_require(tmp_path, issuer):
    sheet = ROOT / "examples" / "tickets.csv"
    warn = _verdicts(_site("warn", [issuer.public_key]), sheet)
    assert warn[0].verdict is False
    assert "NOT signed" in next(i["text"] for i in warn[0].report["evidence"] if i["code"] == "maintenance_match")
    # under require the unsigned ticket counts as no ticket at all: same verdict and confidence as an empty sheet
    req = _verdicts(_site("require", [issuer.public_key]), sheet)
    from cyberarena.core.tickets import TicketStore
    site = _site()
    events = engine.normalise(site, adapters.load_events(ROOT / "examples" / "events.csv"))
    w = engine.alert_windows(events)[0]
    none = engine.investigate_case(site, TicketStore(), w["events"], alert=w["alert"])
    assert (req[0].verdict, req[0].report["confidence"]) == (none.verdict, none.report["confidence"])
    assert "ticket_unsigned_ignored" in _codes(req[0]) and "maintenance_match" not in _codes(req[0])


def test_verdicts_without_the_section_match_the_original_engine():
    runs = _verdicts(_site(), ROOT / "examples" / "tickets.csv")
    assert [r.verdict for r in runs] == [False, True]
    assert all("ticket_signatures" not in r.report for r in runs)


def test_cli_verify_exit_codes(tmp_path, issuer):
    good = _signed_sheet(tmp_path, issuer)
    assert cli.main(["tickets", "verify", "--tickets", str(good), "--pubkey", str(issuer.key_dir)]) == 0
    bad = _signed_sheet(tmp_path, issuer, lambda r: r.__setitem__("approved_values", "temp_sp=99"))
    assert cli.main(["tickets", "verify", "--tickets", str(bad), "--pubkey", str(issuer.key_dir)]) == 1
