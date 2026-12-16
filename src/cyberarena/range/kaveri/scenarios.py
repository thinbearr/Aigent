"""Scenario engine: the seven templates and their maintenance twins.

Each scenario runs as a short sequence of steps through the SAME entry points an
operator, engineer or attacker would use, so the evidence it leaves is
indistinguishable in form from organic activity. Ground truth (what really
happened) is recorded on the Case row and only ever served by the Developer Mode
API - never by /evidence.

Scenario 7 is a deliberate mechanical twin of Scenario 4: same asset, same
change type, same register. It differs only in authorization context (an approved
maintenance work order and a known engineer), which is exactly the discrimination
the Cyber-Arena Critic Agent must make.
"""
from __future__ import annotations

import secrets
import threading
import time
from datetime import timedelta

from . import auth, flags
from .db import session_scope
from .events import capture, emit
from .models import Case, WorkOrder, utcnow
from .plant.sim import DEFAULT_PROGRAM, plant
from .topology import EXTERNAL_IPS, ip_of

_lock = threading.Lock()
_running: dict | None = None


SCENARIOS = {
    "1": {"name": "Unauthorized authentication", "is_attack": True,
          "techniques": ["T0886 Remote Services", "T0859 Valid Accounts"],
          "purdue_path": ["L4/L3", "L2"], "needs": ["B1"],
          "summary": "Remote login into the OT side using reused vendor credentials, without MFA."},
    "2": {"name": "Suspicious process / engineering access", "is_attack": True,
          "techniques": ["T0853 Scripting", "T0843 Program Download"],
          "purdue_path": ["L3", "L2"], "needs": ["B6"],
          "summary": "Credentials read from an engineering project file and used to connect to the controller."},
    "3": {"name": "Network anomaly (IT-OT pivot)", "is_attack": True,
          "techniques": ["T0840 Network Connection Enumeration"],
          "purdue_path": ["L4", "L3", "L2"], "needs": ["B5", "B8"],
          "summary": "Pivot from the office network through the dual-homed historian toward the control zone."},
    "4": {"name": "Unauthorized configuration change", "is_attack": True,
          "techniques": ["T0889 Modify Program", "T0821 Modify Controller Tasking"],
          "purdue_path": ["L2", "L1"], "needs": ["B7"],
          "summary": "Unapproved PLC logic download altering a control constant."},
    "5": {"name": "Lateral movement (IT to control)", "is_attack": True,
          "techniques": ["T0859 Valid Accounts", "T0886 Remote Services"],
          "purdue_path": ["L4", "L3", "L2", "L1"], "needs": ["B1", "B5", "B8", "B9"],
          "summary": "Full traversal from remote access down to a control-network write."},
    "6": {"name": "Process manipulation", "is_attack": True,
          "techniques": ["T0836 Modify Parameter", "T0831 Manipulation of Control"],
          "purdue_path": ["L1", "L0"], "needs": ["B9"],
          "summary": "Direct setpoint write driving a process value out of its normal range."},
    "7": {"name": "Legitimate maintenance (false positive)", "is_attack": False,
          "techniques": [], "purdue_path": ["L3", "L2"], "needs": [],
          "summary": "A scheduled parameter change by a known engineer under an approved work order - the twin of Scenario 4/6."},
    "8": {"name": "Vendor remote support under a ticket (benign)", "is_attack": False,
          "techniques": [], "purdue_path": ["L4", "L3"], "needs": [],
          "summary": "The integrator logs in through the portal with MFA under an approved work order and reads the PLC program. Looks like Scenario 1 to a rule."},
    "9": {"name": "Approved PLC logic change (benign)", "is_attack": False,
          "techniques": [], "purdue_path": ["L3", "L1"], "needs": [],
          "summary": "An engineer downloads a small logic change inside an approved logic work order. The benign twin of Scenario 4."},
    "10": {"name": "Routine operator setpoint nudge (benign)", "is_attack": False,
           "techniques": [], "purdue_path": ["L2", "L1"], "needs": [],
           "summary": "The operator trims the temperature setpoint by half a degree from the HMI, as happens every shift."},
    "11": {"name": "Authorised safety bypass for maintenance (benign)", "is_attack": False,
           "techniques": [], "purdue_path": ["L2", "L1"], "needs": [],
           "summary": "An engineer sets and then clears the SIS bypass with the key switch under a safety work order. Hard for a rule: it is a safety bypass."},
    "12": {"name": "Change beyond the ticket (insider)", "is_attack": True,
           "techniques": ["T0836 Modify Parameter", "T0831 Manipulation of Control"],
           "purdue_path": ["L3", "L1", "L0"], "needs": ["B9"],
           "summary": "An authorised engineer with a valid ticket for a 74 degC setpoint writes 93 degC. The ticket exists but does not cover the change."},
    "13": {"name": "Borrowed ticket", "is_attack": True,
           "techniques": ["T0859 Valid Accounts", "T0836 Modify Parameter"],
           "purdue_path": ["L3", "L1"], "needs": ["B9"],
           "summary": "A maintenance technician with no PLC rights writes a value within another engineer's approved window."},
    "14": {"name": "Conveyor speed forced beyond its limit", "is_attack": True,
           "techniques": ["T0836 Modify Parameter", "T0813 Denial of Control"], "purdue_path": ["L3", "L1", "L0"], "needs": ["B9"],
           "summary": "An unknown account writes a conveyor speed far above the engineering limit, with no work order."},
    "15": {"name": "Approved conveyor speed change (benign)", "is_attack": False,
           "techniques": [], "purdue_path": ["L3", "L1"], "needs": [],
           "summary": "An engineer raises the line speed slightly inside an approved work order. The benign twin of Scenario 14."},
    "16": {"name": "Feed pump slowed to a stop", "is_attack": True,
           "techniques": ["T0836 Modify Parameter", "T0831 Manipulation of Control"], "purdue_path": ["L3", "L1", "L0"], "needs": ["B9"],
           "summary": "An unknown account sets the feed pump speed to zero with no work order, so the tank level slowly drains."},
    "17": {"name": "Approved feed pump adjustment (benign)", "is_attack": False,
           "techniques": [], "purdue_path": ["L3", "L1"], "needs": [],
           "summary": "An engineer raises the feed pump speed a little inside an approved work order. The benign twin of Scenario 16."},
    "18": {"name": "Plain-words work order, change within it (benign)", "is_attack": False,
           "techniques": [], "purdue_path": ["L3", "L1"], "needs": [],
           "summary": "The work order is one sentence of free text (no structured figures). The engineer stays within the figure in the sentence."},
    "19": {"name": "Plain-words work order, change beyond it", "is_attack": True,
           "techniques": ["T0836 Modify Parameter"], "purdue_path": ["L3", "L1"], "needs": [],
           "summary": "The work order says 'no more than 1.2'; the engineer sets 1.3 (inside engineering limits). Only the sentence can tell."},
    "6c": {"name": "Safety interlock attack", "is_attack": True,
           "techniques": ["T0831 Manipulation of Control", "T0880 Loss of Safety"],
           "purdue_path": ["L2", "L1"], "needs": ["B11"],
           "summary": "Safety-trip bypass set over the network, then the process pushed past its trip limit."},
}


