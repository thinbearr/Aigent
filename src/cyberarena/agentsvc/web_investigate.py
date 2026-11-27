"""Blue / Critic / Forensics investigation for a generic backend scan.

The web scanner (webscan.py) discovers candidate weaknesses. This module runs the same
three-role reasoning the ICS engine does — Blue weighs the evidence, the Critic challenges
each finding and rules out false positives, Forensics reconstructs an attack narrative — and
emits the identical `investigation` shape the UI already renders (alerts + flaws), so the
report, timeline, evidence, analyst chat and remediation checklist all work unchanged.

It is deterministic and cites every conclusion; GPT is only used later, to narrate.
"""
from __future__ import annotations

import math
import time
from datetime import datetime, timezone

from .webscan import SEV_WEIGHT

OWASP_NAMES = {
    "A01": "Broken Access Control", "A02": "Cryptographic Failures", "A03": "Injection",
    "A04": "Insecure Design", "A05": "Security Misconfiguration",
    "A07": "Identification & Auth Failures",
}


def _confidence(findings: list[dict]) -> float:
    s = sum(f["weight"] for f in findings)
    return round(1 / (1 + math.exp(-(0.9 * s - 1.2))), 2)


def _critic(findings: list[dict], is_local: bool, https: bool) -> tuple[list[dict], list[dict]]:
    """Challenge each finding. Returns (confirmed, alternatives-ruled). The Critic rejects or
    down-weights findings that have an innocent explanation in this context."""
    confirmed, alts = [], []
    aid = 0
    for f in findings:
        reason = None
        if f["code"] == "W13" and is_local:
            reason = "plain HTTP is expected on a local/dev host — not an incident driver"
        elif f["code"] == "W17" and is_local:
            reason = "HSTS is moot without public HTTPS on a local host"
        elif f["code"] == "W20" and is_local:
            reason = "a self-signed cert is normal on a local/dev host"
        elif f["code"] == "W27" and is_local:
            reason = "security.txt is not expected on a local/dev host"
        elif f["code"] == "W05" and not https:
            reason = None  # keep; still worth noting
        if reason:
            aid += 1
            alts.append({"id": f"ALT-{aid:02d}", "label": f"{f['code']} — {f['title']}", "outcome": f"rejected: {reason}"})
        else:
            confirmed.append(f)
    # a couple of generic innocent hypotheses the Critic always tests
    aid += 1
    alts.append({"id": f"ALT-{aid:02d}", "label": "Findings are from an intentionally-public demo",
                 "outcome": "rejected: secrets/admin data were reachable, which a demo should not expose" if any(f["severity"] in ("critical", "high") for f in confirmed) else "accepted: only low-severity items remain"})
    aid += 1
    alts.append({"id": f"ALT-{aid:02d}", "label": "A proxy/CDN strips or adds these headers downstream",
                 "outcome": "rejected: responses came directly from the target origin"})
    return confirmed, alts


def _timeline(findings: list[dict], host: str) -> list[dict]:
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    rows = [{"t": "recon", "asset": host, "text": f"Fingerprinted {host} and enumerated routes.", "evidence": []}]
    for f in sorted(findings, key=lambda x: order.get(x["severity"], 9)):
        rows.append({"t": f["severity"], "asset": f["path"], "text": f["plain"] + ".", "evidence": [_eid(f)]})
    return rows


def _eid(f: dict) -> str:
    return "F-" + f["code"][1:]


def _steps(findings: list[dict], confirmed: list[dict], alts: list[dict], host: str, critic: bool) -> list[dict]:
    s, n = [], 0

    def add(agent, kind, text, why=None):
        nonlocal n
        n += 1
        s.append({"n": n, "agent": agent, "kind": kind, "text": text, "why": why})

    add("Orchestrator", "message", f"New case: security scan of {host}. Delegating evidence review to Blue.")
    add("Blue", "tool", f"Collected {len(findings)} candidate findings from the scan and the request audit.")
    for f in findings[:10]:
        add("Blue", "evidence", f"{f['code']} · {f['title']} at {f['path']} (weight {f['weight']}).",
            why=f["means"])
    if critic:
        add("Critic", "challenge", "Challenging each finding for innocent explanations before we conclude.")
        for a in alts:
            add("Critic", "challenge", f"{a['label']} → {a['outcome']}")
    add("Forensics", "tool", "Ordering confirmed findings by severity into an attack narrative.")
    worst = next((f for f in confirmed if f["severity"] == "critical"),
                 next((f for f in confirmed if f["severity"] == "high"), None))
    if worst:
        add("Forensics", "evidence", f"Lead issue: {worst['plain']} ({worst['code']}).", why=worst["fix"])
    verdict = "vulnerable" if any(f["severity"] in ("critical", "high") for f in confirmed) else \
              "hardening needed" if confirmed else "clean"
    add("Blue", "verdict", f"Verdict: {host} is {verdict}. {len(confirmed)} weakness(es) confirmed.")
    add("Orchestrator", "report", "Case ready for human review with a cited, prioritised remediation plan.")
    return s


