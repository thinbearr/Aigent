"""Attach the always-available helpers to a finished alert: a plain-English summary and a human-review flag. Offline, deterministic, no LLM."""
from __future__ import annotations

from . import explain, review


def attach(alert: dict, cfg, *, ticket_has_text: bool = False, ticket_unread: bool = False) -> dict:
    items = [dict(id=e.get("id"), code=e.get("code") or e.get("kind", ""), weight=e.get("weight", 0), source=e.get("source") or e.get("kind", "observation"), text=e.get("text", ""))
             for e in alert.get("evidence", [])]
    alert["review"] = review.flag(items, alert.get("confidence") or 0.0, cfg, ticket_has_text=ticket_has_text, ticket_unread=ticket_unread)
    alert["plain"] = explain.plain_summary(alert)
    return alert