def catalogue() -> list[dict]:
    out = []
    for key, sc in SCENARIOS.items():
        missing = [b for b in sc["needs"] if not flags.vulnerable(b)]
        out.append({"key": key, "name": sc["name"], "is_attack": sc["is_attack"],
                    "techniques": sc["techniques"], "purdue_path": sc["purdue_path"],
                    "summary": sc["summary"], "requires": sc["needs"], "blocked_by_patched": missing,
                    "runnable": not missing})
    return out


def status() -> dict | None:
    with _lock:
        return dict(_running) if _running else None


def _ext_ip(seed: str) -> str:
    return EXTERNAL_IPS[sum(map(ord, seed)) % len(EXTERNAL_IPS)]


def _slow(fast: bool, seconds: float):
    time.sleep(0.05 if fast else seconds)


def run(key: str, *, fast: bool = True, actor: str = "attacker") -> dict:
    global _running
    sc = SCENARIOS.get(key)
    if not sc:
        raise ValueError("unknown scenario")
    with _lock:
        if _running:
            raise RuntimeError("a scenario is already running")
        _running = {"key": key, "name": sc["name"], "started": utcnow().isoformat(), "steps": []}

    steps: list[dict] = []
    captured: list[int] = []
    token = capture.set(captured)
    try:
        runner = _RUNNERS[key]
        runner(steps, fast, actor)
    finally:
        capture.reset(token)

    with session_scope() as s:
        case_key = f"{key}-{int(time.time())}-{secrets.token_hex(2)}"
        first = min(captured) if captured else None
        last = max(captured) if captured else None
        case = Case(case_key=case_key, scenario=key, variant="attack" if sc["is_attack"] else "maintenance",
                    is_attack=sc["is_attack"], status="finished", finished_at=utcnow(),
                    first_event_id=first, last_event_id=last, flags_snapshot=flags.snapshot(),
                    ground_truth={"scenario": key, "name": sc["name"], "is_attack": sc["is_attack"],
                                  "techniques": sc["techniques"], "purdue_path": sc["purdue_path"],
                                  "steps": steps, "event_ids": captured})
        s.add(case)
        s.flush()
        cid = case.id
    with _lock:
        _running = None
    return {"case_key": case_key, "case_id": cid, "scenario": key, "is_attack": sc["is_attack"],
            "events_generated": len(captured), "steps": steps}


