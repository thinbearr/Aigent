"""Verifiable triage: a tamper-evident record of every investigation.

* `log`    an append-only, hash-chained audit log with signed checkpoints (verify, explain).
* `keys`   ML-DSA-65 signing keys for the checkpoints (optional: needs the `verify` extra, pqcrypto).
* `trail`  connects a running investigation to the log.

The idea comes from the team's Yugaantar DevForge (Track 4) hackathon project; the code here is a
fresh implementation for CyberArena's investigations, not a copy.
"""
from .log import AuditError, AuditIntegrityError, AuditLog, VerifyResult  # noqa: F401
