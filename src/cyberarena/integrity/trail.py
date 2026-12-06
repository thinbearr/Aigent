"""Connect a running investigation to the audit log.

Every step the investigation emits (alert, tool call, evidence, hypothesis, Critic challenge, timeline, verdict,
error) becomes one log entry under the investigation's case id. When the report is ready, a `case_closed` entry
records the SHA-256 of the report and the log is checkpointed, so the verdict is sealed. The trail only records:
it never changes what the investigation decides (a test checks that verdicts are identical with and without it).
"""
from __future__ import annotations

import hashlib
import os
import secrets
from pathlib import Path

from . import keys
from .log import AuditLog, canonical, plain

DEFAULT_HOME = Path(os.environ.get("CYBERARENA_HOME", Path.home() / ".cyberarena"))


def report_digest(report: dict) -> str:
    """SHA-256 of a report, ignoring the `audit` block that points back to the log."""
    body = {k: v for k, v in plain(report).items() if k != "audit"}
    return hashlib.sha256(canonical(body)).hexdigest()


def open_log(log_dir, key_dir=None, sign: bool = True) -> AuditLog:
    """An audit log that signs its checkpoints when pqcrypto is installed and signing is wanted."""
    signer = None
    if sign and keys.available():
        signer = keys.load_or_create(key_dir or DEFAULT_HOME / "keys")
    return AuditLog(log_dir, signer=signer)


class Trail:
    def __init__(self, log: AuditLog):
        self.log = log

    def open_case(self, run) -> str:
        run.audit_case = f"INC-{run.id}-{secrets.token_hex(3)}"
        return run.audit_case

    def step(self, run, step: dict) -> None:
        case = getattr(run, "audit_case", None) or self.open_case(run)
        data = dict(step.get("data") or {})
        if "report" in data:                       # the full report is sealed by its digest in case_closed
            data = {k: v for k, v in data.items() if k != "report"}
        self.log.append(step["kind"], actor=step["agent"], case=case, step=step["n"], text=step["text"], **data)

    def close_case(self, run) -> dict:
        case = getattr(run, "audit_case", None) or self.open_case(run)
        r = run.report or {}
        digest = report_digest(r)
        entry = self.log.append("case_closed", actor="System", case=case, report_sha256=digest,
                                incident=r.get("incident"), confidence=r.get("confidence"),
                                classification=r.get("classification"), critic_enabled=r.get("critic_enabled"))
        cp = self.log.checkpoint()
        info = dict(case=case, log=str(self.log.dir), seq=entry["seq"], entry_hash=entry["hash"], report_sha256=digest,
                    checkpoint_alg=cp["alg"], key_id=cp["key_id"])
        if run.report is not None:
            run.report["audit"] = info
        return info


def check_report(log: AuditLog, report: dict) -> tuple[bool, str]:
    """Does this report match what the log sealed for its case?"""
    a = report.get("audit") or {}
    case = a.get("case")
    if not case:
        return False, "the report has no audit block"
    closed = [e for e in log.explain(case) if e["case"] == case and e["kind"] == "case_closed"]
    if not closed:
        return False, f"the log has no sealed record for {case}"
    want, got = closed[-1]["data"].get("report_sha256"), report_digest(report)
    if want != got:
        return False, f"the report was changed after it was sealed (log {want[:12]}..., report {got[:12]}...)"
    return True, f"report matches the log entry {closed[-1]['seq']} for {case}"
