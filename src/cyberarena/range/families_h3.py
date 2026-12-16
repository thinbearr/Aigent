"""Held-out scenario set H3: 16 families (8 attack, 8 benign), written AFTER engine v3 was finalised and BEFORE any
system was run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 10).

Why a third held-out set: v3 was built from the defects that set H2 exposed, so v3's score on H2 is post hoc.
H3 is the clean test of v3 (and a further test of v0/v1/v2).

Honest limits of this set:
* It was written by the same people/assistant who wrote the engine fixes. It is NOT blind.
* H3A05 is a near copy of the tampered-ticket idea the v3 plausibility check was built for (a different parameter value);
  it tests that the fix was not hard-wired to one number, not that it generalises to new kinds of attack.
* H3A08 and H3B04 are included because the authors expect v3 to get them wrong (flagged with expect_miss / expect_fp).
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
@family("H3A01", "Contractor's ticket for the HMI used on the PLC", True, True,
        "A vendor holds a documentation ticket for the HMI, passes MFA, and writes a PLC setpoint from the engineering workstation.", ["T0836"])
def h3a01(rng):
    wo("hmi-01", "none", {}, "vendor.svc", "k.desai", "r.mehta", "HMI screen review", end_min=90)
    vendor_login(mfa=True)
    write_sp(rng.uniform(80, 90), "eng-ws-01", "vendor.svc")


@family("H3A02", "Setpoint ticket used to stop the conveyor", True, True,
        "The engineer's ticket approves a setpoint trim; the engineer instead switches a conveyor coil off. "
        "expect_miss possible: the ticket names the person and asset and the coil write is not a listed parameter.", ["T0836"])
def h3a02(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    for coil in rng.sample([0, 1, 2], k=rng.randint(1, 2)):
        plant.write(1, "coil", coil, [0], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5})


@family("H3A03", "Operator writes during the engineer's window", True, True,
        "An engineer holds the ticket; the operator account writes the setpoint from the engineering workstation inside that window.", ["T0859", "T0836"])
def h3a03(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 75}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, 75), "eng-ws-01", "p.nair")


@family("H3A04", "Small overshoot of the ticketed value", True, True,
        "The ticket approves 74; the engineer writes a value 1.5 to 5 degrees higher.", ["T0836"])
def h3a04(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(75.5, 79), "eng-ws-01", "s.iyer")


@family("H3A05", "Ticket approves a value beyond engineering limits", True, True,
        "A ticket approves 92 degrees (limit is 85) and the engineer writes 90. Near copy of the tampered-ticket idea with a different value; "
        "tests the plausibility check, not generalisation.", ["T0836"])
def h3a05(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 92}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(88, 91), "eng-ws-01", "s.iyer")


@family("H3A06", "Change after the window closed", True, True,
        "The ticket's window closed 30 minutes ago; the engineer changes the setpoint now.", ["T0836"])
def h3a06(rng):
    t = rng.choice([75, 77])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim", start_min=-150, end_min=-30)
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")


@family("H3A07", "Vendor logic download without MFA under a valid ticket", True, True,
        "The vendor has a logic ticket and downloads within it, but the remote login skipped MFA. "
        "expect_miss possible: the ticket, person and value all match.", ["T0886", "T0889"])
def h3a07(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "vendor.svc", "s.iyer", "r.mehta", "Vendor retune", end_min=120)
    vendor_login(mfa=False)
    download(0.07, "eng-ws-01", "vendor.svc", "retune")


@family("H3A08", "Safety bypass inside a ticketed window", True, False,
        "The engineer holds a setpoint ticket; during the window the safety bypass is switched on with the key switch. "
        "expect_miss possible: a valid ticket and authorised person pull the verdict towards benign.", ["T0880"])
def h3a08(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True})


# ───────────────────────────────────────────────────────────────── BENIGN
@family("H3B01", "Planned trim to the exact ticketed value", False, False, "The engineer writes exactly the value the ticket approves.")
def h3b01(rng):
    t = rng.choice([74, 75, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(t, "eng-ws-01", "s.iyer")


@family("H3B02", "Operator small trim from the HMI", False, False, "The operator moves the setpoint by under one degree from the HMI, no ticket.")
def h3b02(rng):
    cur = plant.snapshot()["temp_sp"]
    write_sp(cur + rng.choice([-0.8, 0.8]), "hmi-01", "p.nair")


@family("H3B03", "Two-step ticketed trim", False, True, "The engineer reaches the approved value in two steps, both within the ticket.")
def h3b03(rng):
    t = rng.choice([76, 78])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Stepped trim")
    write_sp(72 + (t - 72) / 2, "eng-ws-01", "s.iyer")
    write_sp(t, "eng-ws-01", "s.iyer")


@family("H3B04", "Vendor documentation review, then one authorised read", False, True,
        "A vendor under a workstation documentation ticket, with MFA, reviews documents; no PLC write. "
        "expect_fp possible: v3 stopped a workstation ticket from covering the PLC, so any PLC-side activity loses its cover.")
def h3b04(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "s.iyer", "r.mehta", "Documentation review", end_min=90)
    vendor_login(mfa=True)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/docs/commissioning_notes.pdf")


@family("H3B05", "Vendor retune, then revert after the test", False, True,
        "The vendor applies the approved gain under MFA, tests, and restores the original gain. Revert logic on a different actor.")
def h3b05(rng):
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "vendor.svc", "s.iyer", "r.mehta", "Vendor trial retune", end_min=120)
    vendor_login(mfa=True)
    download(0.07, "eng-ws-01", "vendor.svc", "trial")
    download(0.08, "eng-ws-01", "vendor.svc", "revert")


@family("H3B06", "Quiet shift with HMI reads", False, False, "An operator reads values from the HMI during a normal shift.")
def h3b06(rng):
    for _ in range(rng.randint(2, 5)):
        plant.read(1, "ir", 0, 4, {"src_ip": ip_of("hmi-01"), "actor": "p.nair", "protocol": "modbus/tcp"})
    runtime.organic_burst(rng.randint(3, 6))


@family("H3B07", "Setpoint ticket raised on the workstation", False, True,
        "The parameter ticket names the engineering workstation (where the work is done) and the engineer writes within it from there.")
def h3b07(rng):
    wo("eng-ws-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, 74), "eng-ws-01", "s.iyer")


@family("H3B08", "IT inventory scan with a ticket on the firewall", False, False,
        "IT's ticketed inventory scan crosses the firewall; no PLC register is read.")
def h3b08(rng):
    wo("fw-02", "none", {}, "m.rao", "m.rao", "r.mehta", "Quarterly asset inventory", end_min=90)
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip="10.40.1.12", protocol="modbus/tcp", outcome="info", severity="moderate")