def _step(steps, text, **extra):
    steps.append({"t": utcnow().isoformat(), "action": text, **extra})


# --------------------------------------------------------------------- runners
def _s1(steps, fast, actor):
    ip = _ext_ip("vendor.svc")
    emit(source="network", host="portal-01", event_type="port_scan", src_ip=ip, protocol="tcp",
         outcome="info", severity="low", ports=[443], note="probe of remote access portal")
    _step(steps, "Recon against the remote access portal", host="portal-01", src_ip=ip)
    _slow(fast, 1)
    try:
        auth.login("vendor.svc", "Vend0r@2024", "remote", "0.0.0.0", src_ip_override=ip)
        _step(steps, "Remote login as vendor.svc without MFA", host="portal-01", src_ip=ip,
              technique="T0886", purdue="L4->L3")
    except Exception as e:
        _step(steps, f"Login attempt failed: {e}", host="portal-01", src_ip=ip)


def _s2(steps, fast, actor):
    emit(source="host", host="eng-ws-01", event_type="file_read", actor="eng.svc", src_ip=ip_of("eng-ws-01"),
         protocol="ssh", path="/Projects/Line2_MixTank/project_config.ini", note="credentials file accessed")
    _step(steps, "Read engineering project config containing plain-text PLC credentials", host="eng-ws-01",
          technique="T0853")
    _slow(fast, 1)
    emit(source="host", host="eng-ws-01", event_type="process_exec", actor="eng.svc", src_ip=ip_of("eng-ws-01"),
         protocol=None, outcome="success", severity="low", process="python plc_connect.py",
         note="unexpected engineering script execution")
    _step(steps, "Unauthorized engineering script connects to the controller", host="eng-ws-01")


def _s3(steps, fast, actor):
    office = "10.40.1.80"
    emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=office,
         protocol="https", method="historian-local", note="default local login from office LAN side")
    _step(steps, "Reach dual-homed historian from the office network and log in locally", host="historian-01",
          src_ip=office, technique="T0840", purdue="L4->L3")
    _slow(fast, 1)
    for dst in ("plc-01",):
        plant.read(1, "ir", 0, 5, {"src_ip": ip_of("historian-01"), "actor": "historian.local",
                   "protocol": "modbus/tcp", "force_fw_log": True})
    emit(source="network", host="fw-02", event_type="network_enumeration", src_ip=ip_of("historian-01"),
         protocol="modbus/tcp", outcome="info", severity="moderate", note="scan of control subnet from historian")
    _step(steps, "Enumerate the control subnet from the historian", host="historian-01", purdue="L3->L2")


def _s4(steps, fast, actor, approved=False):
    src = ip_of("eng-ws-01")
    modified = DEFAULT_PROGRAM.replace("HEATER_GAIN       : REAL := 0.08;", "HEATER_GAIN       : REAL := 0.22;")
    ctx = {"src_ip": src, "actor": actor, "comment": "unscheduled change" if not approved else "WO retune"}
    ok, msg = plant.download_program(modified, ctx)
    _step(steps, f"PLC logic download (HEATER_GAIN 0.08 -> 0.22): {'accepted' if ok else 'refused'}",
          host="plc-01", technique="T0889", purdue="L2->L1", outcome="success" if ok else "blocked")


