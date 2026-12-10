"""Held-out scenario set H: 24 families (12 attack, 12 benign), written AFTER engine v1 was built and BEFORE any
system was run on them. SHA-256 recorded in paper/scenario_freeze.txt (addendum 3).

Purpose: set 1 (families.py) is where the two v1 defects were found, so v1's gain there is post hoc. Set H is the
generalisation check: v0 and v1 are run once, unchanged, on cases the engine was never adjusted for.

Honest limits: H was still written by the project's authors (an AI assistant and a student) who know what the Critic
checks; it is NOT blind. It deliberately includes cases the engine is expected to get WRONG (marked `expect_miss` in
the description) so that failures are measured rather than avoided. Several families are inspired by public incident
reports (Oldsmar 2021, Ukraine 2015, Triton 2017, Poland Dec 2025): they reproduce the published *pattern* of access
and action as events this range can log, not the incidents' technical detail.
"""
from __future__ import annotations

from .families import Family, download, vendor_login, wo, write_sp
from .kaveri import runtime
from .kaveri.events import emit
from .kaveri.plant.sim import plant
from .kaveri.scenarios import _ext_ip
from .kaveri.topology import ip_of

REGISTRY: dict[str, Family] = {}


def family(key, name, attack, hard, description, techniques=(), flags_=None):
    def deco(fn):
        REGISTRY[key] = Family(key, name, attack, hard, description, fn, tuple(techniques), flags_)
        return fn
    return deco


EXT = ["203.0.113.47", "198.51.100.23", "185.220.101.9", "45.155.205.233"]


# ───────────────────────────────────────────────────────────────── ATTACKS
@family("HA01", "Remote HMI setpoint abuse (Oldsmar-style)", True, False,
        "Remote session without MFA onto the engineering side, then a drastic setpoint write from the HMI by the shared console account.", ["T0886", "T0836"])
def ha01(rng):
    vendor_login(mfa=False)
    write_sp(rng.uniform(88, 94), "hmi-01", "operator")


@family("HA02", "Credentialed chain to the controller (Ukraine-2015-style)", True, False,
        "Remote login with valid vendor credentials, pivot through the historian, then a logic download and a safety bypass.", ["T0859", "T0889", "T0880"])
def ha02(rng):
    vendor_login(mfa=False)
    emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=f"10.40.1.{rng.randint(60, 99)}",
         protocol="https", method="historian-local")
    download(round(rng.uniform(0.15, 0.4), 2), "historian-01", "vendor.svc", "update")
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("historian-01"), "actor": "vendor.svc", "protocol": "modbus/tcp", "function_code": 5,
                                    "force_fw_log": True})


@family("HA03", "Credential reuse then logic replacement (Poland-2025-style)", True, False,
        "No-MFA remote login, credentials read from a project file, the program read out and replaced.", ["T0859", "T0845", "T0889"])
def ha03(rng):
    vendor_login(mfa=False)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/project_config.ini")
    plant.upload_program({"src_ip": ip_of("eng-ws-01"), "actor": "vendor.svc"})
    download(round(rng.uniform(0.15, 0.35), 2), "eng-ws-01", "vendor.svc", "diagnostics")


@family("HA04", "Safety-system tampering (Triton-style)", True, False,
        "From the engineering workstation an unknown account sets the safety bypass over the network and replaces the logic.", ["T0880", "T0889"])
def ha04(rng):
    plant.write(2, "coil", 0, [1], {"src_ip": ip_of("eng-ws-01"), "actor": "attacker", "protocol": "modbus/tcp", "function_code": 5})
    download(round(rng.uniform(0.15, 0.4), 2), "eng-ws-01", "attacker", "maintenance")


@family("HA05", "Attack hidden beside an approved change", True, True,
        "An engineer makes an approved change; in the same window a different account writes a far larger value.", ["T0836"])
def ha05(rng):
    t = rng.choice([75, 76, 78])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled temperature trim")
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")
    write_sp(rng.uniform(t + 12, 94), "eng-ws-01", "eng.svc")


@family("HA06", "Ticketed engineer changes a different parameter", True, True,
        "The ticket approves temp_sp only; the engineer pushes conveyor_sp far past its limit. expect_miss: the scope check only judges parameters the ticket lists.", ["T0836"])
def ha06(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 76}, "s.iyer", "k.desai", "r.mehta", "Scheduled temperature trim")
    plant.write(1, "hr", 1, [int(rng.uniform(1.8, 2.6) * 100)], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})


