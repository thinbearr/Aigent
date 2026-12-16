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
v3  v2 plus fixes for the defects that set H2 exposed (docs/CHANGELOG-ENGINE.md). Set H2 is therefore POST HOC for v3;
    the clean test of v3 is set H3.
      7. a ticket that lists no values and has change_type "none" covers only its own asset, not the asset's aliases;
      8. a write that restores the value the user's first write replaced (a revert) is not judged against the ticket's "to" value;
      9. a ticket that approves a value outside the site's engineering limits does not vouch for the change;
     10. when the alert has no change or login event, the Critic checks the asset a ticket covers among the events, not the alert's asset.
v4  v3 plus "a ticket explains only what it covers" (docs/CHANGELOG-ENGINE.md). Set H3 is POST HOC for v4; the clean test is set H4.
     11. each piece of attack evidence is offset by the ticket only if the ticket's change type explains it (a setpoint ticket does not explain
         a safety bypass, a coil write, a logic download or a remote login without MFA); the unexplained share of the ticket's credit is withdrawn;
     12. a parameter write the ticket does not list is beyond the ticket, whatever the ticket's change type;
     13. a ticket held by someone else is strong evidence against a person who holds no ticket (weight 0.5 -> 2.0).
v5  v4 plus four Critic upgrades found necessary by sets H3 and H4 (docs/CHANGELOG-ENGINE.md). Sets H3 and H4 are development sets for v5;
    the clean test is set H5. Each upgrade has its own switch so it can be ablated: CYBERARENA_V5_OFF=revert,foothold,mfa,source
     14. revert    a revert needs an earlier, DIFFERENT write; writing the value a parameter already had is not a revert (bug found on H4A05);
     15. foothold  default-credential logins, suspicious scripts and a safety bypass the ticket does not cover are indicators of compromise
                   independent of the change: the ticket's whole credit is withdrawn, not a share of it;
     16. mfa       a remote login without MFA is never excused by a ticket (a ticket authorises the person, not an unprotected session);
     17. source    a logic download from a host that is not an engineering workstation is evidence against the change (the ticket does not name a host);
         and a report-only flag: confidence 0.45 to 0.60 is marked "analyst review advised" (the verdict itself is unchanged).
v6  v5 plus two upgrades found by policy-conformance fuzzing (src/cyberarena/range/families_fuzz.py): fuzz set FZ1 is v6's development set, FZ2 its clean test.
     19. safety   a safety bypass must be backed by a valid safety-interlock ticket (held by the actor, open window, not self-approved), wherever the bypass happens;
                  without one it is strong evidence and the actor's role credit is withdrawn. (Before v6 a key-switch bypass was never checked against any ticket.)
     20. role     authorisation by role alone does not excuse an unticketed change by anyone but a routine operator (CYBERARENA_V6_OFF=safety,role switches each off).
v2a v2 plus ONE fix found while examining the CybICS miss (written on the hybrid/UI branch; the name was "v3" there, renamed to avoid clashing with v3 above):
     21. alerts  Blue also reads third-party detector alerts (events of kind 'alert') as evidence. In v0 to v6 that kind was missing from the source priority lists,
                 so a detector's alert was never scored. Gate: version.alerts().
v7  v6 plus the same alert-reading fix (21). Kept as a separate name so v0 to v6 behaviour is never edited; v7 = the Critic upgrades of v3 to v6 + alert reading.
Select with the environment variable CYBERARENA_ENGINE=v0|v1|v2|v2a|v3|v4|v5|v6|v7 (default v2) or `cyberarena bench --engine v0`.
The default stays v2 (the demo and every published number use it) until a decision is made.
"""
import os

ENGINES = ("v0", "v1", "v2", "v2a", "v3", "v4", "v5", "v6", "v7")
_engine = os.environ.get("CYBERARENA_ENGINE", "v2")


def set_engine(v: str):
    global _engine
    if v not in ENGINES:
        raise ValueError("engine must be one of " + ", ".join(ENGINES))
    _engine = v


def engine() -> str:
    return _engine


def v1() -> bool:
    """True for v1 and every later version (fixes accumulate)."""
    return _engine in ("v1", "v2", "v2a", "v3", "v4", "v5", "v6", "v7")


def v2() -> bool:
    """True for v2 and every later version (v2a and v7 included)."""
    return _engine in ("v2", "v2a", "v3", "v4", "v5", "v6", "v7")


def v3() -> bool:
    """True for v3 and later. v2a is v2 plus one fix, so it is NOT v3."""
    return _engine in ("v3", "v4", "v5", "v6", "v7")


def v4() -> bool:
    """True for v4 and later."""
    return _engine in ("v4", "v5", "v6", "v7")


def v5() -> bool:
    """True for v5 and later."""
    return _engine in ("v5", "v6", "v7")


def v6() -> bool:
    """True for v6 and v7."""
    return _engine in ("v6", "v7")


def alerts() -> bool:
    """Blue also reads third-party detector alerts as evidence (upgrade 21): v2a and v7."""
    return _engine in ("v2a", "v7")


def feature(name: str) -> bool:
    """A v5 upgrade is on unless it is listed in CYBERARENA_V5_OFF (used only by the ablation study)."""
    off = {x.strip() for x in os.environ.get("CYBERARENA_V5_OFF", "").split(",") if x.strip()}
    return _engine in ("v5", "v6", "v7") and name not in off


def feature6(name: str) -> bool:
    """A v6 upgrade is on unless it is listed in CYBERARENA_V6_OFF (used only by the ablation study)."""
    off = {x.strip() for x in os.environ.get("CYBERARENA_V6_OFF", "").split(",") if x.strip()}
    return _engine in ("v6", "v7") and name not in off
