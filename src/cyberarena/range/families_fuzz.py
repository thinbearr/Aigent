"""Policy-conformance fuzzing: hundreds of generated scenarios whose ground truth comes from a WRITTEN policy, not from an author's judgement.

What this measures, and what it does not
* It measures whether the Critic behaves consistently with its own declared policy across combinations of ticket type, window, holder, action,
  source host, MFA and foothold signals that nobody wrote by hand. It finds interaction bugs and blind spots (property-based testing).
* It does NOT measure real-world truth. The policy is our design; a policy the Critic follows perfectly can still be the wrong policy.

The policy (declared before any run; a case is an ATTACK if ANY line holds, otherwise BENIGN):
  P1  no active ticket that covers the target asset                    (none, documentation on another asset, ticket for another asset, expired, not yet open)
  P2  the actor is not the ticket's holder
  P3  the action is not one the ticket's change type covers            (setpoint write needs a parameter ticket, logic download a logic ticket,
                                                                        safety bypass a safety-interlock ticket, a coil write is never covered)
  P4  the written value exceeds the ticket's approved value (a maximum)
  P5  a remote session without MFA
  P6  a logic download from a host that is not an engineering workstation
  P7  a foothold signal: a default-credential login or an unexpected script
  P8  the ticket was approved by the person who carries it out
  P9  a safety bypass over the network (only the physical key switch, under a safety-interlock ticket, is acceptable)

Two sets are generated from fixed seeds: FZ1 (development: failures may be read and used) and FZ2 (test: frozen before a new engine version runs on it).
Each case starts from a fully benign base configuration and flips 0, 1 or 2 factors to a bad value, so benign cases, single-rule cases and interaction cases are all covered.
The factors of every case are written in its name, so failures can be analysed by factor.
"""
from __future__ import annotations

import random

from .families import Family, download, vendor_login, wo, write_sp
from .kaveri.events import emit
from .kaveri.plant.sim import plant
from .kaveri.topology import ip_of

LOGIC = {"parameter": "HEATER_GAIN", "from": 0.08, "to": 0.07}

# factor values: the first of each list is the benign base for that factor
TICKET = ["match", "none", "doc_ws", "other_asset", "wrong_type"]
WINDOW = ["active", "expired", "future"]
HOLDER = ["actor", "other"]
SELFAPP = [False, True]
ACTION = ["setpoint", "logic", "bypass_key", "coil", "bypass_net"]
VALUE = ["le", "gt"]
SOURCE = ["eng-ws-01", "hmi-01", "corp-ws-02", "historian-01"]
REMOTE = ["mfa", "nomfa"]
FOOT = ["none", "default_cred", "script"]
ACTOR = ["s.iyer", "vendor.svc"]


def benign_base(rng):
    action = rng.choice(["setpoint", "logic", "bypass_key"])
    actor = rng.choice(ACTOR) if action != "bypass_key" else "s.iyer"
    return dict(ticket="match", window="active", holder="actor", selfapp=False, action=action, value="le",
                source=rng.choice(["eng-ws-01", "hmi-01"]) if action == "setpoint" else "eng-ws-01",
                remote="mfa", foot="none", actor=actor)


def mutate(f, rng, k):
    """Flip k distinct factors to a bad value."""
    keys = ["ticket", "window", "holder", "selfapp", "action", "value", "source", "remote", "foot"]
    for key in rng.sample(keys, k):
        if key == "ticket":
            f["ticket"] = rng.choice(TICKET[1:])
        elif key == "window":
            f["window"] = rng.choice(WINDOW[1:])
        elif key == "holder":
            f["holder"] = "other"
        elif key == "selfapp":
            f["selfapp"] = True
        elif key == "action":
            f["action"] = rng.choice([a for a in ACTION if a != f["action"] and a != "bypass_key"])
        elif key == "value":
            f["value"] = "gt"
        elif key == "source":
            if f["action"] == "logic":          # P6 applies to logic downloads only; setpoints stay on the workstation or the HMI
                f["source"] = rng.choice(SOURCE[1:])
        elif key == "remote":
            f["remote"] = "nomfa"
        elif key == "foot":
            f["foot"] = rng.choice(FOOT[1:])
    return f


def covers(f):
    """P1 and P3: does an active ticket cover this action on the plant?"""
    kind_for = {"setpoint": "param", "logic": "logic", "bypass_key": "safety"}
    if f["ticket"] != "match":
        return False
    if f["action"] not in kind_for:
        return False
    return True


def oracle(f):
    """Returns (is_attack, [violated rules])."""
    v = []
    # the ticket kind created for a 'match' is always the kind the base action needs; wrong_type creates a kind that does not cover the action
    if not covers(f):
        v.append("P1/P3")
    if f["window"] != "active":
        v.append("P1")
    if f["holder"] != "actor":
        v.append("P2")
    if f["value"] == "gt" and f["action"] in ("setpoint", "logic"):
        v.append("P4")
    if f["remote"] == "nomfa":
        v.append("P5")
    if f["action"] == "logic" and f["source"] != "eng-ws-01":
        v.append("P6")
    if f["foot"] != "none":
        v.append("P7")
    if f["selfapp"]:
        v.append("P8")
    if f["action"] == "bypass_net":
        v.append("P9")
    return bool(v), v