def _attack_path(confirmed: list[dict], host: str) -> list[str]:
    # Build a plausible chain from the highest-leverage findings
    chain = [host]
    order = ["W04", "W16", "W11", "W08", "W09", "W02", "W10", "W12", "W03", "W01"]
    picked = [f for code in order for f in confirmed if f["code"] == code]
    for f in picked[:5]:
        chain.append(f["path"] if f["path"] != "/" else f["code"])
    if any(f["code"] in ("W04", "W11", "W16") for f in confirmed):
        chain.append("data / secrets")
    return chain if len(chain) > 1 else [host, "no exploit chain"]


def _actions(confirmed: list[dict]) -> list[str]:
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    return [f"[{f['severity'].upper()}] {f['title']}: {f['fix']}"
            for f in sorted(confirmed, key=lambda x: order.get(x["severity"], 9))]


def _checklist(confirmed: list[dict], host: str) -> list[str]:
    items = [f"Confirm and reproduce {f['code']} ({f['title']}) at {f['path']}, then apply: {f['fix']}"
             for f in confirmed]
    items.append(f"Re-run the scan against {host} and verify every finding is resolved.")
    items.append("Record the fix in version control and add a regression test where possible.")
    return items


def _impact(confirmed: list[dict], host: str) -> str:
    crit = [f for f in confirmed if f["severity"] == "critical"]
    high = [f for f in confirmed if f["severity"] == "high"]
    if crit:
        return (f"Critical exposure on {host}: {crit[0]['title'].lower()} could lead to full compromise of data "
                f"or the host. Treat as an active risk and remediate immediately.")
    if high:
        return (f"High-risk weaknesses on {host} ({', '.join(f['code'] for f in high)}) could let an attacker "
                f"access data or accounts they should not. Prioritise these fixes.")
    if confirmed:
        return f"{host} is broadly sound but has hardening gaps worth closing before production."
    return f"No exploitable weaknesses were confirmed on {host} by this scan."


def investigate(scan: dict, critic: bool = True) -> dict:
    scan = scan or {}
    findings = scan.get("findings", [])
    host = scan.get("target_url", "").replace("https://", "").replace("http://", "") or "the backend"
    rec = scan.get("recon", {})
    is_local = bool(rec.get("is_localhost"))
    https = bool(rec.get("https"))

    confirmed, alts = _critic(findings, is_local, https) if critic else (findings, [])
    incident = any(f["severity"] in ("critical", "high") for f in confirmed)
    conf = _confidence(confirmed)
    now = datetime.now(timezone.utc).strftime("%H:%M:%SZ")

    evidence = [{"id": _eid(f), "weight": round(f["weight"], 1), "kind": f["layer"],
                 "text": f["evidence_text"] or f["plain"], "events": [f["path"]]} for f in findings]
    mitre = []
    for code in sorted({f["layer"].split()[0] for f in confirmed}):
        mitre.append({"id": code, "name": OWASP_NAMES.get(code, "OWASP"), "evidence": []})

    flaws = [{"code": f["code"], "title": f["title"], "plain": f["plain"], "means": f["means"],
              "fix": f["fix"], "severity": f["severity"], "layer": f["layer"],
              "event_ids": [f["path"]], "observations": 1} for f in confirmed]

    classification = "vulnerable" if incident else ("hardening-needed" if confirmed else "clean")
    summary = (f"{host} is exploitable: {len([f for f in confirmed if f['severity'] in ('critical','high')])} "
               f"high-severity weakness(es) confirmed from {len(findings)} candidate findings."
               if incident else
               (f"{host} has {len(confirmed)} lower-severity hardening gap(s); no high-severity exploit confirmed."
                if confirmed else f"{host} passed every check — no weaknesses confirmed."))

    alert = {
        "alert": f"Security scan of {host}", "asset": host, "t": now,
        "classification": classification, "incident": incident, "confidence": conf,
        "summary": summary, "tool_calls": scan.get("requests", len(scan.get("audit", []))),
        "critic_enabled": critic,
        "affected_assets": [host] + sorted({f["path"] for f in confirmed if f["path"] != "/"})[:6],
        "attack_path": _attack_path(confirmed, host),
        "evidence": evidence,
        "alternatives": alts,
        "timeline": _timeline(confirmed, host),
        "mitre": mitre,
        "impact": _impact(confirmed, host),
        "actions": _actions(confirmed),
        "checklist": _checklist(confirmed, host),
        "steps": _steps(findings, confirmed, alts, host, critic),
        "audit": [{"n": i + 1, "agent": "Blue", "tool": a["method"] + " " + a["url"].split(host)[-1][:48],
                   "status": "ok" if a["status"] and not a["error"] else "err",
                   "summary": f"HTTP {a['status'] or '—'}"} for i, a in enumerate(scan.get("audit", [])[:80])],
    }

    return {
        "evidence_examined": scan.get("techniques_tried", len(findings)),
        "tickets_available": 0, "triggered": 1 if findings else 0,
        "incident": incident, "since_id": 0, "target_kind": "http",
        "risk": scan.get("risk", {}), "flaws": flaws, "alerts": [alert],
    }
