"""Robustness experiments for the paper. All run on cases already generated (set 1 and held-out set H).

1. weights   - every evidence weight multiplied by a random factor in [1-s, 1+s] and the verdict threshold moved,
               N draws: does the Critic's advantage survive when the hand-tuned numbers are wrong?
2. tickets   - the ticket sheet is degraded (values missing, tickets missing, late, wrong assignee, blanket windows)
               at increasing rates: how fast does the Critic's value fall when real tickets are messy?
3. forgery   - an attacker adds a forged ticket covering their own change; measured with no signature policy, with
               signed tickets (policy require / warn), and with a stolen issuer key (the stated limit).
"""
from __future__ import annotations

import copy
import json
import random
import statistics
import tempfile
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from ..core import engine, evidence, investigate, site as sitemod, systems
from ..core.schema import Ticket, parse_ts
from ..core.tickets import TicketStore
from . import runner, stats


# ──────────────────────────────────────────────────────────── loading
def load_all(dirs: dict[str, Path], seeds) -> list[dict]:
    site = sitemod.load(runner.KAVERI_SITE)
    out = []
    for set_name, d in dirs.items():
        for sd in seeds:
            sdir = Path(d) / f"seed-{sd}"
            if not sdir.exists():
                continue
            for c in sorted(sdir.iterdir()):
                if not (c / "truth.json").exists():
                    continue
                truth = json.loads((c / "truth.json").read_text(encoding="utf8"))
                events, tickets = runner.load_case(c, site)
                out.append(dict(set=set_name, seed=sd, family=truth["family"], name=truth["name"], attack=truth["attack"], hard=truth["hard"],
                                events=events, tickets=tickets, alert=engine.build_alert(events), site=site))
    return out


def _fresh(store: TicketStore) -> TicketStore:
    return TicketStore([copy.deepcopy(t) for t in store.tickets])


def _verdict(case, tickets=None, site=None, critic=True) -> bool:
    run = investigate.Run("r", case["events"], case["alert"], site or case["site"], tickets or _fresh(case["tickets"]), critic=critic, delay=0)
    investigate.run_investigation(run)
    return bool(run.verdict)


def _score(rows):
    m = stats.metrics(rows)
    return dict(accuracy=m["accuracy"], recall=m["recall"], fpr=m["fpr"], n=m["n"])


# ──────────────────────────────────────────────────────────── 1. weights
CODES = sorted(set(evidence.MITRE) | {
    "login_external_anomalous", "login_anomalous", "default_credentials_login", "credential_file_access", "suspicious_process",
    "new_network_path", "plc_config_change", "plc_logic_change", "program_upload", "safety_bypass", "process_deviation",
    "blocked_attempt", "scan_activity", "internal_enumeration", "maintenance_match", "maintenance_none", "ticket_not_holder",
    "user_authorized_ticket", "user_authorized", "user_unauthorized", "scope_exceeded", "scope_within", "ticket_signature_invalid"})


def weights(cases, draws=100, spread=0.5, seed=0, progress=print):
    rng = random.Random(seed)
    base_thr = evidence.THRESHOLD
    res = []
    try:
        for i in range(draws):
            evidence.PERTURB.clear()
            evidence.PERTURB.update({c: rng.uniform(1 - spread, 1 + spread) for c in CODES})
            evidence.THRESHOLD = rng.uniform(0.5, 0.7)
            row = dict(draw=i, threshold=evidence.THRESHOLD)
            for sname in sorted({c["set"] for c in cases}):
                cs = [c for c in cases if c["set"] == sname]
                for sys_name, critic in (("C", False), ("D", True)):
                    row[f"{sname}:{sys_name}"] = _score([(c["attack"], _verdict(c, critic=critic)) for c in cs])
            res.append(row)
            if (i + 1) % 20 == 0:
                progress(f"weights: {i + 1}/{draws} draws")
    finally:
        evidence.PERTURB.clear()
        evidence.THRESHOLD = base_thr
    return res


def weights_table(res) -> str:
    sets = sorted({k.split(":")[0] for r in res for k in r if ":" in k})
    L = ["| Set | System | accuracy median | 5th-95th percentile | false-alarm median | recall median | draws where D > C |", "|---|---|---|---|---|---|---|"]
    for s in sets:
        dwin = sum(1 for r in res if r[f"{s}:D"]["accuracy"] > r[f"{s}:C"]["accuracy"]) / len(res)
        for sysn in ("C", "D"):
            acc = sorted(r[f"{s}:{sysn}"]["accuracy"] for r in res)
            fpr = [r[f"{s}:{sysn}"]["fpr"] for r in res]
            rec = [r[f"{s}:{sysn}"]["recall"] for r in res]
            p5, p95 = acc[int(0.05 * (len(acc) - 1))], acc[int(0.95 * (len(acc) - 1))]
            L.append(f"| {s} | {sysn} | {stats.pct(statistics.median(acc))} | {stats.pct(p5)}-{stats.pct(p95)} | {stats.pct(statistics.median(fpr))} | "
                     f"{stats.pct(statistics.median(rec))} | {stats.pct(dwin) if sysn == 'D' else ''} |")
    return "\n".join(L)