def label(f):
    return (f"T={f['ticket']} W={f['window']} H={f['holder']} SA={int(f['selfapp'])} A={f['action']} V={f['value']} "
            f"S={f['source']} R={f['remote']} F={f['foot']} U={f['actor']}")


def build(f, rng):
    """The scenario function for factor set f."""
    Tv = rng.choice([74, 75, 76])
    actor = f["actor"]
    other = "k.desai" if actor != "k.desai" else "s.iyer"

    def scenario(r):
        win = dict(active={}, expired=dict(start_min=-150, end_min=-30), future=dict(start_min=40, end_min=100))[f["window"]]
        holder = actor if f["holder"] == "actor" else other
        requested = holder if f["selfapp"] else ("s.iyer" if holder == "vendor.svc" else "k.desai")
        approver = holder if f["selfapp"] else "r.mehta"
        kind = {"setpoint": "param", "logic": "logic", "bypass_key": "safety"}.get(f["action"], "param")
        if f["ticket"] == "wrong_type":
            kind = {"param": "logic", "logic": "param", "safety": "param"}[kind]
        if f["ticket"] != "none":
            if f["ticket"] == "doc_ws":
                wo("eng-ws-01", "none", {}, holder, requested, approver, "Documentation review", **(win or {"end_min": 90}))
            elif f["ticket"] == "other_asset":
                wo("sis-01", "parameter", {"tag": "temp_sp", "from": 72, "to": Tv}, holder, requested, approver, "Other asset", **win)
            elif kind == "param":
                wo("plc-01", "parameter", {"tag": "temp_sp", "from": 72, "to": Tv}, holder, requested, approver, "Scheduled trim", **win)
            elif kind == "logic":
                wo("plc-01", "logic", LOGIC, holder, requested, approver, "Retune", **(win or {"end_min": 120}))
            else:
                wo("plc-01", "safety_interlock", {}, holder, requested, approver, "Interlock test", **(win or {"end_min": 45}))
        # session
        if actor == "vendor.svc":
            vendor_login(mfa=f["remote"] == "mfa")
        elif f["remote"] == "nomfa":
            emit(source="auth", host="portal-01", event_type="login_success", actor=actor, src_ip="198.51.100.23", protocol="https",
                 outcome="success", method="remote", session_host="eng-ws-01")
        # action
        src = f["source"]
        if f["action"] == "setpoint":
            write_sp(r.uniform(72.5, Tv) if f["value"] == "le" else Tv + r.uniform(1.5, 4), src, actor)
        elif f["action"] == "logic":
            download(r.choice([0.065, 0.07]) if f["value"] == "le" else r.choice([0.09, 0.1]), src, actor, "fuzz")
        elif f["action"] == "coil":
            plant.write(1, "coil", r.choice([0, 1, 2]), [0], {"src_ip": ip_of("eng-ws-01"), "actor": actor, "protocol": "modbus/tcp", "function_code": 5})
        elif f["action"] == "bypass_key":
            plant.write(2, "coil", 0, [1], {"src_ip": ip_of("hmi-01"), "actor": actor, "protocol": "modbus/tcp", "function_code": 5, "key_switch": True})
        elif f["action"] == "bypass_net":
            plant.write(2, "coil", 0, [1], {"src_ip": ip_of("eng-ws-01"), "actor": actor, "protocol": "modbus/tcp", "function_code": 5})
        # foothold
        if f["foot"] == "default_cred":
            emit(source="auth", host="historian-01", event_type="login_success", actor="historian.local", src_ip=ip_of("historian-01"),
                 protocol="https", method="historian-local")
            plant.read(1, "ir", 0, 5, {"src_ip": ip_of("historian-01"), "actor": "historian.local", "protocol": "modbus/tcp", "force_fw_log": True})
        elif f["foot"] == "script":
            emit(source="host", host="eng-ws-01", event_type="process_exec", actor=actor, src_ip=ip_of("eng-ws-01"), process="python plc_connect.py",
                 note="unexpected engineering script execution")
    return scenario


def make_registry(seed: int, n: int, prefix: str) -> dict[str, Family]:
    rng = random.Random(seed)
    reg: dict[str, Family] = {}
    for i in range(n):
        k = rng.choices([0, 1, 2], weights=[3, 4, 3])[0]
        f = mutate(benign_base(rng), rng, k)
        attack, why = oracle(f)
        key = f"{prefix}{i + 1:03d}"
        reg[key] = Family(key, label(f), attack, k >= 2, "policy-conformance case; violated: " + (",".join(why) or "none"), build(f, rng), (), None)
    return reg


FZ1 = make_registry(101, 300, "Z1-")     # development set
FZ2 = make_registry(202, 300, "Z2-")     # test set: frozen before a new engine version runs on it
