"""One shape for an investigation's result, shared by the upload-triage endpoint and the hybrid graph."""
from __future__ import annotations

from . import report


def shape(run, index: int, window: dict) -> dict:
    r = run.report
    prelim = next((s["data"]["prelim"] for s in run.steps if s["data"].get("prelim") is not None), None)
    return dict(
        id=r["incident_id"], index=index, incident=r["incident"], classification=r["classification"], confidence=r["confidence"],
        alert=dict(text=window["alert"]["text"], asset=window["alert"]["asset"], t=window["alert"]["t"], hits=window["hits"], events=len(window["events"])),
        summary=r["summary"],
        evidence=[dict(id=e["id"], code=e["code"], weight=e["weight"], text=e["text"], source=e["source"], events=e["events"]) for e in r["evidence"]],
        alternatives=[dict(id=a["id"], name=a["name"], outcome=a["outcome"]) for a in r["alternatives"]],
        timeline=r["timeline"], mitre=r["mitre"], attack_path=r["attack_path"], affected_assets=r["affected_assets"],
        actions=r["actions"], impact=r["impact"], tool_calls=r["tool_calls"],
        first_read=dict(incident=bool(run.prelim_incident), confidence=prelim),
        overturned=bool(run.prelim_incident and not r["incident"]),
        markdown=report.to_markdown(run))