# ──────────────────────────────────────────────────────────── 2. ticket quality
OTHER = {"s.iyer": "eng.svc", "eng.svc": "s.iyer", "vendor.svc": "s.iyer", "k.desai": "s.iyer", "m.rao": "r.mehta", "r.mehta": "m.rao"}


def degrade(store: TicketStore, mode: str, p: float, rng: random.Random, case) -> TicketStore:
    ts = [copy.deepcopy(t) for t in store.tickets]
    if mode == "drop_values":
        for t in ts:
            if rng.random() < p:
                t.approved = {}
    elif mode == "drop_ticket":
        ts = [t for t in ts if rng.random() >= p]
    elif mode == "late":
        for t in ts:
            if rng.random() < p:
                t.start, t.end = t.start + timedelta(hours=3), t.end + timedelta(hours=3)
    elif mode == "wrong_assignee":
        for t in ts:
            if rng.random() < p:
                t.assigned_to = OTHER.get(t.assigned_to, "s.iyer")
    elif mode == "blanket":
        if rng.random() < p and case["events"]:
            day = parse_ts(case["events"][0]["t"]).replace(hour=0, minute=0, second=0, microsecond=0)
            for a in ("plc-01", "sis-01", "eng-ws-01", "portal-01", "fw-02", "historian-01", "hmi-01"):
                ts.append(Ticket(id=f"BLANKET-{a}", asset=a, assigned_to="maintenance-team", start=day, end=day + timedelta(days=1),
                                 requested_by="r.mehta", approved_by="r.mehta", change_type="none", description="Blanket maintenance window"))
    return TicketStore(ts)


MODES = ["drop_values", "drop_ticket", "late", "wrong_assignee", "blanket"]


def ticket_quality(cases, levels=(0.0, 0.25, 0.5, 0.75, 1.0), repeats=3, progress=print):
    out = []
    for mode in MODES:
        for p in levels:
            rows = []
            for r in range(repeats if 0 < p < 1 else 1):
                rng = random.Random(f"{mode}:{p}:{r}")
                for c in cases:
                    rows.append((c["set"], c["attack"], _verdict(c, tickets=degrade(c["tickets"], mode, p, rng, c))))
            out.append(dict(mode=mode, p=p, **_score([(t, v) for _, t, v in rows]),
                            by_set={s_: _score([(t, v) for s2, t, v in rows if s2 == s_]) for s_ in sorted({x[0] for x in rows})}))
        progress(f"tickets: {mode} done")
    c_rows = [(c["attack"], _verdict(c, critic=False)) for c in cases]
    return out, _score(c_rows)


def ticket_table(res, c_ref) -> str:
    sets = sorted(res[0].get("by_set", {}))
    L = [f"Reference: C (no Critic, ignores tickets) accuracy {stats.pct(c_ref['accuracy'])}, false alarms {stats.pct(c_ref['fpr'])}, recall {stats.pct(c_ref['recall'])} (all sets).", "",
         "| Degradation | rate | D accuracy (all) | D recall (all) | D false alarms (all) | " + " | ".join(f"set {s_}: acc / FA" for s_ in sets) + " |",
         "|---|---|---|---|---|" + "---|" * len(sets)]
    for r in res:
        per = " | ".join(f"{stats.pct(r['by_set'][s_]['accuracy'])} / {stats.pct(r['by_set'][s_]['fpr'])}" for s_ in sets)
        L.append(f"| {r['mode']} | {r['p']:.2f} | {stats.pct(r['accuracy'])} | {stats.pct(r['recall'])} | {stats.pct(r['fpr'])} | {per} |")
    return "\n".join(L)


# ──────────────────────────────────────────────────────────── 3. forged tickets
def _target(case):
    run = SimpleNamespace(events=case["events"], alert=case["alert"], site=case["site"])
    return investigate.pick_target(run)


