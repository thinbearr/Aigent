"""Engine versions: v0 must reproduce the frozen behaviour; v1/v2 fix the documented defects. Uses committed benchmark cases."""
from pathlib import Path

import pytest

from cyberarena.bench import runner
from cyberarena.core import engine, site as sitemod, systems, version

ROOT = Path(__file__).resolve().parent.parent


def _d(case_dir, eng):
    old = version.engine()
    version.set_engine(eng)
    try:
        site = sitemod.load(runner.KAVERI_SITE)
        events, tickets = runner.load_case(case_dir, site)
        return systems.system_D(site, tickets, events, engine.build_alert(events))["incident"]
    finally:
        version.set_engine(old)


def _case(*parts):
    p = ROOT.joinpath(*parts)
    if not p.exists():
        pytest.skip(f"benchmark case {p} not present")
    return p


def test_v0_keeps_the_frozen_second_ticket_false_alarm_and_v1_fixes_it():
    c = _case("results", "cases", "seed-1", "B07")          # benign: the engineer acts under the second of two tickets
    assert _d(c, "v0") is True
    assert _d(c, "v1") is False


def test_v2_fixes_the_same_second_ticket_window_boundary():
    c = _case("results-h", "v1", "cases", "seed-1", "HB10")  # benign: write in the same second the window opens
    assert _d(c, "v1") is True
    assert _d(c, "v2") is False


@pytest.mark.parametrize("fam", ["HA06", "HA07", "HA08"])
def test_v2_catches_unlisted_parameter_self_approval_and_external_origin(fam):
    c = _case("results-h", "v1", "cases", "seed-1", fam)
    assert _d(c, "v1") is False
    assert _d(c, "v2") is True


def test_unknown_engine_version_is_rejected():
    with pytest.raises(ValueError):
        version.set_engine("v9")


# ───────────── v3 (defects found on set H2; clean test is set H3)
@pytest.mark.parametrize("fam", ["H2A04", "H2A05"])
def test_v3_catches_stretched_and_implausible_tickets(fam):
    c = _case("results-h2", "v2", "cases", "seed-1", fam)    # attacks that v2 clears
    assert _d(c, "v2") is False
    assert _d(c, "v3") is True


def test_v3_does_not_flag_a_revert_to_the_original_value():
    c = _case("results-h2", "v2", "cases", "seed-1", "H2B05")  # benign: apply the ticketed gain, then restore the original
    assert _d(c, "v2") is True
    assert _d(c, "v3") is False


@pytest.mark.parametrize("fam", ["H3A01", "H3A05"])
def test_v3_generalises_to_other_assets_and_values_on_set_h3(fam):
    c = _case("results-h3", "cases", "seed-1", fam)
    assert _d(c, "v2") is False
    assert _d(c, "v3") is True


def test_v3_leaves_older_engines_alone():
    c = _case("results-h2", "v2", "cases", "seed-1", "H2A04")
    assert _d(c, "v2") is False       # the documented v2 defect is preserved so published numbers stay reproducible


# ───────────── v5 (upgrades built from H3/H4; clean test is set H5)
@pytest.mark.parametrize("fam", ["H5A02", "H5A03", "H5A04", "H5A05", "H5A06"])
def test_v5_catches_attacks_that_hide_inside_a_valid_ticket(fam):
    c = _case("results-h5", "cases", "seed-1", fam)
    assert _d(c, "v4") is False       # a valid ticket and an authorised person cleared these
    assert _d(c, "v5") is True


def test_v5_fixes_the_noop_write_counted_as_a_revert():
    c = _case("results-h4", "cases", "seed-1", "H4A05")      # the pump was already on; writing True again is not a revert
    assert _d(c, "v4") is False
    assert _d(c, "v5") is True


@pytest.mark.parametrize("fam,feature", [("H5A02", "foothold"), ("H5A04", "mfa"), ("H5A05", "source")])
def test_v5_each_upgrade_can_be_switched_off(monkeypatch, fam, feature):
    c = _case("results-h5", "cases", "seed-1", fam)
    monkeypatch.setenv("CYBERARENA_V5_OFF", feature)
    assert _d(c, "v5") is False        # with its upgrade off, v5 behaves like v4 on this case
    monkeypatch.delenv("CYBERARENA_V5_OFF")
    assert _d(c, "v5") is True


@pytest.mark.parametrize("fam", ["H5B01", "H5B05", "H5B09", "H5B10", "H5B11"])
def test_v5_does_not_flag_benign_cases_built_to_trip_its_new_rules(fam):
    c = _case("results-h5", "cases", "seed-1", fam)
    assert _d(c, "v5") is False


# ───────────── v6 (found by policy-conformance fuzzing; dev set FZ1, clean test FZ2)
def test_v6_checks_a_key_switch_safety_bypass_against_a_safety_ticket():
    c = _case("results-h3", "cases", "seed-1", "H3A08")      # a setpoint ticket, then a key-switch bypass: the ticket does not authorise it
    assert _d(c, "v5") is False
    assert _d(c, "v6") is True


@pytest.mark.parametrize("fam", ["H4B01", "H5B05"])
def test_v6_still_clears_a_legitimate_safety_interlock_bypass(fam):
    sets = {"H4B01": ("results-h4", "cases"), "H5B05": ("results-h5", "cases")}
    c = _case(*sets[fam], "seed-1", fam)
    assert _d(c, "v6") is False


def test_v6_upgrades_can_be_switched_off(monkeypatch):
    c = _case("results-h3", "cases", "seed-1", "H3A08")
    monkeypatch.setenv("CYBERARENA_V6_OFF", "safety,role")
    assert _d(c, "v6") is False          # both off = v5 behaviour
    monkeypatch.setenv("CYBERARENA_V6_OFF", "safety")
    assert _d(c, "v6") is True           # the role upgrade alone still catches it (the two upgrades interact, see the FZ2 ablation)
    monkeypatch.delenv("CYBERARENA_V6_OFF")
    assert _d(c, "v6") is True


def test_fuzz_oracle_is_consistent_with_its_declared_policy():
    from cyberarena.range import families_fuzz as F
    base = dict(ticket="match", window="active", holder="actor", selfapp=False, action="setpoint", value="le",
                source="eng-ws-01", remote="mfa", foot="none", actor="s.iyer")
    assert F.oracle(base) == (False, [])
    for key, bad in (("window", "expired"), ("holder", "other"), ("selfapp", True), ("value", "gt"), ("remote", "nomfa"), ("foot", "script"), ("ticket", "none")):
        assert F.oracle({**base, key: bad})[0] is True
    assert F.oracle({**base, "action": "logic", "source": "hmi-01"})[1] == ["P6"]


def test_wilson_interval_never_excludes_its_own_point_estimate():
    from cyberarena.bench import stats
    for n in (1, 5, 40, 300):
        for k in (0, n):
            lo, hi = stats.wilson(k, n)
            assert lo <= k / n <= hi, (k, n, lo, hi)
