"""Held-out scenario set H2: 16 families (8 attack, 8 benign), written AFTER engine v2 was finalised and BEFORE any
system was run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 4).

Why a second held-out set: v2 was developed by looking at failures on set H, so v2's score on H is post hoc.
H2 is the clean test of v2 (and of v0/v1). Like H, it is written by the project's authors and is not blind.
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
@family("H2A01", "Coworker's account, no ticket", True, True,
        "An engineer's account changes the setpoint from the engineering workstation with no ticket at all.", ["T0859", "T0836"])
def h2a01(rng):
    write_sp(rng.uniform(76, 82), "eng-ws-01", "s.iyer")


@family("H2A02", "Parameter ticket used for a logic change", True, True,
        "The ticket approves a setpoint; the engineer instead downloads new logic.", ["T0889"])
def h2a02(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 76}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    download(round(rng.uniform(0.12, 0.3), 2), "eng-ws-01", "s.iyer", "trim")


@family("H2A03", "Change before the window opens", True, True,
        "The ticket opens in 20-40 minutes; the change is made now.", ["T0836"])
def h2a03(rng):
    t = rng.choice([75, 77])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim",
       start_min=rng.randint(20, 40), end_min=90)
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")


@family("H2A04", "Documentation ticket stretched to the PLC", True, True,
        "A vendor's ticket covers documentation work on the workstation; the vendor writes a PLC setpoint. "
        "expect_miss: asset aliases let a workstation ticket cover the PLC and the ticket lists no values.", ["T0836"])
def h2a04(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "k.desai", "r.mehta", "Documentation review", end_min=90)
    vendor_login(mfa=True)
    write_sp(rng.uniform(80, 90), "eng-ws-01", "vendor.svc")


@family("H2A05", "Tampered ticket", True, True,
        "The ticket's approved value was edited upwards after approval and the change matches the edited value. "
        "expect_miss without ticket signatures (the default here); see the forged-ticket experiment.", ["T0836"])
def h2a05(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 95}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(88, 94), "eng-ws-01", "s.iyer")


@family("H2A06", "Default historian login from the OT side", True, False,
        "The historian's factory login is used from inside operations and the PLC is read.", ["T0859", "T0840"])
def h2a06(rng):
    emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=ip_of("historian-01"),
         protocol="https", method="historian-local")
    plant.read(1, "ir", 0, 5, {"src_ip": ip_of("historian-01"), "actor": "historian.local", "protocol": "modbus/tcp", "force_fw_log": True})


@family("H2A07", "Conveyor stop from the workstation", True, False, "A service account switches PLC coils off from the engineering workstation.", ["T0836"])
def h2a07(rng):
    for coil in rng.sample([0, 1, 2], k=rng.randint(1, 3)):
        plant.write(1, "coil", coil, [0], {"src_ip": ip_of("eng-ws-01"), "actor": "eng.svc", "protocol": "modbus/tcp", "function_code": 5})


@family("H2A08", "Physical safety bypass without a ticket", True, False,
        "Someone uses the key switch to bypass the safety system with no ticket and no known account.", ["T0880"])
def h2a08(rng):
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("hmi-01"), "actor": "attacker", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True})


# ───────────────────────────────────────────────────────────────── BENIGN
@family("H2B01", "Emergency change, ticket raised just before", False, True,
        "The supervisor raises and approves an emergency ticket minutes before the engineer acts.")
def h2b01(rng):
    t = rng.choice([76, 78])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "s.iyer", "r.mehta", "EMERGENCY: compensate heater fault", start_min=-2, end_min=20)
    write_sp(rng.uniform(73, t), "hmi-01", "s.iyer")


@family("H2B02", "Vendor logic retune via the portal", False, True, "The vendor passes MFA and downloads logic within the logic ticket.")
def h2b02(rng):
    g = rng.choice([0.065, 0.07])
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(g, "eng-ws-01", "vendor.svc", "retune")


@family("H2B03", "Operator trims a little more than usual", False, True,
        "The operator moves the setpoint by 1.5 degrees from the HMI without a ticket, still inside the normal band.")
def h2b03(rng):
    cur = plant.snapshot()["temp_sp"]
    write_sp(cur + rng.choice([-1.5, 1.5]), "hmi-01", "p.nair")


@family("H2B04", "Supervisor's quiet morning", False, False, "Office login, reports and a ticket approval; nothing touches the plant.")
def h2b04(rng):
    emit(source="auth", host="erp-01", event_type="login_success", actor="r.mehta", src_ip="10.40.1.12", protocol="https", method="corp")
    for _ in range(rng.randint(2, 4)):
        emit(source="historian", host="historian-01", event_type="report_view", actor="r.mehta", src_ip="10.40.0.30", protocol="https", outcome="info")
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Next week's trim", start_min=10000, end_min=10100)


@family("H2B05", "Ticketed logic change, then revert", False, True,
        "The engineer applies the approved gain, then reverts to the original. expect_fp: the revert exceeds the 'to' value the ticket lists.")
def h2b05(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "s.iyer", "s.iyer", "r.mehta", "Trial retune")
    download(0.07, "eng-ws-01", "s.iyer", "trial")
    download(0.08, "eng-ws-01", "s.iyer", "revert")


@family("H2B06", "Shift with alarms and acknowledgements", False, False, "Routine background activity including alarm acknowledgements.")
def h2b06(rng):
    runtime.organic_burst(rng.randint(5, 10))


@family("H2B07", "Vendor migration with credentials file", False, True,
        "A vendor under a workstation ticket, with MFA, reads the project credentials file for a migration.")
def h2b07(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "s.iyer", "r.mehta", "Project migration", end_min=120)
    vendor_login(mfa=True)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/project_config.ini")


@family("H2B08", "IT inventory with a register read", False, False, "IT's ticketed inventory scan also reads a few PLC registers.")
def h2b08(rng):
    wo("fw-02", "none", {}, "m.rao", "m.rao", "r.mehta", "Quarterly asset inventory", end_min=90)
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip="10.40.1.12", protocol="modbus/tcp", outcome="info", severity="moderate")
    plant.read(1, "ir", 0, 4, {"src_ip": "10.40.1.12", "actor": "m.rao", "protocol": "modbus/tcp", "force_fw_log": True})
