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
