"""Engine v2a (the alert-reading fix): Blue reads third-party detector alerts as evidence (v0-v2 never did)."""
from pathlib import Path

import pytest

from cyberarena import bundle
from cyberarena.core import systems, version

BUNDLE = Path(__file__).resolve().parent.parent / "bundles" / "cybics"


@pytest.fixture(autouse=True)
def _restore_engine():
    old = version.engine()
    yield
    version.set_engine(old)


def _t01():
    for ep, events, tickets, site, _ in bundle.cases(BUNDLE):
        if ep["id"] == "T01":
            return site, tickets, events
    raise AssertionError("T01 missing")


def test_alert_is_evidence_only_in_v2a():
    site, tickets, events = _t01()
    alert = dict(t=events[0]["t"], asset=events[0]["asset"], kind=events[0]["kind"], text="x", triggered=True)
    version.set_engine("v2")
    v2 = systems.system_D(site, tickets, events, alert)
    version.set_engine("v2a")
    v2a = systems.system_D(site, tickets, events, alert)
    assert not any(e["code"] == "ids_alert" for e in v2["evidence"])
    assert any(e["code"] == "ids_alert" for e in v2a["evidence"])
    assert v2a["incident"] and not v2["incident"]      # the attack hidden in a ticketed window is no longer cleared
