"""Engine version switch.

v0  the engine exactly as frozen for the first benchmark (paper/scenario_freeze.txt).
v1  fixes two defects found after that freeze (see docs/CHANGELOG-v1.md):
      1. ticket choice: when several tickets cover an asset, prefer the one assigned to the acting user;
      2. scope check: judge only the writes made by the user under investigation, not other people's routine writes.
v2  v1 plus fixes/checks added after the held-out set H exposed them (see docs/CHANGELOG-v2.md):
      3. event times keep millisecond precision (a change in the same second a ticket opens counted as "before" it);
      4. a ticket approved by the person who executes it does not vouch for the change (separation of duties);
      5. a ticketed change that arrives from outside the plant network does not inherit the ticket's credit;
      6. a ticket that lists approved parameters does not cover a parameter it does not list.
v2a v2 plus one fix found while examining the CybICS miss (docs/CHANGELOG-ENGINE.md):
      7. Blue reads third-party detector alerts (events of kind 'alert') as evidence. In v0-v2 that kind was missing from the source
         priority lists, so a detector's alert was never scored.
Select with the environment variable CYBERARENA_ENGINE=v0|v1|v2|v2a (default v2a) or `cyberarena bench --engine v0`.
"""
import os

_engine = os.environ.get("CYBERARENA_ENGINE", "v2a")


def set_engine(v: str):
    global _engine
    if v not in ("v0", "v1", "v2", "v2a"):
        raise ValueError("engine must be v0, v1, v2 or v2a")
    _engine = v


def engine() -> str:
    return _engine


def v1() -> bool:
    """True for v1 and every later version (fixes accumulate)."""
    return _engine in ("v1", "v2", "v2a")


def v2() -> bool:
    """True for v2 and v2a."""
    return _engine in ("v2", "v2a")


def alerts() -> bool:
    """Blue also reads third-party detector alerts (the alert-reading fix)."""
    return _engine == "v2a"
