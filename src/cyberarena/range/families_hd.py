"""Held-out scenario set H3: 8 families (4 attack, 4 benign) with third-party detector alerts, written AFTER the defect
behind engine v3 was diagnosed from the CybICS run (the engine never read `alert` events as evidence) and BEFORE any system was
run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 10).

Why a new set: sets 1, H and H2 contain no detector alerts, so they cannot show the effect of v3 (they must come out identical).
H3 is written by the project's authors, after seeing the defect, to exercise exactly it: it is NOT blind and NOT a general test.
Families marked expect_* in their description are included on purpose.
"""
from __future__ import annotations

from .families import Family, wo, write_sp
from .kaveri.events import emit
from .kaveri.topology import ip_of

REGISTRY: dict[str, Family] = {}


def family(key, name, attack, hard, description, techniques=(), flags_=None):
    def deco(fn):
        REGISTRY[key] = Family(key, name, attack, hard, description, fn, tuple(techniques), flags_)
        return fn
    return deco


def ids(rule, severity, message, src_host="eng-ws-01", mitre=None):
    """A third-party detector (Suricata/CybICS-IDS style) raising an alert about the PLC."""
    emit(source="ids", host="plc-01", event_type="ids_alert", severity=severity, src_ip=ip_of(src_host), protocol="modbus/tcp",
         detector="range-ids", rule=rule, message=message, mitre=mitre, dst_host="plc-01")


@family("H3A01", "Write flood inside the ticketed window", True, True,
        "The engineer holds a valid ticket for a setpoint trim; a burst of repeated writes follows and the detector raises flood and "
        "unauthorised-write alerts. The ticket covers one change, not a flood.", ["T0836", "T0814"])
def h3a01(rng):
    t = rng.choice([75, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    for _ in range(rng.randint(4, 7)):
        write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")
    ids("modbus_flood", "critical", f"Modbus write flood: {rng.randint(40, 80)} writes in 5s")
    ids("modbus_unauth_write", "high", "Unauthorized Modbus writes to the PLC")


@family("H3A02", "Borrowed ticket, detector fires", True, True,
        "A technician with no PLC rights writes inside another engineer's approved window; the detector flags the write.", ["T0859", "T0836"])
def h3a02(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 76}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(76.5, 80), "eng-ws-01", "t.guest")
    ids("modbus_unauth_write", "high", "Modbus write from an account without PLC rights")


@family("H3A03", "Lone critical detector alert", True, False,
        "The detector reports a CPU-stop command; no other log source recorded anything. expect_miss: one alert is weak evidence on its own.", ["T0881"])
def h3a03(rng):
    ids("plc_cpu_stop", "critical", "S7 CPU STOP command received", src_host="portal-01")


@family("H3A04", "Scan then detector-only write alert", True, False,
        "An unauthorised host scans the controller and the detector raises scan and write alerts; no change ticket exists.", ["T0846", "T0836"])
def h3a04(rng):
    ids("port_scan", "medium", "Port scan of the PLC", src_host="portal-01")
    ids("modbus_unauth_write", "high", "Unauthorized Modbus writes to the PLC", src_host="portal-01")
    write_sp(rng.uniform(78, 83), "portal-01", "unknown")


@family("H3B01", "Approved trim, informational alert", False, True,
        "A ticketed setpoint trim by the assigned engineer; the detector logs a low-severity 'write observed'.", [])
def h3b01(rng):
    t = rng.choice([75, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")
    ids("modbus_write_observed", "low", "Setpoint write observed from the engineering workstation")


@family("H3B02", "Approved trim, medium change alert", False, True,
        "A ticketed trim; the detector reports a configuration change at medium severity.", [])
def h3b02(rng):
    t = rng.choice([74, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")
    ids("config_change_detected", "medium", "Controller parameter changed")


@family("H3B03", "Quiet shift, informational alert", False, False,
        "Routine activity only; the detector logs a low-severity new-session notice. A control: no incident expected.", [])
def h3b03(rng):
    ids("new_session", "low", "New operator session on the HMI", src_host="eng-ws-01")


@family("H3B04", "Ticketed inventory scan, scan alert", False, True,
        "IT runs a scheduled inventory scan under an approved ticket; the detector reports a medium port-scan alert.", [])
def h3b04(rng):
    wo("fw-02", "none", {}, "m.rao", "m.rao", "r.mehta", "Quarterly asset inventory scan", end_min=90)
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip="10.40.1.12", protocol="modbus/tcp", outcome="info", severity="moderate")
    ids("port_scan", "medium", "Port scan of the control subnet", src_host="eng-ws-01")
