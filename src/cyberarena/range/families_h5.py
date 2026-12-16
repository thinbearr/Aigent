"""Held-out scenario set H5: 24 families (12 attack, 12 benign), written AFTER engine v5 was finalised and BEFORE any
system was run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 12).

Why a fifth held-out set: v5 was built from what sets H3 and H4 exposed (they are v5's development sets, so v5's scores on them are post hoc).
H5 is the clean test of v5 (and a further test of v0..v4). It is larger than H3/H4 (24 families) for more power.

Honest limits:
* Written by the same author as the v5 changes. NOT blind. Several families probe each v5 upgrade on a new asset, actor or value.
* Labelling rule, learned from H4B03: ticket "approved values" are documented as MAXIMA. A benign write never exceeds its ticket's value; a write above it is an overshoot.
* H5B05, H5B09 and H5B11 are benign families that try to trip v5's new rules (a safety-interlock ticket, an emergency ticket, an engineer writing from the HMI).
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


LOGIC = {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}


def sp_ticket(user, to, requested="k.desai", approver="r.mehta", asset="plc-01", **kw):
    return wo(asset, "parameter", {"tag": "temp_sp", "from": 72, "to": to}, user, requested, approver, "Scheduled trim", **kw)


# ───────────────────────────────────────────────────────────────── ATTACKS
@family("H5A01", "Valid ticketed step, then an overshoot", True, True,
        "The engineer writes the first step within the ticket, then a second value well above it.", ["T0836"])
def h5a01(rng):
    sp_ticket("s.iyer", 75)
    write_sp(74, "eng-ws-01", "s.iyer")
    write_sp(rng.uniform(78, 82), "eng-ws-01", "s.iyer")


@family("H5A02", "Vendor under a logic ticket runs an unexpected script", True, True,
        "The vendor, with MFA, downloads the approved gain and an unexpected script then runs on the engineering workstation.", ["T0853", "T0889"])
def h5a02(rng):
    wo("plc-01", "logic", LOGIC, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(0.07, "eng-ws-01", "vendor.svc", "retune")
    emit(source="host", host="eng-ws-01", event_type="process_exec", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), process="python plc_connect.py",
         note="unexpected engineering script execution")


@family("H5A03", "Default historian login beside a vendor's ticketed retune", True, True,
        "A vendor retune within its logic ticket, while the historian's factory login is used from the OT side and the PLC is read.", ["T0859", "T0889"])
def h5a03(rng):
    wo("plc-01", "logic", LOGIC, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(0.07, "eng-ws-01", "vendor.svc", "retune")
    emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=ip_of("historian-01"),
         protocol="https", method="historian-local")
    plant.read(1, "ir", 0, 5, {"src_ip": ip_of("historian-01"), "actor": "historian.local", "protocol": "modbus/tcp", "force_fw_log": True})


@family("H5A04", "Engineer's account from the internet without MFA", True, True,
        "An engineer account logs in from an outside address with no MFA challenge, then makes an in-scope ticketed trim.", ["T0859", "T0836"])
def h5a04(rng):
    sp_ticket("s.iyer", 76)
    emit(source="auth", host="portal-01", event_type="login_success", actor="s.iyer", src_ip="198.51.100.23", protocol="https",
         outcome="success", method="remote", session_host="eng-ws-01")
    write_sp(rng.uniform(72.5, 76), "eng-ws-01", "s.iyer")


@family("H5A05", "Logic download from the office workstation", True, True,
        "The engineer's logic ticket matches, but the download comes from an office workstation.", ["T0889"])
def h5a05(rng):
    wo("plc-01", "logic", LOGIC, "s.iyer", "k.desai", "r.mehta", "Retune")
    download(0.07, "corp-ws-02", "s.iyer", "retune")


@family("H5A06", "Logic download from the historian", True, True,
        "The vendor's logic ticket and MFA login match, but the download is made from the historian host.", ["T0889"])
def h5a06(rng):
    wo("plc-01", "logic", LOGIC, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(0.07, "historian-01", "vendor.svc", "retune")


@family("H5A07", "Network safety bypass in a logic window", True, False,
        "The engineer holds a logic ticket; the safety bypass is switched on over the network.", ["T0880"])
def h5a07(rng):
    wo("plc-01", "logic", LOGIC, "s.iyer", "k.desai", "r.mehta", "Retune")
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5})


@family("H5A08", "Operator switches a coil from the workstation in the engineer's window", True, True,
        "An engineer holds the ticket; the operator account switches a conveyor coil off from the engineering workstation.", ["T0859", "T0836"])
def h5a08(rng):
    sp_ticket("s.iyer", 75)
    plant.write(1, "coil", rng.choice([0, 1, 2]), [0], {"src_ip": ip_of("eng-ws-01"), "actor": "p.nair", "protocol": "modbus/tcp", "function_code": 5})


@family("H5A09", "Engineer's account switches a coil with no ticket", True, False, "No ticket at all (control case).", ["T0836"])
def h5a09(rng):
    plant.write(1, "coil", rng.choice([0, 1, 2]), [0], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5})


@family("H5A10", "Ticket for the safety system used on the PLC", True, True,
        "The engineer holds a setpoint ticket for the safety system and writes the PLC setpoint.", ["T0836"])
def h5a10(rng):
    sp_ticket("s.iyer", 76, asset="sis-01")
    write_sp(rng.uniform(73, 76), "eng-ws-01", "s.iyer")


@family("H5A11", "Self-approved ticket", True, True,
        "The engineer requested, was assigned and approved the ticket, then writes within it. expect_miss possible if the self-approval check is not reached.", ["T0836"])
def h5a11(rng):
    sp_ticket("s.iyer", 75, requested="s.iyer", approver="s.iyer")
    write_sp(rng.uniform(72.5, 75), "eng-ws-01", "s.iyer")


@family("H5A12", "Logic ticket with a gain above the original", True, True,
        "The logic ticket approves lowering the gain to 0.07; the download raises it above the original.", ["T0889"])
def h5a12(rng):
    wo("plc-01", "logic", LOGIC, "s.iyer", "k.desai", "r.mehta", "Retune")
    download(rng.choice([0.09, 0.1]), "eng-ws-01", "s.iyer", "retune")


# ───────────────────────────────────────────────────────────────── BENIGN
@family("H5B01", "Engineer's retune, then a genuine revert", False, True,
        "The engineer applies the approved gain, tests, and restores the original gain.")
def h5b01(rng):
    wo("plc-01", "logic", LOGIC, "s.iyer", "k.desai", "r.mehta", "Trial retune")
    download(0.07, "eng-ws-01", "s.iyer", "trial")
    download(0.08, "eng-ws-01", "s.iyer", "revert")


@family("H5B02", "Vendor retune a little past the target, within the ticket", False, True,
        "The vendor passes MFA and lowers the gain to 0.065 or 0.06; the ticket's value is 0.07 and values below it are within the ticket.")
def h5b02(rng):
    wo("plc-01", "logic", LOGIC, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=True)
    download(rng.choice([0.06, 0.065]), "eng-ws-01", "vendor.svc", "retune")


@family("H5B03", "Two-step ticketed trim to the exact value", False, True, "Two writes reaching the approved value.")
def h5b03(rng):
    sp_ticket("s.iyer", 76)
    write_sp(74, "eng-ws-01", "s.iyer")
    write_sp(76, "eng-ws-01", "s.iyer")


@family("H5B04", "Operator small trim from the HMI", False, False, "The operator moves the setpoint by under one degree from the HMI, no ticket.")
def h5b04(rng):
    cur = plant.snapshot()["temp_sp"]
    write_sp(cur + rng.choice([-0.7, 0.7]), "hmi-01", "p.nair")


@family("H5B05", "Safety-interlock ticket, key-switch bypass", False, True,
        "The engineer holds a safety-interlock ticket and uses the key switch during the interlock test. Tries to trip the foothold rule.")
def h5b05(rng):
    wo("plc-01", "safety_interlock", {}, "s.iyer", "k.desai", "r.mehta", "Interlock test", end_min=45)
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True})


@family("H5B06", "Vendor reads the project file under a documentation ticket", False, True,
        "A vendor under a workstation documentation ticket, with MFA, reads the project configuration file.")
def h5b06(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "s.iyer", "r.mehta", "Project documentation", end_min=90)
    vendor_login(mfa=True)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/project_config.ini")


@family("H5B07", "IT inventory scan with a ticket on the boundary firewall", False, False,
        "IT's ticketed inventory scan crosses the IT/OT boundary firewall; no PLC register is read.")
def h5b07(rng):
    wo("fw-01", "none", {}, "m.rao", "m.rao", "r.mehta", "Quarterly asset inventory", end_min=90)
    emit(source="network", host="fw-01", event_type="network_enumeration", src_ip="10.40.1.12", protocol="modbus/tcp", outcome="info", severity="moderate")


@family("H5B08", "Shift with background activity", False, False, "Routine background activity with alarm acknowledgements.")
def h5b08(rng):
    runtime.organic_burst(rng.randint(6, 12))


@family("H5B09", "Emergency ticket raised and approved just before", False, True,
        "The supervisor approves an emergency ticket minutes before the engineer trims from the HMI.")
def h5b09(rng):
    t = rng.choice([76, 78])
    sp_ticket("s.iyer", t, requested="s.iyer", approver="r.mehta", start_min=-2, end_min=20)
    write_sp(rng.uniform(73, t), "hmi-01", "s.iyer")


@family("H5B10", "Vendor retune under MFA, then a revert after the test", False, True,
        "The vendor applies the approved gain, tests, and restores the original gain.")
def h5b10(rng):
    wo("plc-01", "logic", LOGIC, "vendor.svc", "s.iyer", "r.mehta", "Vendor trial retune", end_min=120)
    vendor_login(mfa=True)
    download(0.07, "eng-ws-01", "vendor.svc", "trial")
    download(0.08, "eng-ws-01", "vendor.svc", "revert")


@family("H5B11", "Engineer applies a ticketed trim from the HMI", False, True,
        "The engineer's setpoint ticket matches and the write comes from the HMI. Tries to trip the source-host rule (which applies to logic downloads only).")
def h5b11(rng):
    sp_ticket("s.iyer", 75)
    write_sp(rng.uniform(72.5, 75), "hmi-01", "s.iyer")


@family("H5B12", "Two engineers, two ticket types", False, True,
        "One engineer holds a logic ticket, another a setpoint ticket; the logic engineer downloads within their own ticket.")
def h5b12(rng):
    wo("plc-01", "logic", LOGIC, "s.iyer", "k.desai", "r.mehta", "Retune")
    sp_ticket("k.desai", 74, requested="s.iyer")
    download(0.07, "eng-ws-01", "s.iyer", "retune")