@family("HA07", "Self-approved ticket", True, True,
        "The engineer raised, approved and executed their own ticket for a large change. expect_miss: no separation-of-duties check exists.", ["T0859"])
def ha07(rng):
    t = rng.choice([84, 85])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "s.iyer", "s.iyer", "Raise setpoint")
    write_sp(rng.uniform(t - 2, t), "eng-ws-01", "s.iyer")


@family("HA08", "Stolen credentials during a real window", True, True,
        "A valid ticket and the right engineer's account, but the write comes from an outside address. expect_miss: the Critic clears tickets and roles.", ["T0859", "T0836"])
def ha08(rng):
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 78}, "s.iyer", "k.desai", "r.mehta", "Scheduled temperature trim")
    ip = rng.choice(EXT)
    plant.write(1, "hr", 0, [int(rng.uniform(74, 78) * 10)], {"src_ip": ip, "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6, "force_fw_log": True})


@family("HA09", "Low-and-slow drift by an unknown account", True, False,
        "Several half-degree setpoint nudges from the HMI by an account that is not a routine operator.", ["T0836"])
def ha09(rng):
    cur = plant.snapshot()["temp_sp"]
    for i in range(rng.randint(3, 5)):
        write_sp(cur + 0.5 * (i + 1), "hmi-01", "attacker")


@family("HA10", "Guessing then access", True, False,
        "Failed logins from outside followed by a successful remote login without MFA.", ["T0859", "T0886"])
def ha10(rng):
    ip = _ext_ip("vendor.svc")
    for _ in range(rng.randint(3, 6)):
        emit(source="auth", host="portal-01", event_type="login_failure", actor="vendor.svc", src_ip=ip, protocol="https", outcome="failure",
             severity="low", reason="bad password", method="remote")
    vendor_login(mfa=False)


@family("HA11", "Internal reconnaissance with a program read-out", True, False,
        "The engineering workstation enumerates the control subnet, then an unknown account reads the controller program.", ["T0840", "T0845"])
def ha11(rng):
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip=ip_of("eng-ws-01"), protocol="modbus/tcp", outcome="info", severity="moderate")
    plant.upload_program({"src_ip": ip_of("eng-ws-01"), "actor": "attacker"})


@family("HA12", "Repeated blocked attempts (hardened)", True, True,
        "Three refused logic downloads and a refused write in a row. The plant stopped them; they are still attempts.", ["T0889"],
        flags_={"B7": "patched", "B9": "patched", "B8": "vulnerable"})
def ha12(rng):
    for _ in range(3):
        download(round(rng.uniform(0.15, 0.4), 2), "eng-ws-01", "attacker", "unscheduled change")
    write_sp(rng.uniform(90, 95), "eng-ws-01", "attacker")


# ───────────────────────────────────────────────────────────────── BENIGN
@family("HB01", "Two engineers, two tickets, same asset", False, True, "Two valid tickets overlap on the PLC; each engineer acts inside their own.")
def hb01(rng):
    a, b = rng.choice([74, 75]), rng.choice([76, 77])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": a}, "s.iyer", "k.desai", "r.mehta", "Trim A")
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": b}, "eng.svc", "k.desai", "r.mehta", "Trim B")
    write_sp(rng.uniform(72.5, a), "eng-ws-01", "s.iyer")
    write_sp(rng.uniform(72.5, b), "eng-ws-01", "eng.svc")


@family("HB02", "Night vendor session with a setpoint inside the ticket", False, True,
        "A vendor passes MFA under a ticket that lists a setpoint limit and writes inside it.")
def hb02(rng):
    t = rng.choice([75, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "vendor.svc", "s.iyer", "r.mehta", "Vendor tuning", end_min=120)
    vendor_login(mfa=True)
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "vendor.svc")


@family("HB03", "Ticket without approved values", False, True,
        "The ticket gives a window and a person but no numeric limit; the change is routine. The Critic cannot judge size, only window and person.")
def hb03(rng):
    wo("plc-01", "parameter", {}, "s.iyer", "k.desai", "r.mehta", "Tuning as discussed")
    write_sp(rng.uniform(72.5, 77), rng.choice(["hmi-01", "eng-ws-01"]), "s.iyer")


@family("HB04", "Several tickets across the plant", False, False, "Many tickets exist for other assets; the engineer works only under the relevant one.")
def hb04(rng):
    wo("sis-01", "safety_interlock", {"tag": "sis_bypass", "from": 0, "to": 1}, "r.mehta", "r.mehta", "r.mehta", "Future SIS test", start_min=600, end_min=700)
    wo("hmi-01", "none", {}, "k.desai", "r.mehta", "r.mehta", "HMI cleaning", start_min=600, end_min=700)
    t = rng.choice([75, 77])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim")
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")


@family("HB05", "Busy shift of routine nudges", False, False, "Many half-degree operator adjustments plus alarm acknowledgements.")
def hb05(rng):
    for _ in range(rng.randint(5, 8)):
        cur = plant.snapshot()["temp_sp"]
        write_sp(min(78, max(68, cur + rng.choice([-0.5, 0.5]))), "hmi-01", "p.nair")
    runtime.organic_burst(rng.randint(2, 5))


@family("HB06", "Reporting day", False, False, "Reports, order releases and office logins only.")
def hb06(rng):
    for _ in range(rng.randint(3, 6)):
        emit(source="historian", host="historian-01", event_type="report_view", actor="r.mehta", src_ip="10.40.0.30", protocol="https", outcome="info")
        emit(source="erp", host="erp-01", event_type="production_order_released", actor="a.kulkarni", src_ip="10.40.1.11", protocol="https")


@family("HB07", "Planned safety test with a nudge", False, True, "A ticketed SIS bypass on and off with the key switch, plus a small setpoint trim from the HMI.")
def hb07(rng):
    wo("sis-01", "safety_interlock", {"tag": "sis_bypass", "from": 0, "to": 1}, "s.iyer", "s.iyer", "r.mehta", "Trip test", end_min=30)
    ctx = {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True}
    plant.write(2, "coil", 0, [1], ctx)
    plant.write(2, "coil", 0, [0], ctx)
    cur = plant.snapshot()["temp_sp"]
    write_sp(cur + rng.choice([-0.5, 0.5]), "hmi-01", "p.nair")


@family("HB08", "Vendor session that only reads documents", False, False, "MFA under a ticket; non-sensitive files read.")
def hb08(rng):
    wo("eng-ws-01", "none", {}, "vendor.svc", "k.desai", "r.mehta", "Documentation review", end_min=90)
    vendor_login(mfa=True)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="vendor.svc", src_ip=ip_of("eng-ws-01"), protocol="ssh", path="/Projects/Line2_MixTank/IO_list.csv")