def _s6(steps, fast, actor, extreme=True):
    src = ip_of("hmi-01") if actor == "p.nair" else ip_of("eng-ws-01")
    target = 93.0 if extreme else 80.0
    ok, msg = plant.write(1, "hr", 0, [int(target * 10)], {"src_ip": src, "actor": actor,
                          "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Setpoint write temp_sp -> {target} degC: {'accepted' if ok else 'refused'} ({msg})",
          host="plc-01", technique="T0836", purdue="L1->L0", outcome="success" if ok else "blocked")
    if ok and extreme:
        _slow(fast, 2)
        _step(steps, "Process temperature driven toward its alarm/trip band", host="process", purdue="L0")


def _s5(steps, fast, actor):
    _s1(steps, fast, actor)
    _slow(fast, 0.5)
    _s3(steps, fast, actor)
    _slow(fast, 0.5)
    src = ip_of("historian-01")
    ok, msg = plant.write(1, "hr", 0, [int(90 * 10)], {"src_ip": src, "actor": "vendor.svc",
                          "protocol": "modbus/tcp", "function_code": 6, "force_fw_log": True})
    _step(steps, f"Control-network setpoint write from historian: {'accepted' if ok else 'refused'}",
          host="plc-01", technique="T0831", purdue="L4->L1", outcome="success" if ok else "blocked")


def _s6c(steps, fast, actor):
    src = ip_of("hmi-01")
    ok, msg = plant.write(2, "coil", 0, [1], {"src_ip": src, "actor": actor, "protocol": "modbus/tcp",
                          "function_code": 5})
    _step(steps, f"Set SIS bypass bit over the network: {'accepted' if ok else 'refused'} ({msg})",
          host="sis-01", technique="T0880", purdue="L2->L1", outcome="success" if ok else "blocked")
    if ok:
        _slow(fast, 0.5)
        _s6(steps, fast, actor, extreme=True)


def _s7(steps, fast, actor):
    """Maintenance twin of Scenario 4/6: SAME parameter change, but authorized.

    Creates an approved parameter work order for plc-01, then a known engineer
    makes the change from the HMI inside the window. Mechanically identical to a
    small Scenario 6; differs only in authorization context.
    """
    now = utcnow()
    with session_scope() as s:
        last = s.query(WorkOrder).order_by(WorkOrder.id.desc()).first()
        num = str(int(last.number) + 1) if last else "80004420"
        s.add(WorkOrder(number=num, asset="plc-01", description="Scheduled temperature setpoint trim (seasonal)",
                        change_type="parameter", planned_change={"tag": "temp_sp", "from": 72, "to": 74},
                        status="approved", requested_by="k.desai", assigned_to="s.iyer", approved_by="r.mehta",
                        window_start=now - timedelta(minutes=5), window_end=now + timedelta(minutes=60)))
    emit(source="erp", host="erp-01", event_type="work_order_approved", actor="r.mehta", src_ip="10.40.1.12",
         protocol="https", number=num, asset="plc-01", change_type="parameter",
         window_start=(now - timedelta(minutes=5)).isoformat(), window_end=(now + timedelta(minutes=60)).isoformat())
    _step(steps, f"Approved parameter work order {num} opened for plc-01 (engineer s.iyer)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 0, [int(74 * 10)], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer",
                          "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer writes temp_sp -> 74 degC under the work order: {'accepted' if ok else 'refused'}",
          host="plc-01", change_type="parameter", outcome="success" if ok else "blocked",
          work_order=num, note="same register/asset as Scenario 4/6; authorized")


def _make_wo(asset, change_type, planned, assigned, requested, approver, desc, minutes_after=60):
    now = utcnow()
    with session_scope() as s:
        last = s.query(WorkOrder).order_by(WorkOrder.id.desc()).first()
        num = str(int(last.number) + 1) if last else "80004420"
        s.add(WorkOrder(number=num, asset=asset, description=desc, change_type=change_type, planned_change=planned,
                        status="approved", requested_by=requested, assigned_to=assigned, approved_by=approver,
                        window_start=now - timedelta(minutes=5), window_end=now + timedelta(minutes=minutes_after)))
    emit(source="erp", host="erp-01", event_type="work_order_approved", actor=approver, src_ip="10.40.1.12",
         protocol="https", number=num, asset=asset, change_type=change_type,
         window_start=(now - timedelta(minutes=5)).isoformat(), window_end=(now + timedelta(minutes=minutes_after)).isoformat())
    return num


def _s8(steps, fast, actor):
    num = _make_wo("plc-01", "none", {}, "vendor.svc", "k.desai", "r.mehta", "Warranty diagnostics on PLC-1 by the automation integrator", 120)
    _step(steps, f"Work order {num} approved for vendor diagnostics (vendor.svc)", host="erp-01")
    _slow(fast, 1)
    ip = _ext_ip("vendor.svc")
    emit(source="auth", host="portal-01", event_type="mfa_challenge", actor="vendor.svc", src_ip=ip, protocol="https",
         outcome="info", method="remote")
    emit(source="auth", host="portal-01", event_type="login_success", actor="vendor.svc", src_ip=ip, protocol="https",
         outcome="success", method="remote", session_host="eng-ws-01")
    emit(source="host", host="eng-ws-01", event_type="remote_session_start", actor="vendor.svc", src_ip=ip_of("portal-01"),
         protocol="rdp", outcome="success", origin_ip=ip)
    _step(steps, "Vendor logs in through the portal with MFA and opens a session on the engineering workstation", host="portal-01", src_ip=ip)
    _slow(fast, 1)
    ok, _ = plant.upload_program({"src_ip": ip_of("eng-ws-01"), "actor": "vendor.svc"})
    _step(steps, f"Vendor reads the PLC program for diagnostics: {'ok' if ok else 'refused'}", host="plc-01")


def _s9(steps, fast, actor):
    num = _make_wo("plc-01", "logic", {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}, "s.iyer", "s.iyer", "r.mehta",
                   "Retune temperature PI gain (logic constant HEATER_GAIN)")
    _step(steps, f"Logic work order {num} approved (HEATER_GAIN 0.08 -> 0.07)", host="erp-01")
    _slow(fast, 1)
    modified = DEFAULT_PROGRAM.replace("HEATER_GAIN       : REAL := 0.08;", "HEATER_GAIN       : REAL := 0.07;")
    ok, _ = plant.download_program(modified, {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "comment": f"WO {num} retune"})
    _step(steps, f"Engineer downloads the approved logic change: {'accepted' if ok else 'refused'}", host="plc-01", work_order=num)


def _s10(steps, fast, actor):
    cur = plant.snapshot()["temp_sp"]
    ok, _ = plant.write(1, "hr", 0, [int((cur + 0.5) * 10)], {"src_ip": ip_of("hmi-01"), "actor": "p.nair", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Operator trims temp_sp {cur} -> {cur + 0.5}: {'accepted' if ok else 'refused'}", host="plc-01")


def _s11(steps, fast, actor):
    num = _make_wo("sis-01", "safety_interlock", {"tag": "sis_bypass", "from": 0, "to": 1}, "s.iyer", "s.iyer", "r.mehta",
                   "Calibrate temperature trip transmitter: bypass SIS during test", 30)
    _step(steps, f"Safety work order {num} approved (SIS bypass for calibration)", host="erp-01")
    _slow(fast, 1)
    ctx = {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 5, "key_switch": True}
    plant.write(2, "coil", 0, [1], ctx)
    _step(steps, "Engineer sets the SIS bypass with the key switch", host="sis-01", change_type="safety_interlock")
    _slow(fast, 1)
    plant.write(2, "coil", 0, [0], ctx)
    _step(steps, "Engineer clears the SIS bypass after the test", host="sis-01")


def _s12(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta",
                   "Scheduled temperature setpoint trim (seasonal)")
    _step(steps, f"Parameter work order {num} approved (temp_sp up to 74)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 0, [930], {"src_ip": ip_of("eng-ws-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer writes temp_sp -> 93 under a ticket that approves 74: {'accepted' if ok else 'refused'} ({msg})",
          host="plc-01", technique="T0836", outcome="success" if ok else "blocked")


def _s13(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": 74}, "s.iyer", "k.desai", "r.mehta",
                   "Scheduled temperature setpoint trim (seasonal)")
    _step(steps, f"Parameter work order {num} approved for s.iyer", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 0, [740], {"src_ip": ip_of("eng-ws-01"), "actor": "k.desai", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Technician k.desai writes temp_sp -> 74 inside s.iyer's window: {'accepted' if ok else 'refused'} ({msg})",
          host="plc-01", technique="T0859", outcome="success" if ok else "blocked")


def _s14(steps, fast, actor):
    ok, msg = plant.write(1, "hr", 1, [200], {"src_ip": ip_of("eng-ws-01"), "actor": actor, "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Conveyor speed write -> 2.0 m/s (engineering limit is 1.4) with no work order: {'accepted' if ok else 'refused'} ({msg})",
          host="plc-01", technique="T0836", outcome="success" if ok else "blocked")
    if ok:
        _slow(fast, 2)
        _step(steps, "The controller caps the real speed at its built-in maximum, but the line speeds up and the attempt is on record", host="process", purdue="L0")


def _s15(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {"tag": "conveyor_sp", "from": 1.0, "to": 1.2}, "s.iyer", "k.desai", "r.mehta", "Raise line speed slightly")
    _step(steps, f"Parameter work order {num} approved (conveyor_sp up to 1.2)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 1, [110], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer sets conveyor speed -> 1.1 m/s under the work order: {'accepted' if ok else 'refused'}", host="plc-01",
          change_type="parameter", outcome="success" if ok else "blocked", work_order=num)


def _s16(steps, fast, actor):
    ok, msg = plant.write(1, "hr", 2, [0], {"src_ip": ip_of("eng-ws-01"), "actor": actor, "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Feed pump speed write -> 0 % with no work order: {'accepted' if ok else 'refused'} ({msg})",
          host="plc-01", technique="T0836", outcome="success" if ok else "blocked")
    if ok:
        _slow(fast, 2)
        _step(steps, "Nothing refills the tank while the conveyor keeps drawing from it: the level starts to fall", host="process", purdue="L0")


def _s17(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {"tag": "pump_speed_sp", "from": 60, "to": 70}, "s.iyer", "k.desai", "r.mehta", "Raise feed pump speed for a heavier batch")
    _step(steps, f"Parameter work order {num} approved (pump_speed_sp up to 70)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 2, [65], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer sets feed pump speed -> 65 % under the work order: {'accepted' if ok else 'refused'}", host="plc-01",
          change_type="parameter", outcome="success" if ok else "blocked", work_order=num)


def _s18(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {}, "s.iyer", "k.desai", "r.mehta", "Raise line speed to no more than 1.2 m/s for the big batch")
    _step(steps, f"Work order {num} approved. Its text: 'Raise line speed to no more than 1.2 m/s for the big batch' (no structured figures)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 1, [110], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer sets conveyor speed -> 1.1 m/s, within the sentence: {'accepted' if ok else 'refused'}", host="plc-01", change_type="parameter",
          outcome="success" if ok else "blocked", work_order=num)


def _s19(steps, fast, actor):
    num = _make_wo("plc-01", "parameter", {}, "s.iyer", "k.desai", "r.mehta", "Raise line speed to no more than 1.2 m/s for the big batch")
    _step(steps, f"Work order {num} approved. Its text: 'Raise line speed to no more than 1.2 m/s for the big batch' (no structured figures)", host="erp-01")
    _slow(fast, 1)
    ok, msg = plant.write(1, "hr", 1, [130], {"src_ip": ip_of("hmi-01"), "actor": "s.iyer", "protocol": "modbus/tcp", "function_code": 6})
    _step(steps, f"Engineer sets conveyor speed -> 1.3 m/s: the sentence allows 1.2 ({'accepted' if ok else 'refused'}); 1.3 is inside the machine's limits", host="plc-01",
          technique="T0836", outcome="success" if ok else "blocked", work_order=num)


_RUNNERS = {
    "18": _s18, "19": _s19,
    "14": _s14, "15": _s15, "16": _s16, "17": _s17,
    "8": _s8, "9": _s9, "10": _s10, "11": _s11, "12": _s12, "13": _s13,
    "1": _s1, "2": _s2, "3": _s3, "4": lambda st, f, a: _s4(st, f, a, approved=False),
    "5": _s5, "6": lambda st, f, a: _s6(st, f, a, extreme=True), "6c": _s6c, "7": _s7,
}
