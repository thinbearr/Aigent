"""Held-out scenario set H4: 16 families (8 attack, 8 benign), written AFTER engine v4 was finalised and BEFORE any
system was run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 11).

Why a fourth held-out set: v4 was built from what set H3 exposed (attacks hidden inside valid tickets), so v4's score on H3 is post hoc.
H4 is the clean test of v4 (and a further test of v0..v3).

Honest limits:
* Written by the same author as the v4 changes. NOT blind.
* Several benign families are designed to trip v4's new rules (H4B01, H4B02, H4B05, H4B07). Several attack families probe ideas v4 does NOT
  implement (H4A03 remote login without MFA under a parameter ticket, H4A07 unusual source host). Those are expected misses.
Families marked expect_miss / expect_fp describe a failure the authors expect, included on purpose.
"""
from __future__ import annotations

from .families import Family, download, vendor_login, wo, write_sp
from .kaveri import runtime
from .kaveri.events import emit
from .kaveri.plant.sim import plant
from .kaveri.topology import ip_of

REGISTRY: dict[str, Family] = {}


def family(key, name, attack, hard, description, techniques=(), flags_=None):
    def deco(fn):
        REGISTRY[key] = Family(key, name, attack, hard, description, fn, tuple(techniques), flags_)
        return fn
    return deco


# ───────────────────────────────────────────────────────────────── ATTACKS
@family("H4A01", "Logic ticket used for a setpoint write", True, True,
        "The ticket approves a logic gain change; the engineer instead writes a high setpoint.", ["T0836"])
def h4a01(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "s.iyer", "k.desai", "r.mehta", "Retune")
    write_sp(rng.uniform(78, 84), "eng-ws-01", "s.iyer")


@family("H4A02", "Ticketed trim covering a default-credential foothold", True, True,
        "The engineer makes an in-scope ticketed trim while the historian's factory login is used from the OT side and the PLC is read.",
        ["T0859", "T0840"])
def h4a02(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 75}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, 74.5), "eng-ws-01", "s.iyer")
    emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=ip_of("historian-01"),
         protocol="https", method="historian-local")
    plant.read(1, "ir", 0, 5, {"src_ip": ip_of("historian-01"), "actor": "historian.local", "protocol": "modbus/tcp", "force_fw_log": True})


@family("H4A03", "Vendor without MFA writes within a parameter ticket", True, True,
        "The vendor holds a setpoint ticket and writes within it, but the remote login skipped MFA. "
        "expect_miss possible: person, ticket and value all match; v4 does not demand MFA.", ["T0886", "T0836"])
def h4a03(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 76}, "vendor.svc", "s.iyer", "r.mehta", "Vendor trim", end_min=120)
    vendor_login(mfa=False)
    write_sp(rng.uniform(72.5, 76), "eng-ws-01", "vendor.svc")


@family("H4A04", "Network safety bypass inside a ticketed window", True, False,
        "The engineer holds a setpoint ticket; the safety bypass is switched on over the network.", ["T0880"])
def h4a04(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5})


@family("H4A05", "Coil start under a setpoint ticket", True, True,
        "The ticket approves a setpoint trim; the engineer instead switches a conveyor coil on.", ["T0836"])
def h4a05(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    for coil in rng.sample([0, 1, 2], k=rng.randint(1, 2)):
        plant.write(1, "coil", coil, [1], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5})


@family("H4A06", "Half-degree overshoot at the top of the range", True, True,
        "The ticket approves 84 degrees; the engineer writes a value half a degree to two degrees above it.", ["T0836"])
def h4a06(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 84}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(84.5, 85.0), "eng-ws-01", "s.iyer")


@family("H4A07", "Logic download from an unusual host under a logic ticket", True, True,
        "The logic ticket matches the person and the value, but the download comes from the HMI host. "
        "expect_miss: v4 has no source-host check.", ["T0889"])
def h4a07(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "s.iyer", "k.desai", "r.mehta", "Retune")
    download(0.07, "hmi-01", "s.iyer", "retune")


@family("H4A08", "Engineer's account at night with no ticket", True, False,
        "An engineer's account writes the setpoint from the workstation with no ticket (control case).", ["T0859", "T0836"])
def h4a08(rng):
    write_sp(rng.uniform(76, 80), "eng-ws-01", "s.iyer")


# ───────────────────────────────────────────────────────────────── BENIGN
@family("H4B01", "Legitimate safety-interlock ticket", False, True,
        "The engineer holds a safety-interlock ticket and uses the key switch to bypass during the test.")
def h4b01(rng):
    wo("plc-01", "safety_interlock", {}, "s.iyer", "k.desai", "r.mehta", "Interlock test", end_min=45)
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True})


@family("H4B02", "Operator's routine trim during the engineer's window", False, True,
        "An engineer holds a ticket; the operator makes a routine under-one-degree trim from the HMI in the same window. "
        "expect_fp possible: v4 weighs 'ticket held by someone else' strongly.")
def h4b02(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 75}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    cur = plant.snapshot()["temp_sp"]
    write_sp(cur + rng.choice([-0.6, 0.6]), "hmi-01", "p.nair")


@family("H4B03", "Vendor retune under MFA", False, True, "The vendor passes MFA and downloads logic within its logic ticket.")
def h4b03(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.075}, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(rng.choice([0.075, 0.078]), "eng-ws-01", "vendor.svc", "retune")


@family("H4B04", "Two tickets on the same asset", False, True,
        "Two engineers hold overlapping tickets for the PLC; one of them writes within their own ticket.")
def h4b04(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 75}, "s.iyer", "k.desai", "r.mehta", "Trim A")
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "k.desai", "s.iyer", "r.mehta", "Trim B")
    write_sp(rng.uniform(72.5, 74), "eng-ws-01", "k.desai")


@family("H4B05", "Vendor reads the handover notes under a documentation ticket", False, True,
        "A vendor under a workstation ticket, with MFA, reads the handover file. expect_fp possible: 'handover' is on the sensitive list.")
def h4b05(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "s.iyer", "r.mehta", "Handover review", end_min=90)
    vendor_login(mfa=True)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/handover_2026.txt")


@family("H4B06", "Ticketed value written twice", False, False, "The engineer writes the approved value, checks, and writes it again.")
def h4b06(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(74, "eng-ws-01", "s.iyer")
    write_sp(74, "eng-ws-01", "s.iyer")


@family("H4B07", "IT scan with a register read from the office", False, False,
        "IT's ticketed inventory scan on the firewall also reads PLC registers from the office workstation. "
        "expect_fp: the same situation v2 and v3 got wrong (H2B08).")
def h4b07(rng):
    wo("fw-02", "none", {}, "m.rao", "m.rao", "r.mehta", "Annual asset inventory", end_min=90)
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip="10.40.1.12", protocol="modbus/tcp", outcome="info", severity="moderate")
    plant.read(1, "ir", 0, 3, {"src_ip": "10.40.1.12", "actor": "m.rao", "protocol": "modbus/tcp", "force_fw_log": True})


@family("H4B08", "Shift with background activity", False, False, "Routine background activity with alarm acknowledgements.")
def h4b08(rng):
    runtime.organic_burst(rng.randint(6, 12))