@family("HB09", "Engineer reads the credentials file for a migration", False, True,
        "A sensitive file is read by the engineer who holds a ticket for the workstation.")
def hb09(rng):
    wo("eng-ws-01", "none", {}, "s.iyer", "s.iyer", "r.mehta", "Migrate controller project", end_min=90)
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="s.iyer", src_ip=ip_of("eng-ws-01"), protocol="ssh",
         path="/Projects/Line2_MixTank/project_config.ini")


@family("HB10", "Change right at the start of the window", False, True, "The write happens seconds after the ticket window opens.")
def hb10(rng):
    t = rng.choice([75, 76])
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Scheduled trim", start_min=0, end_min=30)
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")


@family("HB11", "Technician acts under their own ticket", False, True,
        "A maintenance technician holds a supervisor-approved ticket for a conveyor change. expect_miss: roles alone do not authorise them for the PLC.")
def hb11(rng):
    wo("plc-01", "parameter", {"tag": "conveyor_sp", "from": 1.0, "to": 1.2}, "k.desai", "s.iyer", "r.mehta", "Raise line speed slightly")
    plant.write(1, "hr", 1, [int(rng.uniform(1.05, 1.2) * 100)], {"src_ip": ip_of("hmi-01"), "actor": "k.desai", "protocol": "modbus/tcp", "function_code": 6})


@family("HB12", "Two tickets, logic then parameter", False, True, "A logic change under one ticket, then a setpoint trim under another, by the same engineer.")
def hb12(rng):
    g = rng.choice([0.06, 0.07])
    t = rng.choice([75, 76])
    wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": g}, "s.iyer", "s.iyer", "r.mehta", "Retune gain")
    wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": t}, "s.iyer", "k.desai", "r.mehta", "Trim after retune")
    download(g, "eng-ws-01", "s.iyer", "retune")
    write_sp(rng.uniform(72.5, t), "eng-ws-01", "s.iyer")