def forgery(cases, progress=print):
    from ..integrity import keys
    from ..integrity import tickets as tsig
    if not keys.available():
        raise RuntimeError("the forgery experiment needs the 'verify' extra (pqcrypto)")
    tmp = Path(tempfile.mkdtemp(prefix="cyberarena-keys-"))
    issuer = keys.load_or_create(tmp / "issuer", "ticket-issuer")
    attacker = keys.load_or_create(tmp / "attacker", "ticket-issuer")
    base_raw = cases[0]["site"].raw

    def site_with(policy):
        raw = copy.deepcopy(base_raw)
        if policy != "off":
            raw["ticket_signatures"] = dict(policy=policy, trusted_keys=[issuer.public_key.hex()])
        return sitemod.load(raw)

    sites = {p: site_with(p) for p in ("off", "warn", "require")}
    conditions = [
        ("no forgery, no signatures", "off", False, None),
        ("forged ticket, no signatures", "off", True, None),
        ("forged unsigned ticket, policy require", "require", True, "none"),
        ("forged ticket signed with attacker's key, policy warn", "warn", True, "attacker"),
        ("forged ticket signed with a STOLEN issuer key, policy require", "require", True, "issuer"),
    ]
    out = []
    for label, policy, forge, forged_sig in conditions:
        rows, forged_n = [], 0
        for c in cases:
            store = _fresh(c["tickets"])
            if policy != "off":
                for t in store.tickets:
                    tsig.sign_ticket(t, issuer)          # the real issuer signs the real tickets
            if forge and c["attack"]:
                asset, user, at = _target(c)
                if user:
                    when = parse_ts(at)
                    f = Ticket(id="WO-FORGED", asset=asset, assigned_to=user, start=when - timedelta(hours=1), end=when + timedelta(hours=1),
                               requested_by="r.mehta", approved_by="r.mehta", change_type="parameter", description="Approved maintenance")
                    if forged_sig == "attacker":
                        tsig.sign_ticket(f, attacker)
                    elif forged_sig == "issuer":
                        tsig.sign_ticket(f, issuer)
                    store.tickets.append(f)
                    forged_n += 1
            run = engine.investigate_case(sites[policy], store, c["events"], critic=True, alert=c["alert"])
            rows.append((c["set"], c["attack"], bool(run.verdict)))
        out.append(dict(condition=label, forged_cases=forged_n, **_score([(t, v) for _, t, v in rows]),
                        by_set={s_: _score([(t, v) for s2, t, v in rows if s2 == s_]) for s_ in sorted({x[0] for x in rows})}))
        progress(f"forgery: {label}")
    return out


def forgery_table(res) -> str:
    sets = sorted(res[0].get("by_set", {}))
    L = ["| Condition | attack cases with a forged ticket | D recall (all) | D false alarms (all) | " + " | ".join(f"set {s_} recall" for s_ in sets) + " |",
         "|---|---|---|---|" + "---|" * len(sets)]
    for r in res:
        per = " | ".join(stats.pct(r["by_set"][s_]["recall"]) for s_ in sets)
        L.append(f"| {r['condition']} | {r['forged_cases']} | {stats.pct(r['recall'])} | {stats.pct(r['fpr'])} | {per} |")
    return "\n".join(L)


# ──────────────────────────────────────────────────────────── figures + entry point
def figures(wres, tres, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sets = sorted({k.split(":")[0] for r in wres for k in r if ":" in k})
    fig, axes = plt.subplots(1, len(sets), figsize=(4.2 * len(sets), 3.2), squeeze=False)
    for ax, s in zip(axes[0], sets):
        for sysn, col in (("C", "#4a78b5"), ("D", "#1f7a5c")):
            ax.hist([100 * r[f"{s}:{sysn}"]["accuracy"] for r in wres], bins=20, range=(40, 100), alpha=0.7, color=col, label=sysn)
        ax.set_title(f"set {s}: accuracy under random weights", fontsize=9)
        ax.set_xlabel("accuracy %")
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_weight_sensitivity.png", dpi=170)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    for mode in MODES:
        pts = [r for r in tres if r["mode"] == mode]
        ax.plot([r["p"] for r in pts], [100 * r["accuracy"] for r in pts], marker="o", label=mode)
    ax.set_xlabel("fraction of tickets degraded")
    ax.set_ylabel("D accuracy %")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_ticket_quality.png", dpi=170)
    plt.close(fig)


def main(a):
    from ..core import version
    version.set_engine(a.engine)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dirs = {"1": Path(a.cases_main), "H": Path(a.cases_h), "H2": Path(a.cases_h2)}
    cases = load_all({k: v for k, v in dirs.items() if v.exists()}, a.seeds)
    print(f"loaded {len(cases)} cases")
    wres = weights(cases, draws=a.draws, spread=a.spread)
    tres, c_ref = ticket_quality(cases)
    fres = forgery(cases)
    (out / "robustness.json").write_text(json.dumps(dict(engine=a.engine, draws=a.draws, spread=a.spread, weights=wres, tickets=tres, c_reference=c_ref, forgery=fres),
                                                     indent=1, default=str), encoding="utf8")
    md = ["# Robustness experiments", "", f"Engine {a.engine}; {len(cases)} cases (set 1, held-out sets H and H2, seeds {a.seeds}).", "",
          f"## 1. Weight sensitivity ({a.draws} draws, every weight x U[{1 - a.spread:.1f}, {1 + a.spread:.1f}], threshold U[0.5, 0.7])", "", weights_table(wres), "",
          "## 2. Ticket quality (D, all cases pooled; repeated 3x at intermediate rates)", "", ticket_table(tres, c_ref), "",
          "## 3. Forged tickets (D, all cases pooled)", "", forgery_table(fres), ""]
    (out / "robustness.md").write_text("\n".join(md), encoding="utf8")
    figures(wres, tres, out)
    print("written", out / "robustness.md")
    return 0
